#!/usr/bin/env python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests for nova_act module_utils."""

from unittest.mock import ANY
from unittest.mock import MagicMock
from unittest.mock import patch

import pytest
from ansible_collections.amazon.ai.plugins.module_utils import nova_act
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import create_workflow_definition
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import create_workflow_run
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import delete_workflow_definition
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import get_workflow_definition
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import list_workflow_definitions
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import list_workflow_runs
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_client_token
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_uuid
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_workflow_definition_name
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_workflow_run_id
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import wait_for_workflow_definition_deleted
from ansible_collections.amazon.ai.plugins.modules import nova_act_workflow_definition
from ansible_collections.amazon.ai.plugins.modules import nova_act_workflow_definition_info
from ansible_collections.amazon.ai.plugins.modules import nova_act_workflow_run
from ansible_collections.amazon.ai.plugins.modules import nova_act_workflow_run_info
from ansible_collections.amazon.ai.plugins.modules.nova_act_workflow_definition import _definition_needs_replacement
from ansible_collections.amazon.ai.plugins.modules.nova_act_workflow_definition import _workflow_definition_status_check
from ansible_collections.amazon.ai.plugins.modules.nova_act_workflow_run import _workflow_run_status_check
from botocore.exceptions import ClientError

NAME = "sample-workflow"
ARN = f"arn:aws:nova-act:us-east-1:123456789012:workflow-definition/{NAME}"
RUN_ID = "11111111-2222-3333-4444-555555555555"


class FailJson(Exception):
    pass


def _module(check_mode=False, **params):
    module = MagicMock()
    module.check_mode = check_mode
    module.params = {
        "workflow_definition_name": NAME,
        "state": "present",
        "description": None,
        "export_config": None,
        "client_token": None,
        "wait": True,
        "wait_timeout": 600,
    }
    module.params.update(params)
    module.fail_json.side_effect = FailJson
    module.fail_json_aws.side_effect = FailJson
    return module


def _client_error(code, operation):
    return ClientError({"Error": {"Code": code, "Message": code}}, operation)


def _get_response(**extra):
    response = {
        "name": NAME,
        "arn": ARN,
        "status": "ACTIVE",
        "exportConfig": {"s3BucketName": "bucket", "s3KeyPrefix": "prefix/"},
        "ResponseMetadata": {"HTTPStatusCode": 200},
    }
    response.update(extra)
    return response


@pytest.mark.parametrize(
    "module_main,module_path",
    [
        (
            nova_act_workflow_definition.main,
            "ansible_collections.amazon.ai.plugins.modules.nova_act_workflow_definition",
        ),
        (
            nova_act_workflow_definition_info.main,
            "ansible_collections.amazon.ai.plugins.modules.nova_act_workflow_definition_info",
        ),
    ],
)
def test_nova_act_modules_require_supported_sdk_before_client(module_main, module_path):
    module = _module()
    module.require_botocore_at_least.side_effect = FailJson

    with patch(f"{module_path}.AnsibleAWSModule", return_value=module):
        with pytest.raises(FailJson):
            module_main()

    module.require_boto3_at_least.assert_called_once_with("1.42.1", reason="to use the Nova Act API")
    module.require_botocore_at_least.assert_called_once_with("1.42.1", reason="to use the Nova Act API")
    module.client.assert_not_called()


@pytest.mark.parametrize("name", ["a", "Valid_name-1", "x" * 40, None])
def test_validate_workflow_definition_name_accepts_valid(name):
    module = _module()
    validate_workflow_definition_name(module, name)
    module.fail_json.assert_not_called()


@pytest.mark.parametrize("name", ["", "x" * 41, "has space", "dot.name", "slash/name"])
def test_validate_workflow_definition_name_rejects_invalid(name):
    module = _module()
    with pytest.raises(FailJson):
        validate_workflow_definition_name(module, name)


@pytest.mark.parametrize("name", ["", "x" * 41, "has space", "dot.name", "slash/name"])
def test_workflow_run_validates_workflow_definition_name(name):
    module = _run_module(workflow_definition_name=name)

    with pytest.raises(FailJson):
        nova_act_workflow_run._validate_params(module)

    assert "workflow_definition_name must be" in module.fail_json.call_args.kwargs["msg"]


@pytest.mark.parametrize(
    "workflow_run_id",
    ["11111111-2222-3333-4444-555555555555", "00000000-0000-0000-0000-000000000000", None],
)
def test_validate_workflow_run_id_accepts_valid(workflow_run_id):
    module = _module()
    validate_workflow_run_id(module, workflow_run_id)
    module.fail_json.assert_not_called()


