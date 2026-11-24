#!/usr/bin/python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
---
module: sagemaker_project
short_description: Manage Amazon SageMaker AI Projects
version_added: "2.1.0"
description:
    - Create, update, and delete Amazon SageMaker AI Projects.
    - A Project provisions its resources from either an AWS Service Catalog product or a CloudFormation template provider.
    - Updating a Project that is in use can cause resources that were already created to be lost.
options:
    state:
        description:
            - The desired state of the Project.
        type: str
        choices: [present, absent]
        default: present
    project_name:
        description:
            - The name of the Project to manage.
            - The name is 1 to 32 characters long and cannot be changed after creation.
        type: str
        required: true
        aliases: [name]
    project_description:
        description:
            - A description of the Project.
            - This setting can be updated in place.
        type: str
    service_catalog_provisioning_details:
        description:
            - The Service Catalog product used to provision the Project.
            - Mutually exclusive with O(template_providers).
            - One of O(service_catalog_provisioning_details) or O(template_providers) is required to create a Project.
            - A Project cannot be switched between Service Catalog and a template provider after creation.
        type: dict
        suboptions:
            product_id:
                description:
                    - The ID of the Service Catalog product to provision.
                    - This setting is create-only.
                type: str
                required: true
            provisioning_artifact_id:
                description:
                    - The ID of the provisioning artifact (product version).
                    - When omitted at creation, the latest artifact of the product is used.
                    - This setting can be updated in place.
                type: str
            path_id:
                description:
                    - The path identifier of the product.
                    - Required by AWS when the product has more than one path.
                    - This setting is create-only.
                type: str
            provisioning_parameters:
                description:
                    - The parameters passed to the Service Catalog product.
                    - This setting can be updated in place.
                type: list
                elements: dict
                suboptions:
                    key:
                        description:
                            - The parameter key.
                        type: str
                        required: true
                    value:
                        description:
                            - The parameter value.
                        type: str
    template_providers:
        description:
            - The CloudFormation template provider used to provision the Project.
            - Exactly one entry must be given.
            - Mutually exclusive with O(service_catalog_provisioning_details).
            - One of O(service_catalog_provisioning_details) or O(template_providers) is required to create a Project.
            - A Project cannot be switched between Service Catalog and a template provider after creation.
        type: list
        elements: dict
        suboptions:
            cfn_template_provider:
                description:
                    - The CloudFormation template provider.
                type: dict
                required: true
                suboptions:
                    template_name:
                        description:
                            - The name of the template provider.
                            - This setting is create-only.
                        type: str
                        required: true
                    template_url:
                        description:
                            - The HTTPS URL of the CloudFormation template.
                            - This setting can be updated in place.
                        type: str
                        required: true
                    role_arn:
                        description:
                            - The ARN of the IAM role that CloudFormation assumes to create the stack.
                            - This setting is create-only.
                        type: str
                    parameters:
                        description:
                            - The parameters passed to the CloudFormation stack.
                            - This setting can be updated in place.
                        type: list
                        elements: dict
                        suboptions:
                            key:
                                description:
                                    - The parameter key.
                                type: str
                                required: true
                            value:
                                description:
                                    - The parameter value.
                                type: str
    tags:
        description:
            - Tags to associate with the Project.
        type: dict
        aliases: [resource_tags]
    purge_tags:
        description:
            - Whether to remove tags not specified in O(tags).
        type: bool
        default: true
    wait:
        description:
            - Whether to wait for create, update, and delete operations to complete.
        type: bool
        default: true
    wait_timeout:
        description:
            - How long, in seconds, to wait for a Project lifecycle operation to complete.
        type: int
        default: 600
notes:
    - Required IAM actions include sagemaker:CreateProject, sagemaker:DescribeProject,
      sagemaker:UpdateProject, sagemaker:DeleteProject, sagemaker:ListTags,
      sagemaker:AddTags, and sagemaker:DeleteTags.
    - Project creation, updates, and deletion are asynchronous lifecycle operations.
