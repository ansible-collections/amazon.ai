# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from unittest.mock import MagicMock

import pytest
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_step.step import invoke_act_step
from botocore.exceptions import ClientError

NAME = "sample-workflow"
RUN_ID = "11111111-2222-3333-4444-555555555555"
SESSION_ID = "99999999-8888-7777-6666-555555555555"
ACT_ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
STEP_ID = "12345678-90ab-cdef-1234-567890abcdef"


class FailJson(Exception):
    pass


def _module(check_mode=False, previous_step_id=None):
    module = MagicMock()
    module.check_mode = check_mode
    module.params = {
        "workflow_definition_name": NAME,
        "workflow_run_id": RUN_ID,
        "session_id": SESSION_ID,
        "act_id": ACT_ID,
        "call_results": [{"call_id": "initiateAct", "content": [{"text": "{}"}]}],
        "previous_step_id": previous_step_id,
        "region": "us-east-1",
    }
    module.fail_json_aws.side_effect = FailJson
    return module


def test_invoke_act_step_check_mode_does_not_invoke():
    client = MagicMock()

    calls, step_id, msg = invoke_act_step(client, _module(check_mode=True))

    assert (calls, step_id) == ([], None)
    assert msg.startswith("Check mode: would have ")
    client.invoke_act_step.assert_not_called()


def test_invoke_act_step_sends_only_api_options_and_returns_calls():
    client = MagicMock()
    client.invoke_act_step.return_value = {
        "stepId": STEP_ID,
        "calls": [{"callId": "c1", "name": "agentClick", "input": ["<box>1,2,3,4</box>"]}],
    }

    calls, step_id, msg = invoke_act_step(client, _module())

    client.invoke_act_step.assert_called_once_with(
        workflowDefinitionName=NAME,
        workflowRunId=RUN_ID,
        sessionId=SESSION_ID,
        actId=ACT_ID,
        callResults=[{"callId": "initiateAct", "content": [{"text": "{}"}]}],
    )
    assert calls == [{"call_id": "c1", "name": "agentClick", "input": ["<box>1,2,3,4</box>"]}]
    assert step_id == STEP_ID
    assert STEP_ID in msg


def test_invoke_act_step_passes_previous_step_id():
    client = MagicMock()
    client.invoke_act_step.return_value = {"stepId": STEP_ID, "calls": []}

    invoke_act_step(client, _module(previous_step_id=STEP_ID))

    assert client.invoke_act_step.call_args.kwargs["previousStepId"] == STEP_ID


def test_invoke_act_step_fails_on_client_error():
    client = MagicMock()
    client.invoke_act_step.side_effect = ClientError(
        {"Error": {"Code": "ValidationException", "Message": "bad"}}, "InvokeActStep"
    )
    module = _module()

    with pytest.raises(FailJson):
        invoke_act_step(client, module)

    assert module.fail_json_aws.call_args.kwargs["msg"] == f"Failed to invoke a step of act '{ACT_ID}'."
