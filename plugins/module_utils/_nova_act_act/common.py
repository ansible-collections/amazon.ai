# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

import re
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from ansible.module_utils.common.dict_transformations import camel_dict_to_snake_dict

ACT_TERMINAL_STATUSES = frozenset({"SUCCEEDED", "FAILED", "TIMED_OUT"})
_TASK_MAX_LENGTH = 10000
_ERROR_MESSAGE_MAX_LENGTH = 10000
_ERROR_TYPE_MAX_LENGTH = 100
_TOOL_SPECS_MAX_COUNT = 100
_TOOL_DESCRIPTION_MAX_LENGTH = 10000
_TOOL_NAME_PATTERN = re.compile(r"[a-zA-Z0-9_-]{1,64}")


def _validate_length(module, name: str, value: Optional[str], max_length: int) -> None:
    if value is not None and not 1 <= len(value) <= max_length:
        module.fail_json(msg=f"{name} must be 1-{max_length} characters long.")


def validate_task(module, task: str) -> None:
    _validate_length(module, "task", task, _TASK_MAX_LENGTH)


def validate_error(module, error_message: Optional[str], error_type: Optional[str]) -> None:
    _validate_length(module, "error_message", error_message, _ERROR_MESSAGE_MAX_LENGTH)
    _validate_length(module, "error_type", error_type, _ERROR_TYPE_MAX_LENGTH)


def validate_tool_specs(module, tool_specs: Optional[List[Dict[str, Any]]]) -> None:
    if tool_specs is None:
        return
    if len(tool_specs) > _TOOL_SPECS_MAX_COUNT:
        module.fail_json(msg=f"tool_specs must contain at most {_TOOL_SPECS_MAX_COUNT} tools.")
    for spec in tool_specs:
        if not _TOOL_NAME_PATTERN.fullmatch(spec["name"]):
            module.fail_json(
                msg=(
                    f"Invalid tool name '{spec['name']}': it must be 1-64 characters long and contain only "
                    "letters, numbers, underscores, or hyphens."
                )
            )
        _validate_length(module, "tool_specs description", spec["description"], _TOOL_DESCRIPTION_MAX_LENGTH)


def build_tool_specs(tool_specs: Optional[List[Dict[str, Any]]]) -> Optional[List[Dict[str, Any]]]:
    if tool_specs is None:
        return None
    # inputSchema.json is a user-defined JSON document, so its keys are never case-converted.
    return [
        {
            "name": spec["name"],
            "description": spec["description"],
            "inputSchema": {"json": spec["input_schema"]["json"]},
        }
        for spec in tool_specs
    ]


def build_act(summary: Dict[str, Any], workflow_definition_name: str) -> Dict[str, Any]:
    act = camel_dict_to_snake_dict(summary)
    act["workflow_definition_name"] = workflow_definition_name
    return act
