# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from typing import Any
from typing import Optional

from ansible_collections.amazon.ai.plugins.module_utils.utils import feature_group_wait_timeout

try:
    import botocore.waiter as core_waiter
    from botocore.exceptions import WaiterError
except ImportError:
    pass

try:
    from ansible_collections.amazon.aws.plugins.module_utils.retries import RetryingBotoClientWrapper
except ImportError:
    try:
        from ansible_collections.amazon.aws.plugins.module_utils.modules import (
            _RetryingBotoClientWrapper as RetryingBotoClientWrapper,
        )
    except ImportError:
        RetryingBotoClientWrapper = None
model_package_group_data = {
    "version": 2,
    "waiters": {
        "ModelPackageGroupDeleted": {
            "description": "Wait until a SageMaker model package group is deleted",
            "delay": 15,
            "maxAttempts": 40,
            "operation": "DescribeModelPackageGroup",
            "acceptors": [
                {
                    "matcher": "error",
                    "expected": "ValidationException",
                    "state": "success",
                }
            ],
        }
    },
}

# botocore ships an ImageVersionDeleted waiter, but its success acceptor expects the error code
# ResourceNotFoundException, while DescribeImageVersion raises ResourceNotFound. The native waiter
# therefore reports a completed delete as a WaiterError, so this copy fixes the error code.
image_version_data = {
    "version": 2,
    "waiters": {
        "ImageVersionDeleted": {
            "description": "Wait until a SageMaker image version is deleted",
            "delay": 15,
            "maxAttempts": 40,
            "operation": "DescribeImageVersion",
            "acceptors": [
                {
                    "matcher": "error",
                    "expected": "ResourceNotFound",
                    "state": "success",
                },
                {
                    "matcher": "path",
                    "argument": "ImageVersionStatus",
                    "expected": "DELETE_FAILED",
                    "state": "failure",
                },
            ],
        }
    },
}

space_data = {
    "version": 2,
    "waiters": {
        "SpaceInService": {
            "description": "Wait until a SageMaker Space is in service",
            "delay": 15,
            "maxAttempts": 40,
            "operation": "DescribeSpace",
            "acceptors": [
                {
                    "matcher": "path",
                    "argument": "Status",
                    "expected": "InService",
                    "state": "success",
                },
                {"matcher": "path", "argument": "Status", "expected": "Failed", "state": "failure"},
                {"matcher": "path", "argument": "Status", "expected": "Update_Failed", "state": "failure"},
                {"matcher": "path", "argument": "Status", "expected": "Delete_Failed", "state": "failure"},
                {"matcher": "path", "argument": "Status", "expected": "Deleting", "state": "failure"},
                {"matcher": "path", "argument": "Status", "expected": "Deleted", "state": "failure"},
            ],
        },
        "SpaceDeleted": {
            "description": "Wait until a SageMaker Space is deleted",
            "delay": 15,
            "maxAttempts": 40,
            "operation": "DescribeSpace",
            "acceptors": [
                {"matcher": "error", "expected": "ResourceNotFound", "state": "success"},
                {"matcher": "path", "argument": "Status", "expected": "Deleted", "state": "success"},
                {"matcher": "path", "argument": "Status", "expected": "Delete_Failed", "state": "failure"},
                {"matcher": "path", "argument": "Status", "expected": "Failed", "state": "failure"},
                {"matcher": "path", "argument": "Status", "expected": "Update_Failed", "state": "failure"},
            ],
        },
    },
}


# botocore ships no user-profile waiters. DescribeUserProfile raises ResourceNotFound once the
# profile is gone.
user_profile_data = {
    "version": 2,
    "waiters": {
        "UserProfileInService": {
            "description": "Wait until a SageMaker AI user profile is InService",
            "delay": 15,
            "maxAttempts": 40,
            "operation": "DescribeUserProfile",
            "acceptors": [
                {
                    "matcher": "path",
                    "argument": "Status",
                    "expected": "InService",
                    "state": "success",
                },
                {
                    "matcher": "path",
                    "argument": "Status",
                    "expected": "Failed",
                    "state": "failure",
                },
                {
                    "matcher": "path",
                    "argument": "Status",
                    "expected": "Update_Failed",
                    "state": "failure",
                },
                {
                    "matcher": "error",
                    "expected": "ResourceNotFound",
                    "state": "failure",
                },
            ],
        },
        "UserProfileDeleted": {
            "description": "Wait until a SageMaker AI user profile is deleted",
            "delay": 15,
            "maxAttempts": 40,
            "operation": "DescribeUserProfile",
            "acceptors": [
                {
                    "matcher": "error",
                    "expected": "ResourceNotFound",
                    "state": "success",
                },
                {
                    "matcher": "path",
                    "argument": "Status",
                    "expected": "Delete_Failed",
                    "state": "failure",
                },
            ],
        },
    },
}


