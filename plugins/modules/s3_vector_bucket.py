#!/usr/bin/python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
---
module: s3_vector_bucket
short_description: Manage Amazon S3 Vectors vector buckets
version_added: "2.1.0"
author:
    - Peter Grlica (@petergrlica)
description:
    - Creates, tags, and deletes Amazon S3 Vectors vector buckets.
    - A vector bucket is the top-level container for vector indexes.
    - The name and the encryption configuration of a vector bucket cannot be changed after it is created.
requirements:
    - python >= 3.9
    - boto3 >= 1.42.1
    - botocore >= 1.42.1
options:
    state:
        description:
            - The desired state of the vector bucket.
        type: str
        choices: ['present', 'absent']
        default: 'present'
    vector_bucket_name:
        description:
            - The name of the vector bucket.
            - Must be 3 to 63 characters of lowercase letters, numbers, and hyphens, and must begin and end with a
              letter or number.
            - Must be unique within the AWS account and Region.
            - Cannot be changed after the bucket is created.
        type: str
        required: true
        aliases: ["name"]
    encryption_configuration:
        description:
            - The server-side encryption configuration of the vector bucket.
            - Only applied when the bucket is created. If the bucket already exists with a different configuration the
              module fails, because encryption cannot be changed after creation.
            - When omitted, AWS encrypts the bucket with SSE-S3 (V(AES256)) and the configuration is never compared.
        type: dict
        suboptions:
            sse_type:
                description:
                    - The server-side encryption type.
                type: str
                required: true
                choices: ['AES256', 'aws:kms']
            kms_key_arn:
                description:
                    - The full ARN of the AWS KMS key to encrypt the bucket with.
                    - Key IDs and aliases are not supported.
                    - Required when O(encryption_configuration.sse_type=aws:kms), and not allowed otherwise.
                    - The key policy must allow the S3 Vectors service principal C(indexing.s3vectors.amazonaws.com)
                      to call C(kms:Decrypt), and the caller needs C(kms:GenerateDataKey).
                type: str
    tags:
        description:
            - Tags to associate with the vector bucket.
            - A bucket can have at most 50 tags. Tag keys are 1 to 128 characters and values 0 to 256 characters.
            - When omitted, tags are neither read nor changed.
        type: dict
        aliases: ["resource_tags"]
    purge_tags:
        description:
            - Whether to remove tags that are present on the vector bucket but not specified in O(tags).
        type: bool
        default: true