extends_documentation_fragment:
    - amazon.ai.common.modules
    - amazon.ai.region.modules
    - amazon.ai.boto3
attributes:
    check_mode:
        description: Can run in check mode and report what would change without changing the target.
        support: full
seealso:
    - module: amazon.ai.sagemaker_project_info
      description: Gather information about SageMaker Projects.
author:
    - Peter Grlica (@petergrlica)
"""

EXAMPLES = r"""
- name: Create a SageMaker Project from a Service Catalog product
  amazon.ai.sagemaker_project:
    project_name: "ml-project"
    project_description: "Model building and deployment"
    service_catalog_provisioning_details:
      product_id: "prod-0123456789abc"
      provisioning_artifact_id: "pa-0123456789abc"
      provisioning_parameters:
        - key: "ModelName"
          value: "my-model"
    tags:
      environment: "production"

- name: Create a SageMaker Project from a CloudFormation template provider
  amazon.ai.sagemaker_project:
    project_name: "ml-cfn-project"
    template_providers:
      - cfn_template_provider:
          template_name: "ml-template"
          template_url: "https://example-bucket.s3.amazonaws.com/template.yaml"
          role_arn: "arn:aws:iam::123456789012:role/ProjectLaunchRole"

- name: Update the description of a Project
  amazon.ai.sagemaker_project:
    project_name: "ml-project"
    project_description: "Updated description"

- name: Delete a SageMaker Project
  amazon.ai.sagemaker_project:
    project_name: "ml-project"
    state: absent
