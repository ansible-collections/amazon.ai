# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from unittest.mock import MagicMock

import pytest
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.act import create_act
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.act import list_acts
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.act import update_act
from botocore.exceptions import ClientError

NAME = "sample-workflow"
RUN_ID = "11111111-2222-3333-4444-555555555555"
SESSION_ID = "99999999-8888-7777-6666-555555555555"
ACT_ID = "aaaaaaaa-1111-2222-3333-444444444444"
TOKEN = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"


class FailJson(Exception):
    pass


def _module(check_mode=False, **params):
    module = MagicMock()
    module.check_mode = check_mode
    module.params = {
        "workflow_definition_name": NAME,
        "workflow_run_id": RUN_ID,
        "session_id": SESSION_ID,
        "client_token": TOKEN,
        "task": "Find the price.",
        "tool_specs": None,
        "status": None,
        "error_message": None,
        "error_type": None,
    }
    module.params.update(params)
    module.fail_json.side_effect = FailJson
    module.fail_json_aws.side_effect = FailJson
    return module


def _client_error(code, operation):
    return ClientError({"Error": {"Code": code, "Message": code}}, operation)


def _summary(act_id, status="RUNNING"):
    return {"actId": act_id, "sessionId": SESSION_ID, "workflowRunId": RUN_ID, "status": status, "startedAt": "t"}


def _client_with_summaries(*summaries):
    client = MagicMock()
    paginate = client.get_paginator.return_value.paginate
    paginate.return_value.build_full_result.return_value = {"actSummaries": list(summaries)}
    return client


def test_list_acts_returns_snake_cased_acts_with_definition_name():
    client = _client_with_summaries(_summary("a"), _summary("b"))

    result = list_acts(client, _module(), NAME)

    assert [act["act_id"] for act in result] == ["a", "b"]
    assert all(act["workflow_definition_name"] == NAME for act in result)
    client.get_paginator.assert_called_once_with("list_acts")
    client.get_paginator.return_value.paginate.assert_called_once_with(workflowDefinitionName=NAME)


@pytest.mark.parametrize("sort_order,expected", [("ascending", "Ascending"), ("descending", "Descending")])
def test_list_acts_passes_filters_and_maps_sort_order(sort_order, expected):
    client = _client_with_summaries()

    result = list_acts(client, _module(), NAME, RUN_ID, SESSION_ID, sort_order)

    assert result == []
    client.get_paginator.return_value.paginate.assert_called_once_with(
        workflowDefinitionName=NAME, workflowRunId=RUN_ID, sessionId=SESSION_ID, sortOrder=expected
    )


def test_list_acts_returns_none_when_parent_missing():
    client = MagicMock()
    error = _client_error("ResourceNotFoundException", "ListActs")
    client.get_paginator.return_value.paginate.return_value.build_full_result.side_effect = error

    assert list_acts(client, _module(), NAME, RUN_ID, SESSION_ID) is None


def test_list_acts_fails_on_other_errors():
    client = MagicMock()
    error = _client_error("ValidationException", "ListActs")
    client.get_paginator.return_value.paginate.return_value.build_full_result.side_effect = error
    module = _module()

    with pytest.raises(FailJson):
        list_acts(client, module, NAME)

    assert module.fail_json_aws.call_args.kwargs["msg"] == f"Failed to list acts for workflow definition '{NAME}'."


def test_create_act_check_mode_does_not_call_api():
    client = MagicMock()

    changed, act_id, status, msg = create_act(client, _module(check_mode=True), set())

    assert (changed, act_id, status) == (True, None, None)
    assert msg.startswith("Check mode: would have ")
    client.create_act.assert_not_called()


def test_create_act_new_act_is_changed_and_omits_tool_specs():
    client = MagicMock()
    client.create_act.return_value = {"actId": ACT_ID, "status": "RUNNING"}

    result = create_act(client, _module(), {"other"})

    assert result == (True, ACT_ID, "RUNNING", f"Created act '{ACT_ID}'.")
    client.create_act.assert_called_once_with(
        aws_retry=True,
        workflowDefinitionName=NAME,
        workflowRunId=RUN_ID,
        sessionId=SESSION_ID,
        task="Find the price.",
        clientToken=TOKEN,
    )


