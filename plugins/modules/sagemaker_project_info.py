#!/usr/bin/python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
---
module: sagemaker_project_info
short_description: Gather information about SageMaker AI Projects
version_added: "2.1.0"
description:
    - Retrieve a SageMaker Project by exact name.
    - List SageMaker Projects with optional name and creation time filters.
options:
    project_name:
        description:
            - The exact name of the Project to retrieve.
            - Mutually exclusive with O(name_contains).
        type: str
        aliases: [name]
    name_contains:
        description:
            - Return Projects whose names contain this string.
            - Mutually exclusive with O(project_name).
        type: str
    creation_time_after:
        description:
            - Return Projects created after this time, as an ISO 8601 timestamp such as V(2025-01-01T00:00:00Z).
        type: str
    creation_time_before:
        description:
            - Return Projects created before this time, as an ISO 8601 timestamp such as V(2025-01-01T00:00:00Z).
        type: str
    sort_by:
        description:
            - The field to sort Projects by.
        type: str
        choices: [Name, CreationTime]
    sort_order:
        description:
            - The order in which to sort Projects.
        type: str
        choices: [Ascending, Descending]
notes:
    - Required IAM actions include sagemaker:DescribeProject, sagemaker:ListProjects and sagemaker:ListTags.
extends_documentation_fragment:
    - amazon.ai.common.modules
    - amazon.ai.region.modules
    - amazon.ai.boto3
attributes:
    check_mode:
        description: Can run in check mode without changing the target.
        support: full
seealso:
    - module: amazon.ai.sagemaker_project
      description: Manage SageMaker Projects.
author:
    - Peter Grlica (@petergrlica)
"""

EXAMPLES = r"""
- name: Get a Project by exact name
  amazon.ai.sagemaker_project_info:
    project_name: "ml-project"

- name: List Projects whose name contains a string
  amazon.ai.sagemaker_project_info:
    name_contains: "ml"
    sort_by: "CreationTime"
    sort_order: "Descending"

- name: List Projects created after a date
  amazon.ai.sagemaker_project_info:
    creation_time_after: "2025-01-01T00:00:00Z"
"""

RETURN = r"""
projects:
    description: Matching SageMaker Projects, each containing the complete DescribeProject response and the tags.
    returned: always
    type: list
    elements: dict
    sample:
        - project_arn: "arn:aws:sagemaker:us-east-1:123456789012:project/ml-project"
          project_name: "ml-project"
          project_id: "p-0123456789ab"
          project_status: "CreateCompleted"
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
            description: The tags of the Project.
            type: dict
            sample:
                environment: "production"
msg:
    description: Informative message about the query.
    returned: always
    type: str
    sample: "Retrieved 1 SageMaker Project(s)."
"""

try:
    import botocore
except ImportError:
    pass  # Handled by AnsibleAWSModule

from datetime import datetime
from typing import Any
from typing import Dict
from typing import List

from ansible_collections.amazon.ai.plugins.module_utils.modules import AnsibleAWSAIModule as AnsibleAWSModule
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import ProjectStatus
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import describe_project
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import list_projects
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import list_tags
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import project_to_snake_dict

from ansible_collections.amazon.aws.plugins.module_utils.exceptions import AnsibleAWSError
from ansible_collections.amazon.aws.plugins.module_utils.retries import AWSRetry
from ansible_collections.amazon.aws.plugins.module_utils.transformation import scrub_none_parameters


def _parse_timestamp(module: AnsibleAWSModule, option: str) -> Any:
    value = module.params.get(option)
    if value is None:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        module.fail_json(msg=f"{option} must be an ISO 8601 timestamp, got '{value}'.")


def _project_info_params(module: AnsibleAWSModule) -> Dict[str, Any]:
    params = {
        "NameContains": module.params.get("name_contains"),
        "CreationTimeAfter": _parse_timestamp(module, "creation_time_after"),
        "CreationTimeBefore": _parse_timestamp(module, "creation_time_before"),
        "SortBy": module.params.get("sort_by"),
        "SortOrder": module.params.get("sort_order"),
    }
    return scrub_none_parameters(params)


def _projects_for_list(client, module: AnsibleAWSModule) -> List[Dict[str, Any]]:
    projects = []
    for summary in list_projects(client, **_project_info_params(module)):
        project = describe_project(client, summary["ProjectName"])
        if project is not None:
            projects.append(project)
    return projects


def main() -> None:
    module = AnsibleAWSModule(
        argument_spec=dict(
            project_name=dict(type="str", aliases=["name"]),
            name_contains=dict(type="str"),
            creation_time_after=dict(type="str"),
            creation_time_before=dict(type="str"),
            sort_by=dict(type="str", choices=["Name", "CreationTime"]),
            sort_order=dict(type="str", choices=["Ascending", "Descending"]),
        ),
        mutually_exclusive=[("project_name", "name_contains")],
        supports_check_mode=True,
    )

    try:
        try:
            client = module.client("sagemaker", retry_decorator=AWSRetry.jittered_backoff())
        except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
            module.fail_json_aws(e, msg="Failed to connect to AWS.")

        if module.params.get("project_name"):
            found = describe_project(client, module.params["project_name"])
            projects = [found] if found else []
        else:
            projects = _projects_for_list(client, module)

        # AWS keeps DeleteCompleted projects visible in describe and list; they no longer exist for users.
        projects = [project for project in projects if project["ProjectStatus"] != ProjectStatus.DELETE_COMPLETED.value]
        converted_projects = [
            project_to_snake_dict(project, list_tags(client, project["ProjectArn"])) for project in projects
        ]
        module.exit_json(
            changed=False,
            msg=f"Retrieved {len(converted_projects)} SageMaker Project(s).",
            projects=converted_projects,
        )
    except AnsibleAWSError as e:
        module.fail_json_aws_error(e)


if __name__ == "__main__":
    main()
