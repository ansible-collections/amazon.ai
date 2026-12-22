# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

try:
    import botocore
except ImportError:
    pass  # Handled by AnsibleAWSModule

from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import build_act
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import build_tool_specs
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import SORT_ORDER_API_VALUES

from ansible.module_utils.common.dict_transformations import snake_dict_to_camel_dict

from ansible_collections.amazon.aws.plugins.module_utils.botocore import is_boto3_error_code
from ansible_collections.amazon.aws.plugins.module_utils.retries import AWSRetry
from ansible_collections.amazon.aws.plugins.module_utils.transformation import scrub_none_parameters


@AWSRetry.jittered_backoff(retries=10)
def _list_acts(client, **params) -> Optional[List[Dict[str, Any]]]:
    try:
        paginator = client.get_paginator("list_acts")
        return paginator.paginate(**params).build_full_result()["actSummaries"]
    except is_boto3_error_code("ResourceNotFoundException"):
        return None


def list_acts(
    client,
    module,
    workflow_definition_name: str,
    workflow_run_id: Optional[str] = None,
    session_id: Optional[str] = None,
    sort_order: Optional[str] = None,
) -> Optional[List[Dict[str, Any]]]:
    if sort_order is not None:
        sort_order = SORT_ORDER_API_VALUES[sort_order.lower()]
    params = snake_dict_to_camel_dict(
        scrub_none_parameters(
            {
                "workflow_definition_name": workflow_definition_name,
                "workflow_run_id": workflow_run_id,
                "session_id": session_id,
                "sort_order": sort_order,
            }
        )
    )
    try:
        summaries = _list_acts(client, **params)
    except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
        module.fail_json_aws(e, msg=f"Failed to list acts for workflow definition '{workflow_definition_name}'.")
    if summaries is None:
        return None
    return [build_act(summary, workflow_definition_name) for summary in summaries]


def create_act(client, module, existing_act_ids: Set[str]) -> Tuple[bool, Optional[str], Optional[str], str]:
    session_id = module.params["session_id"]
    if module.check_mode:
        return True, None, None, f"Check mode: would have created an act in session '{session_id}'."

    params = snake_dict_to_camel_dict(
        {
            "workflow_definition_name": module.params["workflow_definition_name"],
            "workflow_run_id": module.params["workflow_run_id"],
            "session_id": session_id,
            "task": module.params["task"],
            "client_token": module.params["client_token"],
        }
    )
    tool_specs = build_tool_specs(module.params.get("tool_specs"))
    if tool_specs is not None:
        params["toolSpecs"] = tool_specs
    try:
        response = client.create_act(aws_retry=True, **params)
    except is_boto3_error_code("ConflictException") as e:
        module.fail_json_aws(
            e,
            msg=(
                f"Failed to create act in session '{session_id}'. If client_token was used before, "
                "task and tool_specs must match the original act; they cannot be changed after creation."
            ),
        )
    except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
        module.fail_json_aws(e, msg=f"Failed to create act in session '{session_id}'.")

    act_id = response["actId"]
    if act_id in existing_act_ids:
        return False, act_id, None, f"Act '{act_id}' already exists for this client_token; no changes needed."
    return True, act_id, response["status"], f"Created act '{act_id}'."


def update_act(client, module, act_id: str, current_status: Optional[str]) -> Tuple[bool, str]:
    status = module.params.get("status")
    if status is None or status == current_status:
        return False, ""
    if module.check_mode:
        return True, f"Check mode: would have set the status of act '{act_id}' to {status}."

    params = snake_dict_to_camel_dict(
        {
            "workflow_definition_name": module.params["workflow_definition_name"],
            "workflow_run_id": module.params["workflow_run_id"],
            "session_id": module.params["session_id"],
            "act_id": act_id,
            "status": status,
        }
    )
    error_message = module.params.get("error_message")
    if error_message is not None:
        params["error"] = scrub_none_parameters({"message": error_message, "type": module.params.get("error_type")})
    try:
        client.update_act(aws_retry=True, **params)
    except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
        module.fail_json_aws(e, msg=f"Failed to update act '{act_id}'.")
    return True, f"Set status of act '{act_id}' to {status}."
