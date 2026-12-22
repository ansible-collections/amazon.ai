#!/usr/bin/python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
---
module: nova_act_act
short_description: Create Amazon Nova Act acts and report their outcome
version_added: "3.0.0"
author:
    - Jan Likar (@janlikar)
description:
    - Creates an Amazon Nova Act act, a single AI task with the tools the agent may call, in a session of
      a running workflow run.
    - Optionally sets the final status of the act, V(SUCCEEDED) or V(FAILED), to report its outcome.
    - Acts are identified only by a server-generated ID. O(client_token) is the idempotency key, so a rerun
      with the same O(client_token) and the same O(task) and O(tool_specs) returns the existing act.
    - O(task) and O(tool_specs) cannot be changed after the act is created. Changing them while reusing
      O(client_token) fails; use a new O(client_token) to create a new act.
    - Acts cannot be deleted. They end when their workflow run ends; use M(amazon.ai.nova_act_workflow_run)
      to end or delete the workflow run.
    - The Nova Act service is currently available only in the US East (N. Virginia) Region (V(us-east-1)).
attributes:
    check_mode:
        description:
            - Can run in check mode without changing the target.
            - Always reports a change, because AWS offers no way to check whether O(client_token) was already used.
        support: full
    diff_mode:
        description: Does not support diff mode.
        support: none