notes:
    - Requires boto3 and botocore >= 1.42.1, the first release with tagging support for the C(s3vectors) client.
    - Amazon S3 Vectors is only available in some AWS Regions. See
      U(https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-regions-quotas.html) for the current list.
    - An account can have at most 10,000 vector buckets per Region. Creating more fails with
      C(ServiceQuotaExceededException). See U(https://docs.aws.amazon.com/AmazonS3/latest/userguide/s3-vectors-limitations.html).
    - A vector bucket must not contain any indexes when it is deleted. This module does not delete indexes.
    - Required IAM actions include C(s3vectors:CreateVectorBucket), C(s3vectors:GetVectorBucket),
      C(s3vectors:DeleteVectorBucket), C(s3vectors:TagResource), C(s3vectors:UntagResource),
      C(s3vectors:ListTagsForResource), and C(kms:GenerateDataKey) when using SSE-KMS.
attributes:
    check_mode:
        description: Can run in check mode and report what would change without changing the target.
        support: full
    diff_mode:
        description: Will not show differences when run in diff mode.
        support: none
seealso:
    - module: amazon.ai.s3_vector_bucket_info
      description: Gather information about S3 vector buckets.
extends_documentation_fragment:
    - amazon.ai.common.modules
    - amazon.ai.region.modules
"""


EXAMPLES = r"""
- name: Create a vector bucket with default encryption
  amazon.ai.s3_vector_bucket:
    vector_bucket_name: "my-vector-bucket"

- name: Create a vector bucket encrypted with a KMS key and tagged
  amazon.ai.s3_vector_bucket:
    vector_bucket_name: "my-vector-bucket"
    encryption_configuration:
      sse_type: "aws:kms"
      kms_key_arn: "arn:aws:kms:us-east-1:123456789012:key/1234abcd-12ab-34cd-56ef-1234567890ab"
    tags:
      Environment: "dev"

- name: Add a tag without removing the existing ones
  amazon.ai.s3_vector_bucket:
    vector_bucket_name: "my-vector-bucket"
    tags:
      Team: "ml"
    purge_tags: false

- name: Delete a vector bucket
  amazon.ai.s3_vector_bucket:
    vector_bucket_name: "my-vector-bucket"
    state: "absent"
"""


RETURN = r"""
vector_bucket:
    description:
        - A dictionary describing the vector bucket.
        - Empty when the bucket does not exist, when O(state=absent), or, in check mode, when the bucket would be created.
        - With O(state=absent) it is always empty, also in check mode while the bucket still exists.
    type: dict
    returned: always
    sample: {"vector_bucket_name": "my-vector-bucket", "vector_bucket_arn": "arn:aws:s3vectors:us-east-1:123456789012:bucket/my-vector-bucket", "creation_time": "2025-10-01T15:36:41.199376+00:00", "encryption_configuration": {"sse_type": "AES256"}}
    contains:
        vector_bucket_name:
            description: The name of the vector bucket.
            type: str
            returned: always
            sample: "my-vector-bucket"
        vector_bucket_arn:
            description: The Amazon Resource Name (ARN) of the vector bucket.
            type: str
            returned: always
            sample: "arn:aws:s3vectors:us-east-1:123456789012:bucket/my-vector-bucket"
        creation_time:
            description: The date and time the vector bucket was created.
            type: str
            returned: always
            sample: "2025-10-01T15:36:41.199376+00:00"
        encryption_configuration:
            description: The server-side encryption configuration of the vector bucket.
            type: dict
            returned: always
            sample: {"sse_type": "aws:kms", "kms_key_arn": "arn:aws:kms:us-east-1:123456789012:key/1234abcd-12ab-34cd-56ef-1234567890ab"}
            contains:
                sse_type:
                    description: The server-side encryption type.
                    type: str
                    returned: always
                    sample: "aws:kms"
                kms_key_arn:
                    description: The ARN of the KMS key, when O(encryption_configuration.sse_type=aws:kms).
                    type: str
                    returned: when O(encryption_configuration.sse_type=aws:kms)
                    sample: "arn:aws:kms:us-east-1:123456789012:key/1234abcd-12ab-34cd-56ef-1234567890ab"
        default_index_mode:
            description:
                - The default index mode for new indexes, when returned by the API.
            type: str
            returned: when the API returns it
            sample: "CLASSIC"
        tags:
            description: The tags of the vector bucket. Only returned when O(tags) is specified.
            type: dict
            returned: when O(tags) is specified
            sample: {"Environment": "dev"}
msg:
    description: Informative message about the action.
    type: str
    returned: always
    sample: "S3 vector bucket my-vector-bucket created."
"""

from typing import Any
from typing import Dict

try:
    import botocore
except ImportError:
    pass  # Handled by AnsibleAWSModule

from ansible_collections.amazon.ai.plugins.module_utils.modules import AnsibleAWSAIModule as AnsibleAWSModule
from ansible_collections.amazon.ai.plugins.module_utils.s3vectors import MINIMUM_BOTOCORE_VERSION
from ansible_collections.amazon.ai.plugins.module_utils.s3vectors import create_vector_bucket
from ansible_collections.amazon.ai.plugins.module_utils.s3vectors import delete_vector_bucket
from ansible_collections.amazon.ai.plugins.module_utils.s3vectors import get_encryption_change_error
from ansible_collections.amazon.ai.plugins.module_utils.s3vectors import get_vector_bucket
from ansible_collections.amazon.ai.plugins.module_utils.s3vectors import get_vector_bucket_tags
from ansible_collections.amazon.ai.plugins.module_utils.s3vectors import update_vector_bucket_tags
from ansible_collections.amazon.ai.plugins.module_utils.utils import get_vector_bucket_snake_dict

from ansible_collections.amazon.aws.plugins.module_utils.exceptions import AnsibleAWSError


def main() -> None:
    argument_spec = dict(
        state=dict(type="str", default="present", choices=["present", "absent"]),
        vector_bucket_name=dict(type="str", required=True, aliases=["name"]),
        encryption_configuration=dict(
            type="dict",
            options=dict(
                sse_type=dict(type="str", required=True, choices=["AES256", "aws:kms"]),
                kms_key_arn=dict(type="str", no_log=False),
            ),
            required_if=[("sse_type", "aws:kms", ["kms_key_arn"])],
        ),
        tags=dict(type="dict", aliases=["resource_tags"]),
        purge_tags=dict(type="bool", default=True),
    )

    module = AnsibleAWSModule(argument_spec=argument_spec, supports_check_mode=True)
    module.require_botocore_at_least(MINIMUM_BOTOCORE_VERSION, reason="to use the s3vectors client")

    state = module.params["state"]
    name = module.params["vector_bucket_name"]
    result: Dict[str, Any] = {"changed": False, "msg": "", "vector_bucket": {}}

    try:
        try:
            client = module.client("s3vectors")
        except (botocore.exceptions.ClientError, botocore.exceptions.BotoCoreError) as e:
            module.fail_json_aws(e, msg="Failed to connect to AWS.")

        existing = get_vector_bucket(client, name)

        if state == "present":
            if existing:
                if encryption_error := get_encryption_change_error(module, existing):
                    module.fail_json(msg=encryption_error)
                result["changed"], msg = update_vector_bucket_tags(client, module, existing["vectorBucketArn"], name)
                result["msg"] = msg or f"S3 vector bucket {name} already up to date."
            else:
                result["changed"], result["msg"] = create_vector_bucket(client, module, name)

            if not module.check_mode or existing:
                bucket = existing if module.check_mode else get_vector_bucket(client, name)
                if bucket:
                    tags = None
                    if module.params.get("tags") is not None:
                        tags = get_vector_bucket_tags(client, bucket["vectorBucketArn"])
                    result["vector_bucket"] = get_vector_bucket_snake_dict(bucket, tags)
        elif existing:
            result["changed"], result["msg"] = delete_vector_bucket(client, module, name)
        else:
            result["msg"] = f"S3 vector bucket {name} does not exist."
    except AnsibleAWSError as e:
        module.fail_json_aws_error(e)

    module.exit_json(**result)


if __name__ == "__main__":
    main()
