# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Helpers for the Amazon S3 Vectors vector bucket modules."""

from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from ansible.module_utils.common.dict_transformations import snake_dict_to_camel_dict

from ansible_collections.amazon.aws.plugins.module_utils.botocore import is_boto3_error_code
from ansible_collections.amazon.aws.plugins.module_utils.errors import AWSErrorHandler
from ansible_collections.amazon.aws.plugins.module_utils.exceptions import AnsibleAWSError
from ansible_collections.amazon.aws.plugins.module_utils.retries import AWSRetry
from ansible_collections.amazon.aws.plugins.module_utils.tagging import compare_aws_tags
from ansible_collections.amazon.aws.plugins.module_utils.transformation import scrub_none_parameters

MINIMUM_BOTOCORE_VERSION = "1.42.1"


class AnsibleS3VectorsError(AnsibleAWSError):
    pass


class S3VectorsErrorHandler(AWSErrorHandler):
    _CUSTOM_EXCEPTION = AnsibleS3VectorsError

    @classmethod
    def _is_missing(cls) -> Callable:
        return is_boto3_error_code("NotFoundException")


@S3VectorsErrorHandler.list_error_handler("get vector bucket {name}")
@AWSRetry.jittered_backoff()
def get_vector_bucket(client, name: str) -> Optional[Dict[str, Any]]:
    return client.get_vector_bucket(vectorBucketName=name)["vectorBucket"]


@S3VectorsErrorHandler.list_error_handler("list tags for {arn}", {})
@AWSRetry.jittered_backoff()
def get_vector_bucket_tags(client, arn: str) -> Dict[str, str]:
    return client.list_tags_for_resource(resourceArn=arn).get("tags", {})


@S3VectorsErrorHandler.common_error_handler("list vector buckets")
def list_vector_buckets(client, prefix: Optional[str] = None) -> List[Dict[str, Any]]:
    params = scrub_none_parameters({"prefix": prefix})
    paginator = client.get_paginator("list_vector_buckets")
    return paginator.paginate(**params).build_full_result()["vectorBuckets"]


def _encryption_params(module) -> Optional[Dict[str, Any]]:
    encryption = module.params.get("encryption_configuration")
    if not encryption:
        return None
    if encryption.get("kms_key_arn") and encryption["sse_type"] != "aws:kms":
        module.fail_json(msg="encryption_configuration.kms_key_arn can only be used with sse_type=aws:kms.")
    return scrub_none_parameters(encryption)


def get_encryption_change_error(module, existing: Dict[str, Any]) -> Optional[str]:
    """Return an error message when the requested encryption differs from the bucket's, as it is immutable."""
    desired = _encryption_params(module)
    if not desired:
        return None
    current = existing.get("encryptionConfiguration", {})
    current_sse_type = current.get("sseType", "AES256")
    if desired["sse_type"] != current_sse_type or (
        desired.get("kms_key_arn") and desired["kms_key_arn"] != current.get("kmsKeyArn")
    ):
        return (
            f"The encryption configuration of vector bucket {existing['vectorBucketName']} cannot be changed "
            "after creation. Delete and recreate the bucket to change it."
        )
    return None


@S3VectorsErrorHandler.common_error_handler("create vector bucket {name}")
def create_vector_bucket(client, module, name: str) -> Tuple[bool, str]:
    encryption = _encryption_params(module)
    if module.check_mode:
        return True, f"Check mode: would have created S3 vector bucket {name}."

    params = snake_dict_to_camel_dict(
        scrub_none_parameters({"vector_bucket_name": name, "encryption_configuration": encryption}),
        capitalize_first=False,
    )
    if module.params.get("tags"):
        params["tags"] = module.params["tags"]
    client.create_vector_bucket(**params)
    return True, f"S3 vector bucket {name} created."


@S3VectorsErrorHandler.common_error_handler("update tags of vector bucket {arn}")
def update_vector_bucket_tags(client, module, arn: str, name: str) -> Tuple[bool, str]:
    """Reconcile tags honouring purge_tags and check mode; the message is empty when nothing differs."""
    tags = module.params.get("tags")
    if tags is None:
        return False, ""
    tags_to_add, tags_to_remove = compare_aws_tags(
        get_vector_bucket_tags(client, arn), tags, module.params["purge_tags"]
    )
    if not tags_to_add and not tags_to_remove:
        return False, ""
    if module.check_mode:
        return True, f"Check mode: would have updated tags of S3 vector bucket {name}."
    if tags_to_remove:
        client.untag_resource(resourceArn=arn, tagKeys=tags_to_remove)
    if tags_to_add:
        client.tag_resource(resourceArn=arn, tags=tags_to_add)
    return True, f"S3 vector bucket {name} tags updated."


@S3VectorsErrorHandler.common_error_handler("delete vector bucket {name}")
def delete_vector_bucket(client, module, name: str) -> Tuple[bool, str]:
    if module.check_mode:
        return True, f"Check mode: would have deleted S3 vector bucket {name}."
    try:
        client.delete_vector_bucket(vectorBucketName=name)
    except is_boto3_error_code("NotFoundException"):
        return False, f"S3 vector bucket {name} does not exist."
    except is_boto3_error_code("ConflictException") as e:
        raise AnsibleS3VectorsError(
            message=f"Failed to delete vector bucket {name}; delete all its indexes first.", exception=e
        ) from e
    return True, f"S3 vector bucket {name} deleted."
