# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from unittest.mock import MagicMock

import pytest
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.session import create_session
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.session import list_sessions
from ansible_collections.amazon.ai.plugins.modules.nova_act_session import _workflow_run_status_check
from botocore.exceptions import ClientError

NAME = "sample-workflow"
RUN_ID = "11111111-2222-3333-4444-555555555555"
TOKEN = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
SESSION_ID = "99999999-8888-7777-6666-555555555555"


class FailJson(Exception):
    pass


def _module(check_mode=False):
    module = MagicMock()
    module.check_mode = check_mode
    module.params = {
        "workflow_definition_name": NAME,
        "workflow_run_id": RUN_ID,
        "client_token": TOKEN,
    }
    module.fail_json.side_effect = FailJson
    module.fail_json_aws.side_effect = FailJson
    return module


def _client_error(code, operation):
    return ClientError({"Error": {"Code": code, "Message": code}}, operation)


def _client_with_pages(*pages):
    client = MagicMock()
    paginate = client.get_paginator.return_value.paginate
    summaries = [{"sessionId": session_id} for page in pages for session_id in page]
    paginate.return_value.build_full_result.return_value = {"sessionSummaries": summaries}
    return client


def test_list_sessions_returns_all_session_ids_without_sort_order():
    client = _client_with_pages(["a", "b"], ["c"])

    result = list_sessions(client, _module(), NAME, RUN_ID)

    assert result == ["a", "b", "c"]
    client.get_paginator.assert_called_once_with("list_sessions")
    client.get_paginator.return_value.paginate.assert_called_once_with(
        workflowDefinitionName=NAME, workflowRunId=RUN_ID
    )


@pytest.mark.parametrize("sort_order,expected", [("ascending", "Ascending"), ("descending", "Descending")])
def test_list_sessions_maps_sort_order(sort_order, expected):
    client = _client_with_pages([])

    result = list_sessions(client, _module(), NAME, RUN_ID, sort_order)

    assert result == []
    client.get_paginator.return_value.paginate.assert_called_once_with(
        workflowDefinitionName=NAME, workflowRunId=RUN_ID, sortOrder=expected
    )


def test_list_sessions_returns_none_when_workflow_run_missing():
    client = MagicMock()
    error = _client_error("ResourceNotFoundException", "ListSessions")
    client.get_paginator.return_value.paginate.return_value.build_full_result.side_effect = error

    assert list_sessions(client, _module(), NAME, RUN_ID) is None


def test_list_sessions_fails_on_other_errors():
    client = MagicMock()
    error = _client_error("AccessDeniedException", "ListSessions")
    client.get_paginator.return_value.paginate.return_value.build_full_result.side_effect = error
    module = _module()

    with pytest.raises(FailJson):
        list_sessions(client, module, NAME, RUN_ID)

    assert RUN_ID in module.fail_json_aws.call_args.kwargs["msg"]


def test_create_session_check_mode_does_not_call_api():
    client = MagicMock()

    changed, session, msg = create_session(client, _module(check_mode=True), set())

    assert changed is True
    assert session == {}
    assert msg.startswith("Check mode: would have ")
    client.create_session.assert_not_called()


def test_create_session_creates_new_session():
    client = MagicMock()
    client.create_session.return_value = {"sessionId": SESSION_ID}

    changed, session, msg = create_session(client, _module(), {"other"})

    assert changed is True
    assert session == {"session_id": SESSION_ID, "workflow_definition_name": NAME, "workflow_run_id": RUN_ID}
    assert msg == f"Created session '{SESSION_ID}'."
    client.create_session.assert_called_once_with(workflowDefinitionName=NAME, workflowRunId=RUN_ID, clientToken=TOKEN)


def test_create_session_reused_client_token_is_noop():
    client = MagicMock()
    client.create_session.return_value = {"sessionId": SESSION_ID}

    changed, session, msg = create_session(client, _module(), {SESSION_ID})

    assert changed is False
    assert session["session_id"] == SESSION_ID
    assert "no changes needed" in msg


def test_create_session_fails_on_client_error():
    client = MagicMock()
    client.create_session.side_effect = _client_error("ConflictException", "CreateSession")
    module = _module()

    with pytest.raises(FailJson):
        create_session(client, module, set())

    assert "Failed to create session" in module.fail_json_aws.call_args.kwargs["msg"]


@pytest.mark.parametrize(
    "workflow_run,expected",
    [(None, "does not exist"), ({"status": "SUCCEEDED"}, "is SUCCEEDED")],
)
def test_workflow_run_status_check_fails_when_run_unusable(workflow_run, expected):
    module = _module()

    with pytest.raises(FailJson):
        _workflow_run_status_check(module, workflow_run)

    assert expected in module.fail_json.call_args.kwargs["msg"]


def test_workflow_run_status_check_accepts_running_run():
    module = _module()

    _workflow_run_status_check(module, {"status": "RUNNING"})

    module.fail_json.assert_not_called()
