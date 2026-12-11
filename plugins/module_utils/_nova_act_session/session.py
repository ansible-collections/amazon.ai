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

from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.common import build_session
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import SORT_ORDER_API_VALUES

from ansible.module_utils.common.dict_transformations import snake_dict_to_camel_dict

from ansible_collections.amazon.aws.plugins.module_utils.botocore import is_boto3_error_code
from ansible_collections.amazon.aws.plugins.module_utils.retries import AWSRetry
from ansible_collections.amazon.aws.plugins.module_utils.transformation import scrub_none_parameters


@AWSRetry.jittered_backoff(retries=10)
def _list_sessions(client, **params) -> Optional[List[Dict[str, Any]]]:
    try:
        paginator = client.get_paginator("list_sessions")
        return paginator.paginate(**params).build_full_result()["sessionSummaries"]
    except is_boto3_error_code("ResourceNotFoundException"):
        return None


def list_sessions(
    client,
    module,
    workflow_definition_name: str,
    workflow_run_id: str,
    sort_order: Optional[str] = None,
) -> Optional[List[str]]:
    if sort_order is not None:
        sort_order = SORT_ORDER_API_VALUES[sort_order.lower()]
    params = snake_dict_to_camel_dict(
        scrub_none_parameters(
            {
                "workflow_definition_name": workflow_definition_name,
                "workflow_run_id": workflow_run_id,
                "sort_order": sort_order,
            }
        )
    )
    try:
        summaries = _list_sessions(client, **params)
    except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
        module.fail_json_aws(e, msg=f"Failed to list sessions for workflow run '{workflow_run_id}'.")
    if summaries is None:
        return None
    return [summary["sessionId"] for summary in summaries]


def create_session(client, module, existing_session_ids: Set[str]) -> Tuple[bool, Dict[str, str], str]:
    workflow_definition_name = module.params["workflow_definition_name"]
    workflow_run_id = module.params["workflow_run_id"]
    if module.check_mode:
        return True, {}, f"Check mode: would have created a session in workflow run '{workflow_run_id}'."

    try:
        response = client.create_session(
            workflowDefinitionName=workflow_definition_name,
            workflowRunId=workflow_run_id,
            clientToken=module.params["client_token"],
        )
    except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
        module.fail_json_aws(e, msg=f"Failed to create session in workflow run '{workflow_run_id}'.")

    session_id = response["sessionId"]
    session = build_session(session_id, workflow_definition_name, workflow_run_id)
    if session_id in existing_session_ids:
        return False, session, f"Session '{session_id}' already exists for this client_token; no changes needed."
    return True, session, f"Created session '{session_id}'."
