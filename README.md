# Ansible Collection for Amazon AI and ML Resources

The ``amazon.ai`` Ansible Collection provides automation modules for AWS AI and ML services. Currently, the collection includes modules for:
- **Amazon DevOps Guru**: configure monitoring, manage insights, and integrate notification channels.
- **Amazon Bedrock**: interact with foundation models for AI/ML applications.
- **Amazon SageMaker**: manage SageMaker Code Repositories, endpoints, model package groups, and training jobs.

The collection is designed to be extensible and will grow to support additional services such as Rekognition, Comprehend, Translate, and Textract.

As a Red Hat Ansible [Certified Content](https://catalog.redhat.com/software/search?target_platforms=Red%20Hat%20Ansible%20Automation%20Platform), this collection is entitled to [support](https://access.redhat.com/support/) through [Ansible Automation Platform](https://www.redhat.com/en/technologies/management/ansible) (AAP) through the Red Hat Ansible team.


## Our mission

At the `amazon.ai` collection, our mission is to empower users to deploy and manage AWS AI/ML services using simple, declarative automation workflows with Ansible.

We aim to lower the barrier to entry for machine learning operations (MLOps) on AWS, enabling developers, data scientists, and DevOps engineers to build intelligent applications faster and more reliably.


## Code of Conduct

We follow the [Ansible Code of Conduct](https://docs.ansible.com/ansible/devel/community/code_of_conduct.html) in all our interactions within this project.

If you encounter abusive behavior, please refer to the [policy violations](https://docs.ansible.com/ansible/devel/community/code_of_conduct.html#policy-violations) section of the Code for information on how to raise a complaint.

## Communication

* Join the Ansible forum:
  * [Get Help](https://forum.ansible.com/c/help/6): get help or help others. Please add appropriate tags if you start new discussions.
  * [Social Spaces](https://forum.ansible.com/c/chat/4): gather and interact with fellow enthusiasts.
  * [News & Announcements](https://forum.ansible.com/c/news/5): track project-wide announcements including social events. The [Bullhorn newsletter](https://docs.ansible.com/ansible/devel/community/communication.html#the-bullhorn), which is used to announce releases and important changes, can also be found here.

For more information about communication, see the [Ansible communication guide](https://docs.ansible.com/ansible/devel/community/communication.html).

<!--start requires_ansible-->
## Ansible version compatibility

This collection has been tested against the following Ansible versions: **>=2.18.0**.

Plugins and modules within a collection may be tested with only specific Ansible versions.
A collection may contain metadata that identifies these versions.
PEP440 is the schema used to describe the versions of Ansible.
<!--end requires_ansible-->

## Python version compatibility

This collection depends on the AWS SDK for Python (Boto3 and Botocore). Due to the
[AWS SDK Python Support Policy](https://aws.amazon.com/blogs/developer/python-support-policy-updates-for-aws-sdks-and-tools/)
this collection requires Python 3.9 or greater.

Amazon has also announced the planned end of support for [Python versions below 3.10](https://aws.amazon.com/blogs/developer/python-support-policy-updates-for-aws-sdks-and-tools/).
As such, support for Python versions below 3.10 will be removed in a release after 2027-04-01.

## AWS SDK version compatibility

Version 2.0.0 of this collection supports ``boto3 >= 1.38.0`` and ``botocore >= 1.38.0``.

## Included content
<!--start collection content-->
### Filter plugins
Name | Description
--- | ---
[amazon.ai.sagemaker_instance_recommendation](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_instance_recommendation_filter.rst)|Recommend a SageMaker instance type for a model of a given size

### Lookup plugins
Name | Description
--- | ---
[amazon.ai.sagemaker_endpoint_url](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_endpoint_url_lookup.rst)|Look up the invocation URL of a SageMaker endpoint
[amazon.ai.sagemaker_prebuilt_ecr_image](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_prebuilt_ecr_image_lookup.rst)|Look up the ECR image URIs of prebuilt Amazon SageMaker AI containers

### Modules
Name | Description
--- | ---
[amazon.ai.bedrock_agentcore_memory](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.bedrock_agentcore_memory_module.rst)|Manage Amazon Bedrock AgentCore memories
[amazon.ai.bedrock_agentcore_memory_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.bedrock_agentcore_memory_info_module.rst)|Gather information about Amazon Bedrock AgentCore memories
[amazon.ai.bedrock_agentcore_runtime](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.bedrock_agentcore_runtime_module.rst)|Manage Amazon Bedrock AgentCore runtimes
[amazon.ai.bedrock_agentcore_runtime_endpoint](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.bedrock_agentcore_runtime_endpoint_module.rst)|Manage Amazon Bedrock AgentCore runtime endpoints
[amazon.ai.bedrock_agentcore_runtime_endpoint_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.bedrock_agentcore_runtime_endpoint_info_module.rst)|Gather information about Bedrock AgentCore runtime endpoints
[amazon.ai.bedrock_agentcore_runtime_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.bedrock_agentcore_runtime_info_module.rst)|Gather information about Bedrock AgentCore runtimes
[amazon.ai.bedrock_foundation_models_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.bedrock_foundation_models_info_module.rst)|List or get details for Amazon Bedrock foundation models
[amazon.ai.bedrock_invoke_model](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.bedrock_invoke_model_module.rst)|Run inference using Amazon Bedrock models
[amazon.ai.devopsguru_insight_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.devopsguru_insight_info_module.rst)|Fetch information about Amazon DevOps Guru insights
[amazon.ai.devopsguru_resource_collection](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.devopsguru_resource_collection_module.rst)|Manage DevOps Guru resource collections
[amazon.ai.devopsguru_resource_collection_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.devopsguru_resource_collection_info_module.rst)|Fetch information about Amazon DevOps Guru resource collection
[amazon.ai.nova_act_model_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.nova_act_model_info_module.rst)|Gather information about Amazon Nova Act models
[amazon.ai.nova_act_workflow_definition](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.nova_act_workflow_definition_module.rst)|Manage Amazon Nova Act workflow definitions
[amazon.ai.nova_act_workflow_definition_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.nova_act_workflow_definition_info_module.rst)|Gather information about Amazon Nova Act workflow definitions
[amazon.ai.nova_act_workflow_run](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.nova_act_workflow_run_module.rst)|Manage Amazon Nova Act workflow runs
[amazon.ai.nova_act_workflow_run_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.nova_act_workflow_run_info_module.rst)|Gather information about Amazon Nova Act workflow runs
[amazon.ai.sagemaker_app_image_config](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_app_image_config_module.rst)|Manage Amazon SageMaker AppImageConfigs
[amazon.ai.sagemaker_app_image_config_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_app_image_config_info_module.rst)|Gather information about Amazon SageMaker AppImageConfigs
[amazon.ai.sagemaker_code_repository](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_code_repository_module.rst)|Manage Amazon SageMaker Code Repositories
[amazon.ai.sagemaker_code_repository_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_code_repository_info_module.rst)|Gather information about SageMaker Code Repositories
[amazon.ai.sagemaker_domain](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_domain_module.rst)|Manage Amazon SageMaker AI Domains
[amazon.ai.sagemaker_domain_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_domain_info_module.rst)|Gather information about SageMaker AI Domains
[amazon.ai.sagemaker_endpoint](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_endpoint_module.rst)|Manage Amazon SageMaker endpoints
[amazon.ai.sagemaker_endpoint_config](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_endpoint_config_module.rst)|Manage Amazon SageMaker endpoint configurations
[amazon.ai.sagemaker_endpoint_config_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_endpoint_config_info_module.rst)|Gather information about SageMaker endpoint configurations
[amazon.ai.sagemaker_endpoint_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_endpoint_info_module.rst)|Gather information about SageMaker endpoints
[amazon.ai.sagemaker_feature_group](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_feature_group_module.rst)|Manage Amazon SageMaker Feature Store feature groups
[amazon.ai.sagemaker_feature_group_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_feature_group_info_module.rst)|Gather information about Amazon SageMaker Feature Store feature groups
[amazon.ai.sagemaker_image](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_image_module.rst)|Manage Amazon SageMaker Images
[amazon.ai.sagemaker_image_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_image_info_module.rst)|Gather information about SageMaker Images
[amazon.ai.sagemaker_image_version](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_image_version_module.rst)|Manage Amazon SageMaker Image Versions
[amazon.ai.sagemaker_image_version_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_image_version_info_module.rst)|Gather information about SageMaker Image Versions
[amazon.ai.sagemaker_inference_component](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_inference_component_module.rst)|Manage Amazon SageMaker inference components
[amazon.ai.sagemaker_model](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_model_module.rst)|Manage Amazon SageMaker Models
[amazon.ai.sagemaker_model_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_model_info_module.rst)|Gather information about Amazon SageMaker Models
[amazon.ai.sagemaker_model_package](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_model_package_module.rst)|Manage Amazon SageMaker model packages
[amazon.ai.sagemaker_model_package_group](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_model_package_group_module.rst)|Manage Amazon SageMaker Model Package Groups
[amazon.ai.sagemaker_model_package_group_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_model_package_group_info_module.rst)|Gather information about Amazon SageMaker Model Package Groups
[amazon.ai.sagemaker_model_package_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_model_package_info_module.rst)|Gather information about Amazon SageMaker Model Packages
[amazon.ai.sagemaker_notebook_instance](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_notebook_instance_module.rst)|Manage Amazon SageMaker notebook instances
[amazon.ai.sagemaker_notebook_instance_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_notebook_instance_info_module.rst)|Gather information about SageMaker notebook instances
[amazon.ai.sagemaker_notebook_instance_lifecycle_config](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_notebook_instance_lifecycle_config_module.rst)|Manage Amazon SageMaker notebook instance lifecycle configurations
[amazon.ai.sagemaker_notebook_instance_lifecycle_config_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_notebook_instance_lifecycle_config_info_module.rst)|Gather information about Amazon SageMaker notebook instance lifecycle configurations
[amazon.ai.sagemaker_pipeline](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_pipeline_module.rst)|Manage Amazon SageMaker Pipelines
[amazon.ai.sagemaker_pipeline_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_pipeline_info_module.rst)|Gather information about Amazon SageMaker Pipelines
[amazon.ai.sagemaker_space](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_space_module.rst)|Manage Amazon SageMaker AI Spaces
[amazon.ai.sagemaker_space_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_space_info_module.rst)|Gather information about SageMaker AI Spaces
[amazon.ai.sagemaker_training_job](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_training_job_module.rst)|Manage Amazon SageMaker training jobs
[amazon.ai.sagemaker_training_job_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_training_job_info_module.rst)|Gather information about SageMaker training jobs
[amazon.ai.sagemaker_user_profile](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_user_profile_module.rst)|Manage Amazon SageMaker AI user profiles
[amazon.ai.sagemaker_user_profile_info](https://github.com/ansible-collections/amazon.ai/blob/main/docs/amazon.ai.sagemaker_user_profile_info_module.rst)|Gather information about Amazon SageMaker AI user profiles

<!--end collection content-->

## Using this collection

### Installing the Collection from Ansible Galaxy

To consume this Collection from Automation Hub, please ensure that you add the following lines to your ``ansible.cfg`` file.

```
[galaxy]
server_list = automation_hub

[galaxy_server.automation_hub]
url=https://cloud.redhat.com/api/automation-hub/
auth_url=https://sso.redhat.com/auth/realms/redhat-external/protocol/openid-connect/token
token=<SecretToken>
```
The token can be obtained from the [Automation Hub Web UI](https://console.redhat.com/ansible/automation-hub/token).

Once the above steps are done, you can run the following command to install the collection.

```bash
ansible-galaxy collection install amazon.ai
```

You can also include it in a `requirements.yml` file and install it with `ansible-galaxy collection install -r requirements.yml`, using the format:

```yaml
---
collections:
  - name: amazon.ai
```

You can also install a specific version of the collection, for example, if you need to downgrade when something is broken in the latest version (please report an issue in this repository). Use the following syntax to install version `1.0.0`:

```bash
ansible-galaxy collection install amazon.ai:==1.0.0
```

See [using Ansible collections](https://docs.ansible.com/ansible/devel/user_guide/collections_using.html) for more details.

The Python module dependencies are not installed by `ansible-galaxy`.  They can
be manually installed using pip:

```shell
pip install -r requirements.txt
```

or:

```shell
pip install boto3 botocore
```

### Optional dependencies

Some plugins need an extra Python package that is **not** part of `requirements.txt`. Install it only when you use the plugin:

| Plugin | Package | Notes |
| --- | --- | --- |
| `amazon.ai.sagemaker_prebuilt_ecr_image` (lookup) | `sagemaker-core >= 2.24.0`, `six` | Requires Python 3.10 or greater. Lookup plugins run on the Ansible controller, so install it into the controller's Python: `pip install 'sagemaker-core>=2.24.0' six`. `sagemaker-core` imports `six` without declaring it as a dependency, so it has to be installed explicitly. |

Refer to the following resources for more details:

* [Amazon Web Services Guide](https://docs.ansible.com/ansible/latest/collections/amazon/aws/docsite/guide_aws.html)
* [using Ansible collections](https://docs.ansible.com/ansible/latest/user_guide/collections_using.html) for more details.

## Using this collection

You can either call modules, rulebooks and playbooks by their Fully Qualified Collection Name (FQCN), such as ``amazon.ai.sagemaker_code_repository``, or you can call modules by their short name if you list the ``amazon.ai`` collection in the playbook's ``collections`` keyword:

```yaml
---
- name: Create a SageMaker Code Repository
  amazon.ai.sagemaker_code_repository:
    state: present
    name: "{{ code_repository_name }}"
    git_config:
      repository_url: "{{ code_repository_url }}"
      branch: main

- name: Add a CloudFormation stack to a DevOps Guru resource collection
  amazon.ai.devopsguru_resource_collection:
    state: present
    cloudformation_stack_names:
      - my-stack
```

## Testing

The project uses ``ansible-lint`` and ``black``. Assuming this repository is checked out in the proper structure, e.g. ``collections_root/ansible_collections/amazon/ai/``, run:

```shell
tox -e ansible-lint
```

or

```shell
tox -e black
```

Sanity and unit tests are run as normal:

```shell
ansible-test sanity
```

If you want to run cloud integration tests, ensure you log in to the cloud:

```shell
# using the "default" profile on AWS
aws configure set aws_access_key_id     my-access-key
aws configure set aws_secret_access_key my-secret-key
aws configure set region                eu-north-1

ansible-test integration [target]
```

This collection is tested using GitHub Actions.

## Contributing to this collection

The content of this collection is made by people like you, a community of individuals collaborating on making the world better through developing automation software.

We are actively accepting new contributors and all types of contributions are very welcome.

Don't know how to start? Refer to the [Ansible community guide](https://docs.ansible.com/ansible/devel/community/index.html)!

## More information

- [Ansible user guide](https://docs.ansible.com/ansible/devel/user_guide/index.html)
- [Ansible developer guide](https://docs.ansible.com/ansible/devel/dev_guide/index.html)
- [Ansible collections requirements](https://docs.ansible.com/ansible/devel/community/collection_contributors/collection_requirements.html)
- [Ansible community Code of Conduct](https://docs.ansible.com/ansible/devel/community/code_of_conduct.html)
- [The Bullhorn (the Ansible contributor newsletter)](https://docs.ansible.com/ansible/devel/community/communication.html#the-bullhorn)
- [Important announcements for maintainers](https://github.com/ansible-collections/news-for-maintainers)

## Support

As Red Hat Ansible Certified Content, this collection is entitled to support through the Ansible Automation Platform (AAP) using the **Create issue** button on the top right corner. If a support case cannot be opened with Red Hat and the collection has been obtained either from Galaxy or GitHub, there may community help available on the [Ansible Forum](https://forum.ansible.com/).

You can also join us on:

- Libera.Chat IRC - the ``#ansible-aws`` [irc.libera.chat](https://libera.chat/) channel

## Release notes

See the [changelog](https://github.com/ansible-collections/amazon.ai/tree/main/CHANGELOG.rst).

## Licensing

GNU General Public License v3.0 or later.

See [LICENSE](https://www.gnu.org/licenses/gpl-3.0.txt) to see the full text.
