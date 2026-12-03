#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
module: ecr_image_exists
short_description: Check whether an Amazon ECR image exists
description:
  - Checks whether the image an ECR image URI points to exists, using C(ecr:DescribeImages).
  - The registry ID, region, repository and tag are parsed from the URI; the region in the URI overrides O(region).
  - This module is exclusively used to test the collection C(amazon.ai).
options:
  image_uri:
    description:
      - The ECR image URI, for example V(763104351884.dkr.ecr.us-east-1.amazonaws.com/pytorch-training:2.5.1-gpu-py311).
    required: true
    type: str
author:
  - Domen Dobnikar (@domendobnikar)
extends_documentation_fragment:
  - amazon.aws.common.modules
  - amazon.aws.region.modules
  - amazon.aws.boto3
"""

RETURN = r"""
exists:
  description: Whether the image exists in the repository.
  returned: success
  type: bool
"""

import re

try:
    from botocore.exceptions import BotoCoreError
    from botocore.exceptions import ClientError
except ImportError:
    pass  # Handled by AnsibleAWSModule

from ansible_collections.amazon.aws.plugins.module_utils.botocore import is_boto3_error_code
from ansible_collections.amazon.aws.plugins.module_utils.modules import AnsibleAWSModule

_IMAGE_URI = re.compile(
    r"(?P<registry_id>\d{12})\.dkr\.ecr\.(?P<region>[a-z0-9-]+)\.amazonaws\.com(?:\.cn)?"
    r"/(?P<repository>[^:@]+):(?P<tag>[^:@/]+)"
)


def main() -> None:
    module = AnsibleAWSModule(
        argument_spec=dict(image_uri=dict(type="str", required=True)),
        supports_check_mode=True,
    )
    image_uri = module.params["image_uri"]
    match = _IMAGE_URI.fullmatch(image_uri)
    if not match:
        module.fail_json(msg=f"Not an ECR image URI with a tag: {image_uri}", changed=False, exists=False)

    try:
        client = module.client("ecr", region=match.group("region"))
    except (BotoCoreError, ClientError) as e:
        module.fail_json_aws(e, msg="Failed to connect to AWS.")

    try:
        client.describe_images(
            registryId=match.group("registry_id"),
            repositoryName=match.group("repository"),
            imageIds=[{"imageTag": match.group("tag")}],
        )
    except is_boto3_error_code("ImageNotFoundException"):
        module.exit_json(changed=False, msg=f"Image {image_uri} does not exist", exists=False)
    except (BotoCoreError, ClientError) as e:  # pylint: disable=duplicate-except
        module.fail_json_aws(e, msg=f"Failed to describe image {image_uri}")

    module.exit_json(changed=False, msg=f"Image {image_uri} exists", exists=True)


if __name__ == "__main__":
    main()
