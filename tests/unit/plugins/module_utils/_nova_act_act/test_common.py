# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

import copy
import datetime
from unittest.mock import MagicMock

import pytest
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import build_act
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import build_tool_specs
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import validate_error
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import validate_task
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import validate_tool_specs


class FailJson(Exception):
    pass


def _module():
    module = MagicMock()
    module.fail_json.side_effect = FailJson
    return module


@pytest.mark.parametrize("task", ["a", "a" * 10000])
def test_validate_task_accepts_valid(task):
    module = _module()

    validate_task(module, task)

    module.fail_json.assert_not_called()


@pytest.mark.parametrize("task", ["", "a" * 10001])
def test_validate_task_rejects_invalid(task):
    module = _module()

    with pytest.raises(FailJson):
        validate_task(module, task)

    assert module.fail_json.call_args.kwargs["msg"] == "task must be 1-10000 characters long."


@pytest.mark.parametrize("error_message,error_type", [(None, None), ("a", None), ("a" * 10000, "b"), ("a", "b" * 100)])
def test_validate_error_accepts_valid(error_message, error_type):
    module = _module()

    validate_error(module, error_message, error_type)

    module.fail_json.assert_not_called()


@pytest.mark.parametrize(
    "error_message,error_type,expected",
    [
        ("", None, "error_message must be 1-10000 characters long."),
        ("a" * 10001, None, "error_message must be 1-10000 characters long."),
        ("a", "", "error_type must be 1-100 characters long."),
        ("a", "b" * 101, "error_type must be 1-100 characters long."),
    ],
)
def test_validate_error_rejects_invalid(error_message, error_type, expected):
    module = _module()

    with pytest.raises(FailJson):
        validate_error(module, error_message, error_type)

    assert module.fail_json.call_args.kwargs["msg"] == expected


def _tool(name="lookup_price", description="d"):
    return {"name": name, "description": description, "input_schema": {"json": {}}}


@pytest.mark.parametrize(
    "tool_specs", [None, [], [_tool("a")], [_tool("A-z_0" * 12 + "abcd", "d" * 10000)], [_tool()] * 100]
)
def test_validate_tool_specs_accepts_valid(tool_specs):
    module = _module()

    validate_tool_specs(module, tool_specs)

    module.fail_json.assert_not_called()


@pytest.mark.parametrize(
    "tool_specs,expected",
    [
        ([_tool()] * 101, "tool_specs must contain at most 100 tools."),
        ([_tool("")], "Invalid tool name ''"),
        ([_tool("a" * 65)], "Invalid tool name"),
        ([_tool("bad name")], "Invalid tool name 'bad name'"),
        ([_tool("name\n")], "Invalid tool name"),
        ([_tool(description="")], "tool_specs description must be 1-10000 characters long."),
        ([_tool(description="d" * 10001)], "tool_specs description must be 1-10000 characters long."),
    ],
)
def test_validate_tool_specs_rejects_invalid(tool_specs, expected):
    module = _module()

    with pytest.raises(FailJson):
        validate_tool_specs(module, tool_specs)

    assert module.fail_json.call_args.kwargs["msg"].startswith(expected)


def test_build_tool_specs_none():
    assert build_tool_specs(None) is None


def test_build_tool_specs_preserves_schema_keys_and_does_not_mutate_input():
    schema = {"type": "object", "properties": {"itemId": {"type": "string"}, "max_price": {"type": "number"}}}
    tool_specs = [{"name": "lookup_price", "description": "Looks up a price.", "input_schema": {"json": schema}}]
    original = copy.deepcopy(tool_specs)

    result = build_tool_specs(tool_specs)

    assert result == [{"name": "lookup_price", "description": "Looks up a price.", "inputSchema": {"json": schema}}]
    assert tool_specs == original


@pytest.mark.parametrize("value", [["a", "b"], "string", 1, None])
def test_build_tool_specs_passes_non_dict_json_through(value):
    result = build_tool_specs([{"name": "t", "description": "d", "input_schema": {"json": value}}])

    assert result[0]["inputSchema"] == {"json": value}


def test_build_act_with_optional_fields():
    started = datetime.datetime(2026, 1, 1)
    ended = datetime.datetime(2026, 1, 2)
    summary = {
        "actId": "act",
        "sessionId": "sid",
        "workflowRunId": "run",
        "status": "SUCCEEDED",
        "startedAt": started,
        "endedAt": ended,
        "traceLocation": {"locationType": "S3", "location": "s3://bucket/key"},
    }

    assert build_act(summary, "def") == {
        "act_id": "act",
        "session_id": "sid",
        "workflow_run_id": "run",
        "workflow_definition_name": "def",
        "status": "SUCCEEDED",
        "started_at": started,
        "ended_at": ended,
        "trace_location": {"location_type": "S3", "location": "s3://bucket/key"},
    }


def test_build_act_without_optional_fields():
    summary = {"actId": "act", "sessionId": "sid", "workflowRunId": "run", "status": "RUNNING", "startedAt": "t"}

    result = build_act(summary, "def")

    assert "ended_at" not in result
    assert "trace_location" not in result
    assert result["workflow_definition_name"] == "def"
