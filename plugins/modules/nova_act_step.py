#!/usr/bin/python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
---
module: nova_act_step
short_description: Invoke one Amazon Nova Act step
version_added: "2.1.0"
author:
    - Jan Likar (@janlikar)
description:
    - Invokes one step of an Amazon Nova Act act, sending the results of the previous step's calls and
      returning the calls the model wants executed next.
    - Each invocation advances the act. It is an operation, not a declarative resource, so every run
      reports a change and running the task again invokes another step.
    - Returned calls are not executed. Running the tools they name, and sending their results back in a
      later step, is up to the playbook.
    - The Nova Act service is currently available only in the US East (N. Virginia) Region (V(us-east-1)).
attributes:
    check_mode:
        description: Can run in check mode and report that a step would be invoked without invoking it.
        support: full
    diff_mode:
        description: Does not return details on what has changed.
        support: none
options:
    workflow_definition_name:
        description:
            - The name of the workflow definition that contains the act.
            - Must be 1 to 40 characters and contain only letters, numbers, underscores, or hyphens.
        type: str
        required: true
    workflow_run_id:
        description:
            - The ID of the workflow run that contains the act.
        type: str
        required: true
    session_id:
        description:
            - The ID of the session that contains the act.
        type: str
        required: true
    act_id:
        description:
            - The ID of the act to advance.
        type: str
        required: true
    call_results:
        description:
            - The results of the calls returned by the previous step, or the initial results for the first step.
            - Must contain 1 to 100 items.
        type: list
        elements: dict
        required: true
        suboptions:
            call_id:
                description:
                    - The ID of the call this result answers, as returned in RV(calls[].call_id).
                    - Must be 1 to 100 characters.
                type: str
            content:
                description:
                    - The content of the call result.
                    - Must contain 1 to 100 items.
                type: list
                elements: dict
                required: true
                suboptions:
                    text:
                        description:
                            - The text content of the call result.
                            - Can hold page contents and screenshots. Set C(no_log) on the task to keep it
                              out of logs.
                        type: str
    previous_step_id:
        description:
            - The ID of the previous step, as returned in RV(step_id).
            - Omit for the first step of an act.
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
    - module: amazon.ai.nova_act_session
    - module: amazon.ai.nova_act_workflow_run
notes:
    - Requires C(nova-act:InvokeActStep).
    - AWS does not document whether replaying a step is safe, so throttled or failed invocations are not retried.
"""

EXAMPLES = r"""
- name: Invoke the first step of an act
  amazon.ai.nova_act_step:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "11111111-2222-3333-4444-555555555555"
    session_id: "99999999-8888-7777-6666-555555555555"
    act_id: "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    call_results:
      - content:
          - text: "{{ initial_observation | to_json }}"
  register: first_step

- name: Send the result of a call back and invoke the next step
  amazon.ai.nova_act_step:
    workflow_definition_name: "sample-workflow"
    workflow_run_id: "11111111-2222-3333-4444-555555555555"
    session_id: "99999999-8888-7777-6666-555555555555"
    act_id: "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    previous_step_id: "{{ first_step.step_id }}"
    call_results:
      - call_id: "{{ first_step.calls[0].call_id }}"
        content:
          - text: "{{ tool_output | to_json }}"
"""

RETURN = r"""
calls:
    description:
        - The calls the model requested in this step.
        - An empty list in check mode.
    returned: always
    type: list
    elements: dict
    sample:
        - call_id: "agentClick"
          name: "agentClick"
          input:
            - "<box>82,7,102,98</box>"
    contains:
        call_id:
            description: The ID of the call, to pass back as O(call_results[].call_id) in the next step.
            returned: when not in check mode
            type: str
            sample: "agentClick"
        input:
            description:
                - The input for the call, as returned by AWS.
                - Keys are returned unchanged, without conversion to snake_case.
            returned: when not in check mode
            type: raw
            sample:
                - "<box>82,7,102,98</box>"
        name:
            description: The name of the tool to call.
            returned: when not in check mode
            type: str
            sample: "agentClick"
step_id:
    description:
        - The ID of the invoked step, to pass as O(previous_step_id) in the next step.
        - V(null) in check mode.
    returned: always
    type: str
    sample: "12345678-90ab-cdef-1234-567890abcdef"
msg:
    description: Informative message about the action taken.
    returned: always
    type: str
    sample: "Invoked step '12345678-90ab-cdef-1234-567890abcdef' of act 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'."
"""

try:
    import botocore
except ImportError:
    pass  # Handled by AnsibleAWSModule

from ansible_collections.amazon.ai.plugins.module_utils._nova_act_step.step import invoke_act_step
from ansible_collections.amazon.ai.plugins.module_utils.modules import AnsibleAWSAIModule as AnsibleAWSModule
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_workflow_definition_name
from ansible_collections.amazon.ai.plugins.module_utils.nova_act import validate_workflow_run_id

from ansible_collections.amazon.aws.plugins.module_utils.exceptions import AnsibleAWSError


def main() -> None:
    argument_spec = dict(
        workflow_definition_name=dict(type="str", required=True),
        workflow_run_id=dict(type="str", required=True),
        session_id=dict(type="str", required=True),
        act_id=dict(type="str", required=True),
        call_results=dict(
            type="list",
            elements="dict",
            required=True,
            options=dict(
                call_id=dict(type="str"),
                content=dict(
                    type="list",
                    elements="dict",
                    required=True,
                    options=dict(text=dict(type="str")),
                ),
            ),
        ),
        previous_step_id=dict(type="str"),
    )
    module = AnsibleAWSModule(argument_spec=argument_spec, supports_check_mode=True)
    module.require_boto3_at_least("1.42.1", reason="to use the Nova Act API")
    module.require_botocore_at_least("1.42.1", reason="to use the Nova Act API")
    validate_workflow_definition_name(module, module.params["workflow_definition_name"])
    validate_workflow_run_id(module, module.params["workflow_run_id"])

    try:
        try:
            client = module.client("nova-act")
        except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
            module.fail_json_aws(e, msg="Failed to connect to AWS.")

        calls, step_id, msg = invoke_act_step(client, module)
        module.exit_json(changed=True, msg=msg, calls=calls, step_id=step_id)
    except AnsibleAWSError as e:
        module.fail_json_aws_error(e)


if __name__ == "__main__":
    main()
