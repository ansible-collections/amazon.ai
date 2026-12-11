#!/usr/bin/python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
---
module: nova_act_session
short_description: Create Amazon Nova Act sessions
version_added: "2.1.0"
author:
    - Jan Likar (@janlikar)
description:
    - Creates an Amazon Nova Act session, the stateful context for multi-step agent interactions,
      in an existing workflow run.
    - Sessions are identified only by a server-generated ID. O(client_token) is the idempotency key, so
      a rerun with the same O(client_token) returns the existing session and reports no change.
    - Sessions cannot be updated or deleted. A session ends when its workflow run ends; use
      M(amazon.ai.nova_act_workflow_run) to end or delete the workflow run.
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
            - The desired state of the session.
            - Only V(present) is supported, because Amazon Nova Act cannot delete sessions.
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
            - The ID of the workflow run to create the session in.
            - The workflow run must be in the V(RUNNING) status.
        type: str
        required: true
    client_token:
        description:
            - The idempotency token for the session.
            - Running the module again with the same token returns the same session instead of creating a new one.
            - Must be 33 to 256 characters, contain only letters, numbers, and hyphens, and start and end with
              a letter or number. A UUID, for example from the P(ansible.builtin.to_uuid#filter) filter, fits.
        type: str
        required: true
extends_documentation_fragment:
    - amazon.ai.common.modules
    - amazon.ai.region.modules
    - amazon.ai.boto3
requirements:
    - python >= 3.9
    - boto3 >= 1.42.1
    - botocore >= 1.42.1
seealso:
    - module: amazon.ai.nova_act_session_info
    - module: amazon.ai.nova_act_workflow_run
notes:
    - Requires the C(nova-act:GetWorkflowRun), C(nova-act:ListSessions), and C(nova-act:CreateSession)
      IAM permissions.
"""

EXAMPLES = r"""
- name: Start a Nova Act workflow run
  amazon.ai.nova_act_workflow_run:
    workflow_definition_name: "sample-workflow"
    model_id: "nova-act-v1.0"
    client_info:
      compatibility_version: 1
    wait: false
  register: workflow_run

- name: Create a session in the workflow run
  amazon.ai.nova_act_session:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "{{ workflow_run.workflow_run.workflow_run_id }}"
    client_token: "{{ 'sample-workflow-session-1' | ansible.builtin.to_uuid }}"
  register: nova_act_session

- name: Show the session ID
  ansible.builtin.debug:
    msg: "{{ nova_act_session.session.session_id }}"
"""

RETURN = r"""
session:
    description:
        - The session.
        - Amazon Nova Act returns only the session ID; the parent identifiers are those given in the task.
        - An empty dictionary in check mode.
    returned: always
    type: dict
    sample:
        session_id: "99999999-8888-7777-6666-555555555555"
        workflow_definition_name: "sample-workflow"
        workflow_run_id: "11111111-2222-3333-4444-555555555555"
    contains:
        session_id:
            description: The ID of the session.
            returned: when not in check mode
            type: str
            sample: "99999999-8888-7777-6666-555555555555"
        workflow_definition_name:
            description: The name of the workflow definition that contains the session's workflow run.
            returned: when not in check mode
            type: str
            sample: "sample-workflow"
        workflow_run_id:
            description: The ID of the workflow run that contains the session.
            returned: when not in check mode
            type: str
            sample: "11111111-2222-3333-4444-555555555555"
msg:
    description: Informative message about the action taken.
    returned: always
    type: str
    sample: "Created session '99999999-8888-7777-6666-555555555555'."
"""

from typing import Any
from typing import Dict
from typing import Optional

try:
    import botocore
except ImportError:
    pass  # Handled by AnsibleAWSModule

from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.common import validate_client_token
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.session import create_session
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.session import list_sessions
from ansible_collections.amazon.ai.plugins.module_utils.modules import AnsibleAWSAIModule as AnsibleAWSModule
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import get_workflow_run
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
            session={},
        )
        return
    status = workflow_run.get("status")
    if status != "RUNNING":
        module.fail_json(
            msg=(
                f"Workflow run '{workflow_run_id}' is {status}; "
                "sessions can only be created in a RUNNING workflow run."
            ),
            changed=False,
            session={},
        )


def main() -> None:
    argument_spec = dict(
        state=dict(type="str", default="present", choices=["present"]),
        workflow_definition_name=dict(type="str", required=True),
        workflow_run_id=dict(type="str", required=True),
        client_token=dict(type="str", required=True, no_log=True),
    )
    module = AnsibleAWSModule(argument_spec=argument_spec, supports_check_mode=True)
    module.require_boto3_at_least("1.42.1", reason="to use the Nova Act API")
    module.require_botocore_at_least("1.42.1", reason="to use the Nova Act API")
    name = module.params["workflow_definition_name"]
    workflow_run_id = module.params["workflow_run_id"]
    validate_workflow_definition_name(module, name)
    validate_workflow_run_id(module, workflow_run_id)
    validate_client_token(module, module.params["client_token"])

    try:
        try:
            client = module.client("nova-act", retry_decorator=AWSRetry.jittered_backoff())
        except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
            module.fail_json_aws(e, msg="Failed to connect to AWS.")

        workflow_run = get_workflow_run(client, module, name, workflow_run_id)
        _workflow_run_status_check(module, workflow_run)

        existing_session_ids = set()
        if not module.check_mode:
            existing_session_ids = set(list_sessions(client, module, name, workflow_run_id) or [])
        changed, session, msg = create_session(client, module, existing_session_ids)

        module.exit_json(changed=changed, msg=msg, session=session)
    except AnsibleAWSError as e:
        module.fail_json_aws_error(e)


if __name__ == "__main__":
    main()