# botocore ships no feature group waiters. DescribeFeatureGroup reports a missing group as ResourceNotFound
# (no Exception suffix). Updates are tracked through LastUpdateStatus, which reads InProgress as soon as an
# UpdateFeatureGroup call returns, so a Successful left over from an earlier update cannot satisfy the waiter.
feature_group_data = {
    "version": 2,
    "waiters": {
        "FeatureGroupCreated": {
            "description": "Wait until a SageMaker feature group is created",
            "delay": 5,
            "maxAttempts": 120,
            "operation": "DescribeFeatureGroup",
            "acceptors": [
                {"matcher": "path", "argument": "FeatureGroupStatus", "expected": "Created", "state": "success"},
                {"matcher": "path", "argument": "FeatureGroupStatus", "expected": "CreateFailed", "state": "failure"},
            ],
        },
        "FeatureGroupDeleted": {
            "description": "Wait until a SageMaker feature group is deleted",
            "delay": 5,
            "maxAttempts": 120,
            "operation": "DescribeFeatureGroup",
            "acceptors": [
                {"matcher": "error", "expected": "ResourceNotFound", "state": "success"},
                {"matcher": "path", "argument": "FeatureGroupStatus", "expected": "DeleteFailed", "state": "failure"},
            ],
        },
        "FeatureGroupUpdated": {
            "description": "Wait until a SageMaker feature group update completes",
            "delay": 5,
            "maxAttempts": 120,
            "operation": "DescribeFeatureGroup",
            "acceptors": [
                {
                    "matcher": "path",
                    "argument": "LastUpdateStatus.Status",
                    "expected": "Successful",
                    "state": "success",
                },
                {"matcher": "path", "argument": "LastUpdateStatus.Status", "expected": "Failed", "state": "failure"},
            ],
        },
    },
}

# botocore ships no inference-component waiters. DescribeInferenceComponent reports a missing component as a
# ValidationException ("Could not find ...", confirmed live); an error acceptor matches by code only, so any
# ValidationException is treated as "gone".
inference_component_data = {
    "version": 2,
    "waiters": {
        "InferenceComponentInService": {
            "description": "Wait until a SageMaker inference component is InService",
            "delay": 15,
            "maxAttempts": 40,
            "operation": "DescribeInferenceComponent",
            "acceptors": [
                {
                    "matcher": "path",
                    "argument": "InferenceComponentStatus",
                    "expected": "InService",
                    "state": "success",
                },
                {"matcher": "path", "argument": "InferenceComponentStatus", "expected": "Failed", "state": "failure"},
                {"matcher": "path", "argument": "InferenceComponentStatus", "expected": "Deleting", "state": "failure"},
                {"matcher": "error", "expected": "ValidationException", "state": "failure"},
                {"matcher": "error", "expected": "ThrottlingException", "state": "retry"},
            ],
        },
        "InferenceComponentDeleted": {
            "description": "Wait until a SageMaker inference component is deleted",
            "delay": 15,
            "maxAttempts": 40,
            "operation": "DescribeInferenceComponent",
            "acceptors": [
                {"matcher": "error", "expected": "ValidationException", "state": "success"},
                {"matcher": "path", "argument": "InferenceComponentStatus", "expected": "Failed", "state": "failure"},
                {"matcher": "error", "expected": "ThrottlingException", "state": "retry"},
            ],
        },
        # Used before deleting a component that is still Creating or Updating: InService and Failed are the
        # statuses it can be deleted from.
        "InferenceComponentSettled": {
            "description": "Wait until a SageMaker inference component is InService, Failed or gone",
            "delay": 15,
            "maxAttempts": 40,
            "operation": "DescribeInferenceComponent",
            "acceptors": [
                {
                    "matcher": "path",
                    "argument": "InferenceComponentStatus",
                    "expected": "InService",
                    "state": "success",
                },
                {"matcher": "path", "argument": "InferenceComponentStatus", "expected": "Failed", "state": "success"},
                {"matcher": "error", "expected": "ValidationException", "state": "success"},
                {"matcher": "path", "argument": "InferenceComponentStatus", "expected": "Deleting", "state": "failure"},
                {"matcher": "error", "expected": "ThrottlingException", "state": "retry"},
            ],
        },
    },
}