@pytest.mark.parametrize(
    "workflow_run_id",
    ["", "not-a-uuid", "11111111222233334444555555555555", "11111111-2222-3333-4444-55555555555"],
)
def test_validate_workflow_run_id_rejects_invalid(workflow_run_id):
    module = _module()
    with pytest.raises(FailJson):
        validate_workflow_run_id(module, workflow_run_id)


@pytest.mark.parametrize("value", [None, RUN_ID])
def test_validate_uuid_accepts_valid(value):
    module = _module()
    validate_uuid(module, "session_id", value)
    module.fail_json.assert_not_called()


@pytest.mark.parametrize("value", ["", "not-a-uuid", "AAAAAAAA-BBBB-CCCC-DDDD-EEEEEEEEEEEE", RUN_ID[:-1]])
def test_validate_uuid_rejects_invalid(value):
    module = _module()
    with pytest.raises(FailJson):
        validate_uuid(module, "session_id", value)
    assert module.fail_json.call_args.kwargs["msg"] == "session_id must be a UUID."


@pytest.mark.parametrize("token", [RUN_ID, "a" * 33, "a" * 256, "a--b" + "c" * 30])
def test_validate_client_token_accepts_valid(token):
    module = _module()
    validate_client_token(module, token)
    module.fail_json.assert_not_called()


@pytest.mark.parametrize("token", ["a" * 32, "a" * 257, "-" + "a" * 35, "a" * 35 + "-", "a" * 35 + "_", "abc"])
def test_validate_client_token_rejects_invalid(token):
    module = _module()
    with pytest.raises(FailJson):
        validate_client_token(module, token)
    assert "33-256 characters" in module.fail_json.call_args.kwargs["msg"]


def test_workflow_definition_normalizes_empty_description_and_key_prefix():
    module = _module(
        description="",
        export_config={"s3_bucket_name": "bucket", "s3_key_prefix": ""},
    )

    nova_act_workflow_definition._normalize_empty_string_options(module)

    assert module.params["description"] is None
    assert module.params["export_config"]["s3_key_prefix"] is None


def test_workflow_definition_rejects_empty_required_bucket_name():
    module = _module(export_config={"s3_bucket_name": "", "s3_key_prefix": None})

    with pytest.raises(FailJson):
        nova_act_workflow_definition._normalize_empty_string_options(module)

    assert "export_config.s3_bucket_name" in module.fail_json.call_args.kwargs["msg"]


def test_get_workflow_definition_converts_strips_metadata_and_adds_aliases():
    client = MagicMock()
    client.get_workflow_definition.return_value = _get_response()

    result = get_workflow_definition(client, _module(), NAME)

    assert result == {
        "name": NAME,
        "workflow_definition_name": NAME,
        "arn": ARN,
        "workflow_definition_arn": ARN,
        "status": "ACTIVE",
        "export_config": {"s3_bucket_name": "bucket", "s3_key_prefix": "prefix/"},
    }
    client.get_workflow_definition.assert_called_once_with(workflowDefinitionName=NAME)


def test_get_workflow_definition_returns_none_when_missing():
    client = MagicMock()
    client.get_workflow_definition.side_effect = _client_error("ResourceNotFoundException", "GetWorkflowDefinition")

    assert get_workflow_definition(client, _module(), NAME) is None


def test_get_workflow_definition_fails_on_other_errors():
    client = MagicMock()
    client.get_workflow_definition.side_effect = _client_error("ValidationException", "GetWorkflowDefinition")
    module = _module()

    with pytest.raises(FailJson):
        get_workflow_definition(client, module, NAME)
    module.fail_json_aws.assert_called_once()


@pytest.mark.parametrize("sort_order", ["Descending", "descending"])
def test_list_workflow_definitions_returns_full_definitions_and_passes_sort_order(sort_order):
    client = MagicMock()
    paginator = client.get_paginator.return_value
    paginator.paginate.return_value.build_full_result.return_value = {
        "workflowDefinitionSummaries": [
            {"workflowDefinitionName": NAME, "workflowDefinitionArn": ARN, "status": "ACTIVE"},
            {"workflowDefinitionName": "vanished", "workflowDefinitionArn": "arn:vanished", "status": "ACTIVE"},
        ]
    }
    client.get_workflow_definition.side_effect = [
        _get_response(description="desc"),
        _client_error("ResourceNotFoundException", "GetWorkflowDefinition"),
    ]

    result = list_workflow_definitions(client, _module(), sort_order=sort_order)

    assert [definition["name"] for definition in result] == [NAME]
    assert result[0]["description"] == "desc"
    assert result[0]["workflow_definition_arn"] == ARN
    paginator.paginate.assert_called_once_with(sortOrder="Descending")