"""

RETURN = r"""
project:
    description: The SageMaker Project, containing the complete DescribeProject response.
    returned: on success when O(state=present), or in check mode when the Project exists
    type: dict
    contains:
        project_arn:
            description: The Amazon Resource Name of the Project.
            type: str
            sample: "arn:aws:sagemaker:us-east-1:123456789012:project/ml-project"
        project_name:
            description: The name of the Project.
            type: str
            sample: "ml-project"
        project_id:
            description: The ID of the Project.
            type: str
            sample: "p-0123456789ab"
        project_description:
            description: The description of the Project.
            type: str
            sample: "Model building and deployment"
        project_status:
            description: The status of the Project.
            type: str
            sample: "CreateCompleted"
        service_catalog_provisioning_details:
            description: The Service Catalog product used to provision the Project.
            type: dict
            sample:
                product_id: "prod-0123456789abc"
                provisioning_artifact_id: "pa-0123456789abc"
            contains:
                product_id:
                    description: The ID of the Service Catalog product.
                    type: str
                    sample: "prod-0123456789abc"
                provisioning_artifact_id:
                    description: The ID of the provisioning artifact.
                    type: str
                    sample: "pa-0123456789abc"
                path_id:
                    description: The path identifier of the product.
                    type: str
                    sample: "lpv2-0123456789abc"
                provisioning_parameters:
                    description: The parameters passed to the Service Catalog product.
                    type: list
                    elements: dict
                    sample:
                        - key: "ModelName"
                          value: "my-model"
        service_catalog_provisioned_product_details:
            description: Details of the provisioned Service Catalog product.
            type: dict
            sample:
                provisioned_product_id: "pp-0123456789abc"
                provisioned_product_status_message: "AVAILABLE"
            contains:
                provisioned_product_id:
                    description: The ID of the provisioned product.
                    type: str
                    sample: "pp-0123456789abc"
                provisioned_product_status_message:
                    description: The status message of the provisioned product.
                    type: str
                    sample: "AVAILABLE"
        template_provider_details:
            description: Details of the CloudFormation template provider.
            type: list
            elements: dict
            sample:
                - cfn_template_provider_detail:
                      template_name: "ml-template"
                      template_url: "https://example-bucket.s3.amazonaws.com/template.yaml"
            contains:
                cfn_template_provider_detail:
                    description: The CloudFormation template provider details.
                    type: dict
                    contains:
                        template_name:
                            description: The name of the template provider.
                            type: str
                            sample: "ml-template"
                        template_url:
                            description: The URL of the CloudFormation template.
                            type: str
                            sample: "https://example-bucket.s3.amazonaws.com/template.yaml"
                        role_arn:
                            description: The ARN of the role CloudFormation assumes.
                            type: str
                            sample: "arn:aws:iam::123456789012:role/ProjectLaunchRole"
                        parameters:
                            description: The parameters passed to the CloudFormation stack.
                            type: list
                            elements: dict
                            sample:
                                - key: "ModelName"
                                  value: "my-model"
                        stack_detail:
                            description: Details of the CloudFormation stack.
                            type: dict
                            contains:
                                name:
                                    description: The name of the stack.
                                    type: str
                                    sample: "sagemaker-ml-cfn-project"
                                id:
                                    description: The ID of the stack.
                                    type: str
                                    sample: "arn:aws:cloudformation:us-east-1:123456789012:stack/sagemaker-ml-cfn-project/abc"
                                status_message:
                                    description: The status message of the stack.
                                    type: str
                                    sample: "CREATE_COMPLETE"
        created_by:
            description: The identity that created the Project.
            type: dict
            contains:
                user_profile_arn:
                    description: The ARN of the user profile.
                    type: str
                    sample: "arn:aws:sagemaker:us-east-1:123456789012:user-profile/d-0123456789ab/ml-engineer"
                user_profile_name:
                    description: The name of the user profile.
                    type: str
                    sample: "ml-engineer"
                domain_id:
                    description: The ID of the Domain.
                    type: str
                    sample: "d-0123456789ab"
                iam_identity:
                    description: The IAM identity.
                    type: dict
                    contains:
                        arn:
                            description: The ARN of the IAM identity.
                            type: str
                            sample: "arn:aws:iam::123456789012:user/example"
                        principal_id:
                            description: The principal ID of the IAM identity.
                            type: str
                            sample: "AIDAEXAMPLE"
                        source_identity:
                            description: The source identity.
                            type: str
                            sample: "example"
        last_modified_by:
            description: The identity that last modified the Project.
            type: dict
            contains:
                user_profile_arn:
                    description: The ARN of the user profile.
                    type: str
                    sample: "arn:aws:sagemaker:us-east-1:123456789012:user-profile/d-0123456789ab/ml-engineer"
                user_profile_name:
                    description: The name of the user profile.
                    type: str
                    sample: "ml-engineer"
                domain_id:
                    description: The ID of the Domain.
                    type: str
                    sample: "d-0123456789ab"
                iam_identity:
                    description: The IAM identity.
                    type: dict
                    contains:
                        arn:
                            description: The ARN of the IAM identity.
                            type: str
                            sample: "arn:aws:iam::123456789012:user/example"
                        principal_id:
                            description: The principal ID of the IAM identity.
                            type: str
                            sample: "AIDAEXAMPLE"
                        source_identity:
                            description: The source identity.
                            type: str
                            sample: "example"
        creation_time:
            description: The time when the Project was created.
            type: str
            sample: "2025-01-01T12:00:00Z"
        last_modified_time:
            description: The time when the Project was last modified.
            type: str
            sample: "2025-01-01T12:00:00Z"
        tags:
            description: The tags of the Project, returned only when O(tags) is set.
            type: dict
            sample:
                environment: "production"
    sample:
        project_arn: "arn:aws:sagemaker:us-east-1:123456789012:project/ml-project"
        project_name: "ml-project"
        project_id: "p-0123456789ab"
        project_status: "CreateCompleted"
changed:
    description: Whether the module changed the Project.
    returned: always
    type: bool
    sample: true
msg:
    description: Informative message about the action.
    returned: always
    type: str
    sample: "Project ml-project created successfully."