def model_package_group_model(name: str) -> Any:
    return core_waiter.WaiterModel(waiter_config=model_package_group_data).get_waiter(name)


def image_version_model(name: str) -> Any:
    return core_waiter.WaiterModel(waiter_config=image_version_data).get_waiter(name)


def user_profile_model(name: str) -> Any:
    return core_waiter.WaiterModel(waiter_config=user_profile_data).get_waiter(name)


def space_model(name: str) -> Any:
    return core_waiter.WaiterModel(waiter_config=space_data).get_waiter(name)


def feature_group_model(name: str) -> Any:
    return core_waiter.WaiterModel(waiter_config=feature_group_data).get_waiter(name)


def inference_component_model(name: str) -> Any:
    return core_waiter.WaiterModel(waiter_config=inference_component_data).get_waiter(name)


waiters_by_name = {
    (
        "SageMaker",
        "model_package_group_deleted",
    ): lambda sagemaker: core_waiter.Waiter(
        "model_package_group_deleted",
        model_package_group_model("ModelPackageGroupDeleted"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_model_package_group),
    ),
    (
        "SageMaker",
        "image_version_deleted",
    ): lambda sagemaker: core_waiter.Waiter(
        "image_version_deleted",
        image_version_model("ImageVersionDeleted"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_image_version),
    ),
    (
        "SageMaker",
        "user_profile_in_service",
    ): lambda sagemaker: core_waiter.Waiter(
        "user_profile_in_service",
        user_profile_model("UserProfileInService"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_user_profile),
    ),
    (
        "SageMaker",
        "user_profile_deleted",
    ): lambda sagemaker: core_waiter.Waiter(
        "user_profile_deleted",
        user_profile_model("UserProfileDeleted"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_user_profile),
    ),
    (
        "SageMaker",
        "space_in_service",
    ): lambda sagemaker: core_waiter.Waiter(
        "space_in_service",
        space_model("SpaceInService"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_space),
    ),
    (
        "SageMaker",
        "space_deleted",
    ): lambda sagemaker: core_waiter.Waiter(
        "space_deleted",
        space_model("SpaceDeleted"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_space),
    ),
    (
        "SageMaker",
        "feature_group_created",
    ): lambda sagemaker: core_waiter.Waiter(
        "feature_group_created",
        feature_group_model("FeatureGroupCreated"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_feature_group),
    ),
    (
        "SageMaker",
        "feature_group_deleted",
    ): lambda sagemaker: core_waiter.Waiter(
        "feature_group_deleted",
        feature_group_model("FeatureGroupDeleted"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_feature_group),
    ),
    (
        "SageMaker",
        "feature_group_updated",
    ): lambda sagemaker: core_waiter.Waiter(
        "feature_group_updated",
        feature_group_model("FeatureGroupUpdated"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_feature_group),
    ),
    (
        "SageMaker",
        "inference_component_in_service",
    ): lambda sagemaker: core_waiter.Waiter(
        "inference_component_in_service",
        inference_component_model("InferenceComponentInService"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_inference_component),
    ),
    (
        "SageMaker",
        "inference_component_deleted",
    ): lambda sagemaker: core_waiter.Waiter(
        "inference_component_deleted",
        inference_component_model("InferenceComponentDeleted"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_inference_component),
    ),
    (
        "SageMaker",
        "inference_component_settled",
    ): lambda sagemaker: core_waiter.Waiter(
        "inference_component_settled",
        inference_component_model("InferenceComponentSettled"),
        core_waiter.NormalizedOperationMethod(sagemaker.describe_inference_component),
    ),
}


