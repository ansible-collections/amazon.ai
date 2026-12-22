#!/usr/bin/python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
---
module: nova_act_act_info
short_description: Gather information about Amazon Nova Act acts
version_added: "3.0.0"
author:
    - Jan Likar (@janlikar)
description:
    - Lists the Amazon Nova Act acts of a workflow definition, optionally narrowed to a workflow run, a session,
      or a single act.
    - Amazon Nova Act does not return the task or tools of an act.
    - A missing workflow definition, workflow run, or session returns an empty list.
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
            - The name of the workflow definition to list acts for.
            - Must be 1 to 40 characters and contain only letters, numbers, underscores, or hyphens.
        type: str
        required: true
    workflow_run_id:
        description:
            - List only the acts of this workflow run.
        type: str
    session_id:
        description:
            - List only the acts of this session.
            - Requires O(workflow_run_id).
        type: str
    act_id:
        description:
            - Return only the act with this ID.
            - Returns an empty list when no listed act has this ID.
        type: str
    sort_order:
        description:
            - The service-side sort order of the listed acts.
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
    - module: amazon.ai.nova_act_act
    - module: amazon.ai.nova_act_session_info
notes:
    - Requires the C(nova-act:ListActs) IAM permission.
"""

EXAMPLES = r"""
- name: List all acts of a Nova Act workflow definition
  amazon.ai.nova_act_act_info:
    workflow_definition_name: "sample-workflow"
  register: acts_info

- name: List the acts of a session, newest first
  amazon.ai.nova_act_act_info:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "11111111-2222-3333-4444-555555555555"
    session_id: "99999999-8888-7777-6666-555555555555"
    sort_order: "descending"
  register: session_acts

- name: Get the status of one act
  amazon.ai.nova_act_act_info:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "11111111-2222-3333-4444-555555555555"
    act_id: "01a2987b-9210-7078-92da-7a33c88a4f6f"
  register: act_info

- name: Show the act status
  ansible.builtin.debug:
    msg: "{{ act_info.acts[0].status }}"
  when: act_info.acts | length > 0
"""

RETURN = r"""
acts:
    description:
        - The acts that match the options.
        - The workflow definition name is the one given in the task.
        - An empty list is returned when no acts match or the workflow definition, workflow run, or session
          does not exist.
    returned: always
    type: list
    elements: dict
    sample:
        - act_id: "01a2987b-9210-7078-92da-7a33c88a4f6f"
          session_id: "99999999-8888-7777-6666-555555555555"
          workflow_run_id: "11111111-2222-3333-4444-555555555555"
          workflow_definition_name: "sample-workflow"
          status: "SUCCEEDED"
          started_at: "2026-12-21T12:02:44.880000+00:00"
          ended_at: "2026-12-21T12:02:45.909000+00:00"
    contains:
        act_id:
            description: The ID of the act.
            returned: always
            type: str
            sample: "01a2987b-9210-7078-92da-7a33c88a4f6f"
        session_id:
            description: The ID of the session that contains the act.
            returned: always
            type: str
            sample: "99999999-8888-7777-6666-555555555555"
        workflow_run_id:
            description: The ID of the workflow run that contains the act's session.
            returned: always
            type: str
            sample: "11111111-2222-3333-4444-555555555555"
        workflow_definition_name:
            description: The name of the workflow definition that contains the act's workflow run.
            returned: always
            type: str
            sample: "sample-workflow"
        status:
            description: The status of the act.
            returned: always
            type: str
            sample: "SUCCEEDED"
        started_at:
            description: When the act started.
            returned: always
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
    description: Informative message about the query.
    returned: always
    type: str
    sample: "Found 1 act(s)."
"""

try:
    import botocore
except ImportError:
    pass  # Handled by AnsibleAWSModule

from ansible_collections.amazon.ai.plugins.module_utils._nova_act_act.act import list_acts
from ansible_collections.amazon.ai.plugins.module_utils.modules import AnsibleAWSAIModule as AnsibleAWSModule
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_uuid
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_workflow_definition_name
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_workflow_run_id

from ansible_collections.amazon.aws.plugins.module_utils.exceptions import AnsibleAWSError


def main() -> None:
    argument_spec = dict(
        workflow_definition_name=dict(type="str", required=True),
        workflow_run_id=dict(type="str"),
        session_id=dict(type="str"),
        act_id=dict(type="str"),
        sort_order=dict(type="str", choices=["ascending", "descending"]),
    )
    module = AnsibleAWSModule(
        argument_spec=argument_spec,
        required_by={"session_id": "workflow_run_id"},
        supports_check_mode=True,
    )
    module.require_boto3_at_least("1.42.1", reason="to use the Nova Act API")
    module.require_botocore_at_least("1.42.1", reason="to use the Nova Act API")
    validate_workflow_definition_name(module, module.params["workflow_definition_name"])
    validate_workflow_run_id(module, module.params["workflow_run_id"])
    validate_uuid(module, "session_id", module.params["session_id"])
    validate_uuid(module, "act_id", module.params["act_id"])

    try:
        try:
            client = module.client("nova-act")
        except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
            module.fail_json_aws(e, msg="Failed to connect to AWS.")

        acts = list_acts(
            client,
            module,
            module.params["workflow_definition_name"],
            module.params["workflow_run_id"],
            module.params["session_id"],
            module.params["sort_order"],
        )
        if acts is None:
            module.exit_json(
                changed=False,
                msg="No acts found: the workflow definition, workflow run, or session was not found.",
                acts=[],
            )
        wanted = module.params["act_id"]
        acts = [act for act in acts if wanted is None or act["act_id"] == wanted]
        module.exit_json(changed=False, msg=f"Found {len(acts)} act(s).", acts=acts)
    except AnsibleAWSError as e:
        module.fail_json_aws_error(e)


if __name__ == "__main__":
    main()