def test_list_workflow_definitions_omits_unset_sort_order():
    client = MagicMock()
    paginator = client.get_paginator.return_value
    paginator.paginate.return_value.build_full_result.return_value = {"workflowDefinitionSummaries": []}

    assert list_workflow_definitions(client, _module()) == []
    paginator.paginate.assert_called_once_with()


@pytest.mark.parametrize("sort_order", ["Descending", "descending"])
def test_list_workflow_runs_passes_normalized_sort_order(sort_order):
    client = MagicMock()
    paginator = client.get_paginator.return_value
    paginator.paginate.return_value.build_full_result.return_value = {"workflowRunSummaries": []}

    assert list_workflow_runs(client, _module(), NAME, sort_order=sort_order) == []
    paginator.paginate.assert_called_once_with(
        workflowDefinitionName=NAME,
        sortOrder="Descending",
    )


def test_status_check_passes_through_active():
    existing = {"status": "ACTIVE"}
    assert _workflow_definition_status_check(MagicMock(), _module(), existing) is existing


def test_status_check_fails_present_when_deleting():
    client = MagicMock()
    module = _module(state="present")
    existing = {"status": "DELETING"}
    with pytest.raises(FailJson):
        _workflow_definition_status_check(client, module, existing)


@pytest.mark.parametrize("check_mode,wait", [(True, True), (False, False)])
def test_status_check_absent_deleting_returns_existing_without_waiting(check_mode, wait):
    client = MagicMock()
    existing = {"status": "DELETING"}
    module = _module(check_mode=check_mode, state="absent", wait=wait)

    assert _workflow_definition_status_check(client, module, existing) is existing
    client.get_workflow_definition.assert_not_called()


def test_status_check_absent_deleting_waits_until_gone():
    client = MagicMock()
    client.get_workflow_definition.side_effect = _client_error("ResourceNotFoundException", "GetWorkflowDefinition")
    module = _module(state="absent")
    existing = {"status": "DELETING"}

    assert _workflow_definition_status_check(client, module, existing) is None


def test_wait_for_deleted_times_out():
    client = MagicMock()
    client.get_workflow_definition.return_value = _get_response(status="DELETING")
    module = _module(wait_timeout=0)

    with pytest.raises(FailJson):
        wait_for_workflow_definition_deleted(client, module, NAME)
    assert "Timed out" in module.fail_json.call_args.kwargs["msg"]


def test_wait_for_deleted_sleeps_for_remaining_timeout():
    client = MagicMock()
    client.get_workflow_definition.side_effect = [_get_response(status="DELETING"), None]
    module = _module(wait_timeout=1)

    with patch.object(nova_act.time, "monotonic", side_effect=[100, 100.5]):
        with patch.object(nova_act.time, "sleep") as sleep:
            wait_for_workflow_definition_deleted(client, module, NAME)

    sleep.assert_called_once_with(0.5)


def test_create_check_mode_does_not_call_api():
    client = MagicMock()

    changed, definition, msg = create_workflow_definition(client, _module(check_mode=True))

    assert changed is True
    assert definition == {}
    assert msg.startswith("Check mode: would have ")
    client.create_workflow_definition.assert_not_called()


def test_create_converts_params_and_returns_definition():
    client = MagicMock()
    client.create_workflow_definition.return_value = {"status": "ACTIVE"}
    client.get_workflow_definition.return_value = _get_response()
    module = _module(
        description="desc",
        export_config={"s3_bucket_name": "bucket", "s3_key_prefix": None},
        client_token="workflow-token",
    )

    changed, definition, msg = create_workflow_definition(client, module)

    client.create_workflow_definition.assert_called_once_with(
        name=NAME,
        description="desc",
        exportConfig={"s3BucketName": "bucket"},
        clientToken="workflow-token",
    )
    assert changed is True
    assert definition["workflow_definition_arn"] == ARN
    assert "created successfully" in msg


def test_create_omits_empty_description():
    client = MagicMock()
    client.create_workflow_definition.return_value = {"status": "ACTIVE"}
    client.get_workflow_definition.return_value = _get_response()

    create_workflow_definition(client, _module(description=""))

    client.create_workflow_definition.assert_called_once_with(name=NAME)


@pytest.mark.parametrize(
    "description,existing,expected",
    [
        ("", {}, False),
        ("", {"description": "desc"}, True),
        ("desc", {"description": "desc"}, False),
        ("other", {"description": "desc"}, True),
    ],
)
def test_definition_needs_replacement_treats_empty_description_as_unset(description, existing, expected):
    assert _definition_needs_replacement(_module(description=description), existing) is expected