options:
    state:
        description:
            - The desired state of the act.
            - Only V(present) is supported, because Amazon Nova Act cannot delete acts.
        type: str
        choices: ['present']
        default: present
    workflow_definition_name:
        description:
            - The name of the workflow definition that contains the workflow run.
            - Must be 1 to 40 characters and contain only letters, numbers, underscores, or hyphens.
        type: str
        required: true
    workflow_run_id:
        description:
            - The ID of the workflow run that contains the session.
            - The workflow run must be in the V(RUNNING) status.
        type: str
        required: true
    session_id:
        description:
            - The ID of the session to create the act in.
        type: str
        required: true
    client_token:
        description:
            - The idempotency token for the act.
            - Running the module again with the same token returns the same act instead of creating a new one.
            - Must be 33 to 256 characters, contain only letters, numbers, and hyphens, and start and end with
              a letter or number. A UUID, for example from the P(ansible.builtin.to_uuid#filter) filter, fits.
        type: str
        required: true
    task:
        description:
            - The task for the agent, in natural language.
            - Must be 1 to 10000 characters.
            - Cannot be changed after the act is created.
        type: str
        required: true
    tool_specs:
        description:
            - The tools the agent may call while it works on the act.
            - Up to 100 tools.
            - Cannot be changed after the act is created.
        type: list
        elements: dict
        suboptions:
            name:
                description:
                    - The name of the tool.
                    - Must be 1 to 64 characters and contain only letters, numbers, underscores, or hyphens.
                type: str
                required: true
            description:
                description:
                    - The description of the tool, 1 to 10000 characters.
                type: str
                required: true
            input_schema:
                description:
                    - The schema of the tool's input.
                type: dict
                required: true
                suboptions:
                    json:
                        description:
                            - The input schema as a JSON value, typically a JSON Schema object.
                            - Passed to AWS unchanged.
                        type: raw
                        required: true
    status:
        description:
            - The final status to set on the act.
            - Set only when it differs from the act's current status. The status of an act that has already
              ended cannot be changed.
            - When not set, the status is not changed.
        type: str
        choices: ['SUCCEEDED', 'FAILED']
    error_message:
        description:
            - An error message to record with O(status), 1 to 10000 characters.
            - Sent only when the module changes the status, because AWS does not return it.
        type: str
    error_type:
        description:
            - An error type to record with O(error_message), 1 to 100 characters.
            - Sent only when the module changes the status, because AWS does not return it.
        type: str
extends_documentation_fragment:
    - amazon.ai.common.modules
    - amazon.ai.region.modules
    - amazon.ai.boto3
requirements:
    - python >= 3.9
    - boto3 >= 1.42.1
    - botocore >= 1.42.1
seealso:
    - module: amazon.ai.nova_act_act_info
    - module: amazon.ai.nova_act_session
notes:
    - Requires the C(nova-act:GetWorkflowRun), C(nova-act:ListActs), C(nova-act:CreateAct), and
      C(nova-act:UpdateAct) IAM permissions.
"""

EXAMPLES = r"""
- name: Create a session in a running Nova Act workflow run
  amazon.ai.nova_act_session:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "{{ workflow_run.workflow_run.workflow_run_id }}"
    client_token: "{{ 'sample-workflow-session-1' | ansible.builtin.to_uuid }}"
  register: nova_act_session

- name: Define the tools the agent may call
  ansible.builtin.set_fact:
    act_tool_specs:
      - name: "lookup_price"
        description: "Looks up the price of an item by its ID."
        input_schema:
          json:
            type: "object"
            properties:
              itemId:
                type: "string"
            required:
              - "itemId"

- name: Create an act with a tool
  amazon.ai.nova_act_act:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "{{ workflow_run.workflow_run.workflow_run_id }}"
    session_id: "{{ nova_act_session.session.session_id }}"
    client_token: "{{ 'sample-workflow-act-1' | ansible.builtin.to_uuid }}"
    task: "Find the price of the item on the open page."
    tool_specs: "{{ act_tool_specs }}"
  register: nova_act_act

# The same client_token, task and tool_specs identify the act created above.
- name: Report that the act succeeded
  amazon.ai.nova_act_act:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "{{ workflow_run.workflow_run.workflow_run_id }}"
    session_id: "{{ nova_act_session.session.session_id }}"
    client_token: "{{ 'sample-workflow-act-1' | ansible.builtin.to_uuid }}"
    task: "Find the price of the item on the open page."
    tool_specs: "{{ act_tool_specs }}"
    status: "SUCCEEDED"

- name: Report that an act failed
  amazon.ai.nova_act_act:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "{{ workflow_run.workflow_run.workflow_run_id }}"
    session_id: "{{ nova_act_session.session.session_id }}"
    client_token: "{{ 'sample-workflow-act-2' | ansible.builtin.to_uuid }}"
    task: "Add the item to the cart."
    status: "FAILED"
    error_message: "The item is out of stock."
    error_type: "OutOfStock"
"""

RETURN = r"""
act:
    description:
        - The act.
        - The workflow definition name is the one given in the task.
        - An empty dictionary in check mode.
    returned: always
    type: dict
    sample:
        act_id: "01a2987b-9210-7078-92da-7a33c88a4f6f"
        session_id: "99999999-8888-7777-6666-555555555555"
        workflow_run_id: "11111111-2222-3333-4444-555555555555"
        workflow_definition_name: "sample-workflow"
        status: "SUCCEEDED"
        started_at: "2026-12-21T12:02:44.880000+00:00"
        ended_at: "2026-12-21T12:02:45.909000+00:00"
    contains:
        act_id:
            description: The ID of the act.
            returned: when not in check mode
            type: str
            sample: "01a2987b-9210-7078-92da-7a33c88a4f6f"
        session_id:
            description: The ID of the session that contains the act.
            returned: when not in check mode
            type: str
            sample: "99999999-8888-7777-6666-555555555555"
        workflow_run_id:
            description: The ID of the workflow run that contains the act's session.
            returned: when not in check mode
            type: str
            sample: "11111111-2222-3333-4444-555555555555"
        workflow_definition_name:
            description: The name of the workflow definition that contains the act's workflow run.
            returned: when not in check mode
            type: str
            sample: "sample-workflow"
        status:
            description: The status of the act.
            returned: when not in check mode
            type: str
            sample: "PENDING_CLIENT_ACTION"
        started_at:
            description: When the act started.
            returned: when not in check mode and the act is listed by AWS
            type: str
            sample: "2026-12-21T12:02:44.880000+00:00"
        ended_at:
            description: When the act ended.
            returned: when the act has ended
            type: str
            sample: "2026-12-21T12:02:45.909000+00:00"
        trace_location:
            description: Where the trace of the act is stored.
            returned: when AWS reports a trace location
            type: dict
            sample:
                location_type: "S3"
                location: "s3://amzn-s3-demo-bucket/traces/act"
            contains:
                location_type:
                    description: The type of the trace location.
                    returned: always
                    type: str
                    sample: "S3"
                location:
                    description: The trace location.
                    returned: always
                    type: str
                    sample: "s3://amzn-s3-demo-bucket/traces/act"
msg:
    description: Informative message about the action taken.
    returned: always
    type: str
    sample: "Created act '01a2987b-9210-7078-92da-7a33c88a4f6f'."
"""

from typing import Any
from typing import Dict
from typing import Optional

try:
    import botocore
except ImportError:
    pass  # Handled by AnsibleAWSModule

from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.act import create_act
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.act import list_acts
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.act import update_act
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import ACT_TERMINAL_STATUSES
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import validate_error
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import validate_task
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.common import validate_tool_specs
from ansible_collections.amazon.ai.plugins.module_utils.modules import AnsibleAWSAIModule as AnsibleAWSModule
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import get_workflow_run
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_client_token
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_uuid
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_workflow_definition_name
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_workflow_run_id

from ansible_collections.amazon.aws.plugins.module_utils.exceptions import AnsibleAWSError
from ansible_collections.amazon.aws.plugins.module_utils.retries import AWSRetry


def _workflow_run_status_check(module, workflow_run: Optional[Dict[str, Any]]) -> None:
    name = module.params["workflow_definition_name"]
    workflow_run_id = module.params["workflow_run_id"]
    if workflow_run is None:
        module.fail_json(
            msg=f"Workflow run '{workflow_run_id}' in workflow definition '{name}' does not exist.",
            changed=False,
            act={},
        )
    status = workflow_run.get("status")
    if status != "RUNNING":
        module.fail_json(
            msg=(
                f"Workflow run '{workflow_run_id}' is {status}; "
                "acts can only be created or updated in a RUNNING workflow run."
            ),
            changed=False,
            act={},
        )


def _act_status_check(module, act: Dict[str, Any], changed: bool) -> None:
    desired_status = module.params["status"]
    current_status = act.get("status")
    if desired_status is not None and current_status in ACT_TERMINAL_STATUSES and current_status != desired_status:
        module.fail_json(
            msg=f"Act '{act['act_id']}' is {current_status}; the status of a finished act cannot be changed.",
            changed=changed,
            act=act,
        )


def _find_act(client, module, act_id: str) -> Optional[Dict[str, Any]]:
    acts = list_acts(
        client,
        module,
        module.params["workflow_definition_name"],
        module.params["workflow_run_id"],
        module.params["session_id"],
    )
    return next((act for act in acts or [] if act["act_id"] == act_id), None)


def _act_from_ids(module, act_id: str, status: Optional[str]) -> Dict[str, Any]:
    return {
        "act_id": act_id,
        "session_id": module.params["session_id"],
        "workflow_run_id": module.params["workflow_run_id"],
        "workflow_definition_name": module.params["workflow_definition_name"],
        "status": status,
    }


def _validate(module) -> None:
    validate_workflow_definition_name(module, module.params["workflow_definition_name"])
    validate_workflow_run_id(module, module.params["workflow_run_id"])
    validate_uuid(module, "session_id", module.params["session_id"])
    validate_client_token(module, module.params["client_token"])
    validate_task(module, module.params["task"])
    validate_tool_specs(module, module.params["tool_specs"])
    validate_error(module, module.params["error_message"], module.params["error_type"])


def main() -> None:
    argument_spec = dict(
        state=dict(type="str", default="present", choices=["present"]),
        workflow_definition_name=dict(type="str", required=True),
        workflow_run_id=dict(type="str", required=True),
        session_id=dict(type="str", required=True),
        client_token=dict(type="str", required=True, no_log=True),
        task=dict(type="str", required=True),
        tool_specs=dict(
            type="list",
            elements="dict",
            options=dict(
                name=dict(type="str", required=True),
                description=dict(type="str", required=True),
                input_schema=dict(
                    type="dict",
                    required=True,
                    options=dict(json=dict(type="raw", required=True)),
                ),
            ),
        ),
        status=dict(type="str", choices=["SUCCEEDED", "FAILED"]),
        error_message=dict(type="str"),
        error_type=dict(type="str"),
    )
    module = AnsibleAWSModule(
        argument_spec=argument_spec,
        required_by={"error_message": "status", "error_type": "error_message"},
        supports_check_mode=True,
    )
    module.require_boto3_at_least("1.42.1", reason="to use the Nova Act API")
    module.require_botocore_at_least("1.42.1", reason="to use the Nova Act API")
    _validate(module)
    status = module.params["status"]

    try:
        try:
            client = module.client("nova-act", retry_decorator=AWSRetry.jittered_backoff())
        except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
            module.fail_json_aws(e, msg="Failed to connect to AWS.")

        workflow_run = get_workflow_run(
            client, module, module.params["workflow_definition_name"], module.params["workflow_run_id"]
        )
        _workflow_run_status_check(module, workflow_run)

        if module.check_mode:
            changed, _act_id, _status, msg = create_act(client, module, set())
            if status is not None:
                msg = f"{msg[:-1]} and set its status to {status}."
            module.exit_json(changed=changed, msg=msg, act={})

        existing = {
            act["act_id"]: act
            for act in list_acts(
                client,
                module,
                module.params["workflow_definition_name"],
                module.params["workflow_run_id"],
                module.params["session_id"],
            )
            or []
        }
        created, act_id, created_status, msg = create_act(client, module, set(existing))
        # CreateAct repeats the act's initial status for a reused token, so an existing act's
        # current status comes from the listing.
        act = existing[act_id] if act_id in existing else _act_from_ids(module, act_id, created_status)

        _act_status_check(module, act, created)
        updated, update_msg = update_act(client, module, act_id, act["status"])
        if updated:
            msg = f"Created act '{act_id}' and set its status to {status}." if created else update_msg

        if created or updated:
            act = _find_act(client, module, act_id) or _act_from_ids(
                module, act_id, status if updated else act["status"]
            )
        module.exit_json(changed=created or updated, msg=msg, act=act)
    except AnsibleAWSError as e:
        module.fail_json_aws_error(e)


if __name__ == "__main__":
    main()