def get_waiter(client, waiter_name: str) -> Any:
    if RetryingBotoClientWrapper is not None and isinstance(client, RetryingBotoClientWrapper):
        return get_waiter(client.client, waiter_name)
    try:
        return waiters_by_name[(client.__class__.__name__, waiter_name)](client)
    except KeyError:
        raise NotImplementedError(
            "Waiter {0} could not be found for client {1}. Available waiters: {2}".format(
                waiter_name,
                type(client),
                ", ".join(repr(key) for key in waiters_by_name.keys()),
            )
        )


def wait_for_model_package_group_deletion(
    client, module, model_package_group_name: str, wait_timeout: int = 600
) -> None:
    """Wait until a SageMaker model package group is actually gone."""
    if not module.params.get("wait", True):
        return

    delay = 15
    max_attempts = max(1, wait_timeout // delay)
    waiter = get_waiter(client, "model_package_group_deleted")
    try:
        waiter.wait(
            ModelPackageGroupName=model_package_group_name,
            WaiterConfig={"Delay": delay, "MaxAttempts": max_attempts},
        )
    except WaiterError:
        module.fail_json(
            msg=(
                f"Timeout waiting for model package group {model_package_group_name} to be deleted. "
                "The resource still exists after the configured wait timeout."
            )
        )


def wait_for_image_version_deletion(client, module) -> None:
    """Wait until the image version named by module.params (image_name, version) is actually gone."""
    if not module.params.get("wait", True):
        return

    image_name = module.params["image_name"]
    version = module.params["version"]
    wait_timeout = module.params.get("wait_timeout")
    delay = 15
    max_attempts = max(1, wait_timeout // delay)
    waiter = get_waiter(client, "image_version_deleted")
    try:
        waiter.wait(
            ImageName=image_name,
            Version=version,
            WaiterConfig={"Delay": delay, "MaxAttempts": max_attempts},
        )
    except WaiterError as e:
        last_response = e.last_response or {}
        if last_response.get("ImageVersionStatus") == "DELETE_FAILED":
            module.fail_json(
                msg=(
                    f"SageMaker image version {image_name}:{version} entered DELETE_FAILED state: "
                    f"{last_response.get('FailureReason', 'no reason reported')}"
                )
            )
        module.fail_json(msg=f"Error waiting for SageMaker image version {image_name}:{version} to be deleted: {e}")


def wait_for_feature_group_status(
    client,
    module,
    feature_group_name: str,
    waiter_name: str,
    force: bool = False,
    storage_type: Optional[str] = None,
) -> None:
    """
    Wait for a SageMaker feature group to be created, deleted or finish an update.

    Args:
        client: The boto3 SageMaker client.
        module: The Ansible module instance (provides wait and wait_timeout).
        feature_group_name: The name of the feature group.
        waiter_name: One of feature_group_created, feature_group_deleted or feature_group_updated.
        force: Wait even when O(wait=false), e.g. between consecutive UpdateFeatureGroup calls.
        storage_type: The online store storage type of the feature group; selects the default wait_timeout.
    """
    if not (force or module.params.get("wait", True)):
        return

    delay = 5
    wait_timeout = feature_group_wait_timeout(module.params.get("wait_timeout"), storage_type)
    max_attempts = max(1, wait_timeout // delay)
    waiter = get_waiter(client, waiter_name)
    try:
        waiter.wait(
            FeatureGroupName=feature_group_name,
            WaiterConfig={"Delay": delay, "MaxAttempts": max_attempts},
        )
    except WaiterError as e:
        last_response = e.last_response or {}
        status = last_response.get("FeatureGroupStatus")
        update_status = last_response.get("LastUpdateStatus") or {}
        if status in ("CreateFailed", "DeleteFailed"):
            module.fail_json(
                msg=(
                    f"SageMaker feature group {feature_group_name} entered {status} state: "
                    f"{last_response.get('FailureReason', 'no reason reported')}"
                )
            )
        if waiter_name == "feature_group_updated" and update_status.get("Status") == "Failed":
            module.fail_json(
                msg=(
                    f"Update of SageMaker feature group {feature_group_name} failed: "
                    f"{update_status.get('FailureReason', 'no reason reported')}"
                )
            )
        module.fail_json(msg=f"Error waiting for SageMaker feature group {feature_group_name} ({waiter_name}): {e}")