def test_create_polls_until_definition_is_readable():
    client = MagicMock()
    client.create_workflow_definition.return_value = {"status": "ACTIVE"}
    client.get_workflow_definition.side_effect = [
        _client_error("ResourceNotFoundException", "GetWorkflowDefinition"),
        _get_response(),
    ]

    with patch.object(nova_act.time, "sleep") as sleep:
        changed, definition, _msg = create_workflow_definition(client, _module())

    assert changed is True
    assert definition["arn"] == ARN
    sleep.assert_called_once()


def test_create_falls_back_to_create_response_when_not_readable():
    client = MagicMock()
    client.create_workflow_definition.return_value = {"status": "ACTIVE"}
    client.get_workflow_definition.side_effect = _client_error("ResourceNotFoundException", "GetWorkflowDefinition")
    module = _module(description="desc", export_config={"s3_bucket_name": "bucket", "s3_key_prefix": None})

    with patch.object(nova_act, "_CREATE_READ_TIMEOUT", 0):
        changed, definition, _msg = create_workflow_definition(client, module)

    assert changed is True
    assert definition == {
        "status": "ACTIVE",
        "name": NAME,
        "workflow_definition_name": NAME,
        "description": "desc",
        "export_config": {"s3_bucket_name": "bucket"},
    }
    module.warn.assert_called_once()
    module.fail_json.assert_not_called()


def test_create_fails_on_client_error():
    client = MagicMock()
    client.create_workflow_definition.side_effect = _client_error("ConflictException", "CreateWorkflowDefinition")
    module = _module()

    with pytest.raises(FailJson):
        create_workflow_definition(client, module)
    module.fail_json_aws.assert_called_once()


def test_delete_check_mode_does_not_call_api():
    client = MagicMock()

    changed, definition, msg = delete_workflow_definition(client, _module(check_mode=True, state="absent"))

    assert (changed, definition) == (True, {})
    assert msg.startswith("Check mode: would have ")
    client.delete_workflow_definition.assert_not_called()


def test_delete_without_wait_returns_empty_dict():
    client = MagicMock()
    client.delete_workflow_definition.return_value = {"status": "DELETING"}

    with patch.object(nova_act, "wait_for_workflow_definition_deleted") as waiter:
        changed, definition, _msg = delete_workflow_definition(client, _module(state="absent", wait=False))

    assert changed is True
    assert definition == {}
    waiter.assert_not_called()
    client.delete_workflow_definition.assert_called_once_with(workflowDefinitionName=NAME)


def test_delete_workflow_definition_in_use_returns_conflict_error():
    client = MagicMock()
    client.delete_workflow_definition.side_effect = _client_error("ConflictException", "DeleteWorkflowDefinition")
    module = _module(state="absent")

    with pytest.raises(FailJson):
        delete_workflow_definition(client, module)
    module.fail_json_aws.assert_called_once_with(
        ANY,
        msg=f"Failed to delete workflow definition '{NAME}'.",
    )


def test_delete_returns_noop_when_workflow_definition_is_already_absent():
    client = MagicMock()
    client.delete_workflow_definition.side_effect = _client_error(
        "ResourceNotFoundException", "DeleteWorkflowDefinition"
    )
    module = _module(state="absent")

    with patch.object(nova_act, "wait_for_workflow_definition_deleted") as waiter:
        changed, definition, msg = delete_workflow_definition(client, module)

    assert changed is False
    assert definition == {}
    assert msg == f"Workflow definition '{NAME}' does not exist."
    waiter.assert_not_called()
    module.fail_json_aws.assert_not_called()


def _run_module(**params):
    run_params = {
        "workflow_run_id": RUN_ID,
        "model_id": "sample-model",
        "client_info": {"compatibility_version": 1, "sdk_version": None},
        "log_group_name": None,
        "sort_order": None,
    }
    run_params.update(params)
    return _module(**run_params)


def _run_response(status):
    return {"workflowRunId": RUN_ID, "status": status, "ResponseMetadata": {"HTTPStatusCode": 200}}


@pytest.mark.parametrize("status", ["FAILED", "TIMED_OUT"])
def test_create_workflow_run_failed_outcome_reports_changed(status):
    client = MagicMock()
    client.create_workflow_run.return_value = {"workflowRunId": RUN_ID, "status": "RUNNING"}
    client.get_workflow_run.return_value = _run_response(status)
    module = _run_module(workflow_run_id=None)

    with pytest.raises(FailJson):
        create_workflow_run(client, module)

    kwargs = module.fail_json.call_args.kwargs
    assert kwargs["changed"] is True
    assert kwargs["workflow_run"]["status"] == status