def test_create_act_passes_tool_specs():
    client = MagicMock()
    client.create_act.return_value = {"actId": ACT_ID, "status": "RUNNING"}
    tool_specs = [{"name": "t", "description": "d", "input_schema": {"json": {"itemId": "x"}}}]

    create_act(client, _module(tool_specs=tool_specs), set())

    assert client.create_act.call_args.kwargs["toolSpecs"] == [
        {"name": "t", "description": "d", "inputSchema": {"json": {"itemId": "x"}}}
    ]


def test_create_act_existing_act_is_not_changed():
    client = MagicMock()
    client.create_act.return_value = {"actId": ACT_ID, "status": "SUCCEEDED"}

    changed, act_id, status, msg = create_act(client, _module(), {ACT_ID})

    assert (changed, act_id, status) == (False, ACT_ID, None)
    assert "no changes needed" in msg


def test_create_act_conflict_explains_create_only_fields():
    client = MagicMock()
    client.create_act.side_effect = _client_error("ConflictException", "CreateAct")
    module = _module()

    with pytest.raises(FailJson):
        create_act(client, module, set())

    assert "cannot be changed after creation" in module.fail_json_aws.call_args.kwargs["msg"]


def test_create_act_fails_on_other_client_error():
    client = MagicMock()
    client.create_act.side_effect = _client_error("ResourceNotFoundException", "CreateAct")
    module = _module()

    with pytest.raises(FailJson):
        create_act(client, module, set())

    assert module.fail_json_aws.call_args.kwargs["msg"] == f"Failed to create act in session '{SESSION_ID}'."


@pytest.mark.parametrize("status,current", [(None, "RUNNING"), ("SUCCEEDED", "SUCCEEDED")])
def test_update_act_no_change(status, current):
    client = MagicMock()

    assert update_act(client, _module(status=status), ACT_ID, current) == (False, "")
    client.update_act.assert_not_called()


def test_update_act_check_mode_does_not_call_api():
    client = MagicMock()

    changed, msg = update_act(client, _module(check_mode=True, status="SUCCEEDED"), ACT_ID, "RUNNING")

    assert changed is True
    assert msg.startswith("Check mode: would have ")
    client.update_act.assert_not_called()


def test_update_act_sets_status_without_error():
    client = MagicMock()

    changed, msg = update_act(client, _module(status="SUCCEEDED"), ACT_ID, "RUNNING")

    assert (changed, msg) == (True, f"Set status of act '{ACT_ID}' to SUCCEEDED.")
    client.update_act.assert_called_once_with(
        aws_retry=True,
        workflowDefinitionName=NAME,
        workflowRunId=RUN_ID,
        sessionId=SESSION_ID,
        actId=ACT_ID,
        status="SUCCEEDED",
    )


def test_update_act_passes_error_without_none_type():
    client = MagicMock()
    module = _module(status="FAILED", error_message="boom")

    update_act(client, module, ACT_ID, "RUNNING")

    assert client.update_act.call_args.kwargs["error"] == {"message": "boom"}


def test_update_act_passes_error_type():
    client = MagicMock()
    module = _module(status="FAILED", error_message="boom", error_type="Timeout")

    update_act(client, module, ACT_ID, "RUNNING")

    assert client.update_act.call_args.kwargs["error"] == {"message": "boom", "type": "Timeout"}


def test_update_act_fails_on_client_error():
    client = MagicMock()
    client.update_act.side_effect = _client_error("ConflictException", "UpdateAct")
    module = _module(status="FAILED")

    with pytest.raises(FailJson):
        update_act(client, module, ACT_ID, "RUNNING")

    assert module.fail_json_aws.call_args.kwargs["msg"] == f"Failed to update act '{ACT_ID}'."
