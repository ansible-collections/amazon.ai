#!/usr/bin/python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
---
module: nova_act_session_info
short_description: Gather information about Amazon Nova Act sessions
version_added: "2.1.0"
author:
    - Jan Likar (@janlikar)
description:
    - Lists the active and past Amazon Nova Act sessions of a workflow run.
    - Amazon Nova Act returns only the ID of each session.
    - A missing workflow definition or workflow run returns an empty list.
    - The Nova Act service is currently available only in the US East (N. Virginia) Region (V(us-east-1)).
attributes:
    check_mode:
        description: Performs the same read-only requests as in normal mode.
        support: full
    diff_mode:
        description: Does not support diff mode.
        support: none
options:
    workflow_definition_name:
        description:
            - The name of the workflow definition that contains the workflow run.
            - Must be 1 to 40 characters and contain only letters, numbers, underscores, or hyphens.
        type: str
        required: true
    workflow_run_id:
        description:
            - The ID of the workflow run to list sessions for.
        type: str
        required: true
    session_id:
        description:
            - Return only the session with this ID.
            - Returns an empty list when the workflow run has no such session.
        type: str
    sort_order:
        description:
            - The service-side sort order of the listed sessions.
        type: str
        choices: ['ascending', 'descending']
extends_documentation_fragment:
    - amazon.ai.common.modules
    - amazon.ai.region.modules
    - amazon.ai.boto3
requirements:
    - python >= 3.9
    - boto3 >= 1.42.1
    - botocore >= 1.42.1
seealso:
    - module: amazon.ai.nova_act_session
    - module: amazon.ai.nova_act_workflow_run_info
notes:
    - Requires the C(nova-act:ListSessions) IAM permission.
"""

EXAMPLES = r"""
- name: List all sessions of a Nova Act workflow run
  amazon.ai.nova_act_session_info:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "11111111-2222-3333-4444-555555555555"
  register: sessions_info

- name: Check whether a session exists
  amazon.ai.nova_act_session_info:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "11111111-2222-3333-4444-555555555555"
    session_id: "99999999-8888-7777-6666-555555555555"
    sort_order: "descending"
  register: session_info

- name: Show the session IDs
  ansible.builtin.debug:
    msg: "{{ sessions_info.sessions | map(attribute='session_id') | list }}"
"""

RETURN = r"""
sessions:
    description:
        - The sessions of the workflow run.
        - Amazon Nova Act returns only the session ID; the parent identifiers are those given in the task.
        - An empty list is returned when no sessions match or the workflow run does not exist.
    returned: always
    type: list
    elements: dict
    sample:
        - session_id: "99999999-8888-7777-6666-555555555555"
          workflow_definition_name: "sample-workflow"
          workflow_run_id: "11111111-2222-3333-4444-555555555555"
    contains:
        session_id:
            description: The ID of the session.
            returned: for each session
            type: str
            sample: "99999999-8888-7777-6666-555555555555"
        workflow_definition_name:
            description: The name of the workflow definition that contains the session's workflow run.
            returned: for each session
            type: str
            sample: "sample-workflow"
        workflow_run_id:
            description: The ID of the workflow run that contains the session.
            returned: for each session
            type: str
            sample: "11111111-2222-3333-4444-555555555555"
msg:
    description: Informative message about the query.
    returned: always
    type: str
    sample: "Found 1 session(s)."
"""

try:
    import botocore
except ImportError:
    pass  # Handled by AnsibleAWSModule

from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.common import build_session
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.session import list_sessions
from ansible_collections.amazon.ai.plugins.module_utils.modules import AnsibleAWSAIModule as AnsibleAWSModule
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_workflow_definition_name
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_workflow_run_id

from ansible_collections.amazon.aws.plugins.module_utils.exceptions import AnsibleAWSError
from ansible_collections.amazon.aws.plugins.module_utils.retries import AWSRetry


def main() -> None:
    argument_spec = dict(
        workflow_definition_name=dict(type="str", required=True),
        workflow_run_id=dict(type="str", required=True),
        session_id=dict(type="str"),
        sort_order=dict(type="str", choices=["ascending", "descending"]),
    )
    module = AnsibleAWSModule(argument_spec=argument_spec, supports_check_mode=True)
    module.require_boto3_at_least("1.42.1", reason="to use the Nova Act API")
    module.require_botocore_at_least("1.42.1", reason="to use the Nova Act API")
    name = module.params["workflow_definition_name"]
    workflow_run_id = module.params["workflow_run_id"]
    validate_workflow_definition_name(module, name)
    validate_workflow_run_id(module, workflow_run_id)

    try:
        try:
            client = module.client("nova-act", retry_decorator=AWSRetry.jittered_backoff())
        except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
            module.fail_json_aws(e, msg="Failed to connect to AWS.")

        session_ids = list_sessions(client, module, name, workflow_run_id, module.params["sort_order"])
        if session_ids is None:
            module.exit_json(
                changed=False,
                msg=f"Workflow run '{workflow_run_id}' in workflow definition '{name}' was not found.",
                sessions=[],
            )

        wanted = module.params["session_id"]
        sessions = [
            build_session(session_id, name, workflow_run_id)
            for session_id in session_ids
            if wanted is None or session_id == wanted
        ]
        module.exit_json(changed=False, msg=f"Found {len(sessions)} session(s).", sessions=sessions)
    except AnsibleAWSError as e:
        module.fail_json_aws_error(e)


if __name__ == "__main__":
    main()