@pytest.mark.parametrize("status", ["FAILED", "TIMED_OUT"])
def test_run_status_check_fails_present_when_failed(status):
    module = _run_module()
    existing = {"workflow_run_id": RUN_ID, "status": status}

    with pytest.raises(FailJson):
        _workflow_run_status_check(MagicMock(), module, existing)

    assert module.fail_json.call_args.kwargs["changed"] is False


def test_run_status_check_present_running_waits_for_terminal_status():
    client = MagicMock()
    client.get_workflow_run.side_effect = [_run_response("RUNNING"), _run_response("SUCCEEDED")]
    existing = {"workflow_run_id": RUN_ID, "status": "RUNNING"}

    with patch.object(nova_act.time, "sleep"):
        result = _workflow_run_status_check(client, _run_module(), existing)

    assert result["status"] == "SUCCEEDED"


def test_wait_for_workflow_run_status_reports_disappearance():
    client = MagicMock()
    client.get_workflow_run.side_effect = _client_error("ResourceNotFoundException", "GetWorkflowRun")
    module = _run_module()

    with pytest.raises(FailJson):
        nova_act.wait_for_workflow_run_status(client, module, NAME, RUN_ID, changed=False)

    kwargs = module.fail_json.call_args.kwargs
    assert kwargs["changed"] is False
    assert kwargs["workflow_run"] == {}
    assert "deleted externally or an AWS service issue occurred" in kwargs["msg"]


def test_create_workflow_run_wait_false_uses_create_response_during_read_lag():
    client = MagicMock()
    client.create_workflow_run.return_value = _run_response("RUNNING")
    client.get_workflow_run.return_value = None
    module = _run_module(wait=False, workflow_run_id=None)

    with patch.object(nova_act.time, "sleep"), patch.object(nova_act.time, "monotonic", side_effect=[0, 31]):
        changed, run, msg = create_workflow_run(client, module)

    assert changed is True
    assert run["status"] == "RUNNING"
    assert msg == f"Workflow run '{RUN_ID}' created successfully (RUNNING)."


@pytest.mark.parametrize(
    "module,status",
    [
        (_run_module(wait=False), "RUNNING"),
        (_run_module(check_mode=True), "RUNNING"),
        (_run_module(state="absent"), "RUNNING"),
        (_run_module(state="absent"), "FAILED"),
    ],
)
def test_run_status_check_passes_through_without_waiting(module, status):
    client = MagicMock()
    existing = {"workflow_run_id": RUN_ID, "status": status}

    assert _workflow_run_status_check(client, module, existing) is existing
    client.get_workflow_run.assert_not_called()


@pytest.mark.parametrize(
    "module_main,module_path",
    [
        (nova_act_workflow_run.main, "ansible_collections.amazon.ai.plugins.modules.nova_act_workflow_run"),
        (nova_act_workflow_run_info.main, "ansible_collections.amazon.ai.plugins.modules.nova_act_workflow_run_info"),
    ],
)
def test_run_modules_fail_when_parent_workflow_definition_is_missing(module_main, module_path):
    module = _run_module()
    client = module.client.return_value
    client.get_workflow_run.side_effect = _client_error("ResourceNotFoundException", "GetWorkflowRun")
    client.get_workflow_definition.side_effect = _client_error("ResourceNotFoundException", "GetWorkflowDefinition")

    with patch(f"{module_path}.AnsibleAWSModule", return_value=module):
        with pytest.raises(FailJson):
            module_main()

    assert module.fail_json.call_args.kwargs["msg"] == f"Workflow definition '{NAME}' does not exist."


def test_run_module_absent_is_noop_when_parent_workflow_definition_is_missing():
    module = _run_module(state="absent")
    module.exit_json.side_effect = SystemExit
    client = module.client.return_value
    client.get_workflow_run.side_effect = _client_error("ResourceNotFoundException", "GetWorkflowRun")
    client.get_workflow_definition.side_effect = _client_error("ResourceNotFoundException", "GetWorkflowDefinition")

    with patch(
        "ansible_collections.amazon.ai.plugins.modules.nova_act_workflow_run.AnsibleAWSModule", return_value=module
    ):
        with pytest.raises(SystemExit):
            nova_act_workflow_run.main()

    kwargs = module.exit_json.call_args.kwargs
    assert kwargs["changed"] is False
    assert kwargs["workflow_run"] == {}
    assert f"workflow definition '{NAME}' does not exist" in kwargs["msg"]
    client.delete_workflow_run.assert_not_called()