"""

try:
    import botocore
except ImportError:
    pass  # Handled by AnsibleAWSModule

from typing import Any
from typing import Dict
from typing import Optional
from typing import Tuple

from ansible_collections.amazon.ai.plugins.module_utils.modules import AnsibleAWSAIModule as AnsibleAWSModule
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import ProjectStatus
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import create_project
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import delete_project
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import describe_project
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import ensure_project_create_only_unchanged
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import list_tags
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import project_needs_update
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import project_to_snake_dict
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import reconcile_sagemaker_tags
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import update_project
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import wait_for_project_status

from ansible_collections.amazon.aws.plugins.module_utils.exceptions import AnsibleAWSError
from ansible_collections.amazon.aws.plugins.module_utils.retries import AWSRetry


def _project_result(client, module: AnsibleAWSModule, project: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if project is None:
        return {}
    tags = list_tags(client, project["ProjectArn"]) if module.params.get("tags") is not None else None
    return project_to_snake_dict(project, tags)


def _project_status_check(
    client,
    module: AnsibleAWSModule,
    project: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    if not project:
        return project

    project_name = module.params["project_name"]
    status = project["ProjectStatus"]
    if status in (ProjectStatus.CREATE_COMPLETED, ProjectStatus.UPDATE_COMPLETED):
        return project

    if status == ProjectStatus.DELETE_COMPLETED:
        if module.params["state"] == "absent":
            module.exit_json(changed=False, msg=f"Project {project_name} is deleted.", project={})
        module.fail_json(msg=f"Project {project_name} is deleted and cannot be managed until AWS removes it.")

    if status in (ProjectStatus.CREATE_FAILED, ProjectStatus.UPDATE_FAILED, ProjectStatus.DELETE_FAILED):
        if module.params["state"] == "absent":
            return project
        module.fail_json(msg=f"Cannot manage Project {project_name} while it is in terminal status {status}.")

    awaited_statuses = {
        ProjectStatus.PENDING.value: ProjectStatus.CREATE_COMPLETED,
        ProjectStatus.CREATE_IN_PROGRESS.value: ProjectStatus.CREATE_COMPLETED,
        ProjectStatus.UPDATE_IN_PROGRESS.value: ProjectStatus.UPDATE_COMPLETED,
        ProjectStatus.DELETE_IN_PROGRESS.value: ProjectStatus.DELETE_COMPLETED,
    }
    awaited = awaited_statuses.get(status)
    if awaited is None:
        module.fail_json(msg=f"Cannot manage Project {project_name} while it is in unknown status {status}.")

    if status == ProjectStatus.DELETE_IN_PROGRESS and module.params["state"] == "present":
        module.fail_json(msg=f"Cannot manage Project {project_name} while it is being deleted.")

    if module.check_mode or not module.params["wait"]:
        if module.check_mode and module.params["state"] == "absent" and status != ProjectStatus.DELETE_IN_PROGRESS:
            module.exit_json(
                changed=True,
                msg=f"Check mode: would have deleted Project {project_name}.",
                project=_project_result(client, module, project),
            )
        reason = "check mode" if module.check_mode else "not waiting"
        module.exit_json(
            changed=False,
            msg=f"Project {project_name} is currently in {status} state ({reason}).",
            project=_project_result(client, module, project),
        )

    wait_for_project_status(client, module, project_name, awaited)
    if awaited == ProjectStatus.DELETE_COMPLETED:
        module.exit_json(changed=False, msg=f"Project {project_name} is deleted.", project={})
    return describe_project(client, project_name)


def _present(
    client,
    module: AnsibleAWSModule,
    existing: Optional[Dict[str, Any]],
) -> Tuple[bool, Dict[str, Any]]:
    project_name = module.params["project_name"]
    if existing is None:
        providers = ("service_catalog_provisioning_details", "template_providers")
        if not any(module.params.get(option) for option in providers):
            module.fail_json(
                msg=f"Creating Project {project_name} requires one of service_catalog_provisioning_details "
                "or template_providers."
            )
        changed, msg = create_project(client, module)
        if module.check_mode:
            return changed, {"msg": msg, "project": {}}
        existing = describe_project(client, project_name)
        if existing is None:
            module.fail_json(msg=f"Project {project_name} was not found after it was created.")
        return changed, {"msg": msg, "project": _project_result(client, module, existing)}

    ensure_project_create_only_unchanged(module, existing)
    properties_to_update = project_needs_update(existing, module)
    if properties_to_update:
        update_changed, msg = update_project(client, module, properties_to_update)
    else:
        update_changed = False
        msg = f"Project {project_name} is already up to date."

    tags_changed = reconcile_sagemaker_tags(client, module, existing["ProjectArn"])
    changed = update_changed or tags_changed
    if tags_changed and not update_changed:
        msg = f"Check mode: would have updated tags for Project {project_name}."
        if not module.check_mode:
            msg = f"Project {project_name} tags updated successfully."
    if changed and not module.check_mode:
        existing = describe_project(client, project_name)
        if existing is None:
            module.fail_json(msg=f"Project {project_name} was not found after it was updated.")
    return changed, {"msg": msg, "project": _project_result(client, module, existing)}


def _absent(
    client,
    module: AnsibleAWSModule,
    existing: Optional[Dict[str, Any]],
) -> Tuple[bool, Dict[str, Any]]:
    project_name = module.params["project_name"]
    if existing is None:
        return False, {"msg": f"Project {project_name} does not exist.", "project": {}}

    changed, msg = delete_project(client, module)
    return changed, {"msg": msg, "project": _project_result(client, module, existing) if module.check_mode else {}}


def main() -> None:
    key_value_options = dict(key=dict(type="str", required=True, no_log=False), value=dict(type="str"))
    module = AnsibleAWSModule(
        argument_spec=dict(
            state=dict(type="str", default="present", choices=["present", "absent"]),
            project_name=dict(type="str", required=True, aliases=["name"]),
            project_description=dict(type="str"),
            service_catalog_provisioning_details=dict(
                type="dict",
                options=dict(
                    product_id=dict(type="str", required=True),
                    provisioning_artifact_id=dict(type="str"),
                    path_id=dict(type="str"),
                    provisioning_parameters=dict(type="list", elements="dict", options=key_value_options),
                ),
            ),
            template_providers=dict(
                type="list",
                elements="dict",
                options=dict(
                    cfn_template_provider=dict(
                        type="dict",
                        required=True,
                        options=dict(
                            template_name=dict(type="str", required=True),
                            template_url=dict(type="str", required=True),
                            role_arn=dict(type="str"),
                            parameters=dict(type="list", elements="dict", options=key_value_options),
                        ),
                    ),
                ),
            ),
            tags=dict(type="dict", aliases=["resource_tags"]),
            purge_tags=dict(type="bool", default=True),
            wait=dict(type="bool", default=True),
            wait_timeout=dict(type="int", default=600),
        ),
        # The API documentation does not say whether both can be combined, so reject it as the safe choice.
        mutually_exclusive=[("service_catalog_provisioning_details", "template_providers")],
        supports_check_mode=True,
    )
    template_providers = module.params["template_providers"]
    if template_providers is not None and len(template_providers) != 1:
        module.fail_json(msg="template_providers must contain exactly one entry.")

    try:
        try:
            client = module.client("sagemaker", retry_decorator=AWSRetry.jittered_backoff())
        except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
            module.fail_json_aws(e, msg="Failed to connect to AWS.")

        existing = describe_project(client, module.params["project_name"])
        existing = _project_status_check(client, module, existing)
        if module.params["state"] == "absent":
            changed, result = _absent(client, module, existing)
        else:
            changed, result = _present(client, module, existing)
        module.exit_json(changed=changed, **result)
    except AnsibleAWSError as e:
        module.fail_json_aws_error(e)


if __name__ == "__main__":
    main()
