# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

try:
    import botocore
except ImportError:
    pass  # Handled by AnsibleAWSModule

from ansible_collections.amazon.ai.plugins.module_utils._nova_act_step.common import snake_calls

from ansible.module_utils.common.dict_transformations import snake_dict_to_camel_dict

from ansible_collections.amazon.aws.plugins.module_utils.transformation import scrub_none_parameters

_API_OPTIONS = (
    "workflow_definition_name",
    "workflow_run_id",
    "session_id",
    "act_id",
    "call_results",
    "previous_step_id",
)


def invoke_act_step(client, module) -> Tuple[List[Dict[str, Any]], Optional[str], str]:
    act_id = module.params["act_id"]
    if module.check_mode:
        return [], None, f"Check mode: would have invoked a step of act '{act_id}'."

    params = snake_dict_to_camel_dict(
        scrub_none_parameters({key: module.params[key] for key in _API_OPTIONS}),
        capitalize_first=False,
    )
    # No retry: an invocation advances the act, and AWS documents no safe replay.
    try:
        response = client.invoke_act_step(**params)
    except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
        module.fail_json_aws(e, msg=f"Failed to invoke a step of act '{act_id}'.")

    step_id = response["stepId"]
    return snake_calls(response.get("calls", [])), step_id, f"Invoked step '{step_id}' of act '{act_id}'."
