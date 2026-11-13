#!/usr/bin/env python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

import datetime
from unittest.mock import MagicMock
from unittest.mock import patch

import boto3
import pytest
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import SpaceStatus
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import ensure_inference_component_updated
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import wait_for_inference_component_status
from ansible_collections.amazon.ai.plugins.module_utils.sagemaker import wait_for_space_status
from ansible_collections.amazon.ai.plugins.module_utils.waiters import get_waiter
from ansible_collections.amazon.ai.plugins.module_utils.waiters import wait_for_image_version_deletion
from ansible_collections.amazon.ai.plugins.module_utils.waiters import wait_for_model_package_group_deletion
from botocore.exceptions import WaiterError
from botocore.stub import Stubber


class SageMaker:
    def describe_model_package_group(self, **kwargs):
        return kwargs

    def describe_space(self, **kwargs):
        return kwargs

    def describe_inference_component(self, **kwargs):
        return kwargs


def test_get_waiter_returns_model_package_group_deletion_waiter():
    waiter = get_waiter(SageMaker(), "model_package_group_deleted")

    assert waiter.name == "model_package_group_deleted"


@pytest.mark.parametrize("waiter_name", ["space_in_service", "space_deleted"])
def test_get_waiter_returns_space_waiter(waiter_name):
    waiter = get_waiter(SageMaker(), waiter_name)

    assert waiter.name == waiter_name


@patch("ansible_collections.amazon.ai.plugins.module_utils.waiters.get_waiter")
def test_wait_for_model_package_group_deletion_uses_timeout(mock_get_waiter):
    waiter = MagicMock()
    mock_get_waiter.return_value = waiter
    module = MagicMock()
    module.params = {"wait": True, "image_name": "img", "version": 1, "wait_timeout": 30}

    wait_for_model_package_group_deletion(
        MagicMock(),
        module,
        "example-group",
        wait_timeout=30,
    )

    mock_get_waiter.assert_called_once()
    waiter.wait.assert_called_once_with(
        ModelPackageGroupName="example-group",
        WaiterConfig={"Delay": 15, "MaxAttempts": 2},
    )


# --------------------------------------------------------------------------------------
# Custom image_version_deleted waiter (botocore's own waits for ResourceNotFoundException,
# but DescribeImageVersion raises ResourceNotFound)
# --------------------------------------------------------------------------------------
def _sagemaker_client():
    return boto3.client(
        "sagemaker", region_name="eu-north-1", aws_access_key_id="testing", aws_secret_access_key="testing"
    )


def _delete_waiter_module():
    module = MagicMock()
    module.params = {"wait": True, "image_name": "img", "version": 1, "wait_timeout": 30}
    module.fail_json.side_effect = SystemExit
    return module


def test_image_version_deleted_waiter_succeeds_on_resource_not_found():
    client = _sagemaker_client()
    stubber = Stubber(client)
    stubber.add_response("describe_image_version", {"ImageVersionStatus": "DELETING"})
    stubber.add_client_error("describe_image_version", service_error_code="ResourceNotFound", http_status_code=400)

    with stubber:
        get_waiter(client, "image_version_deleted").wait(
            ImageName="img", Version=1, WaiterConfig={"Delay": 0, "MaxAttempts": 3}
        )

    stubber.assert_no_pending_responses()


def test_image_version_deleted_waiter_fails_on_delete_failed():
    client = _sagemaker_client()
    stubber = Stubber(client)
    stubber.add_response("describe_image_version", {"ImageVersionStatus": "DELETE_FAILED", "FailureReason": "boom"})

    with stubber, pytest.raises(WaiterError):
        get_waiter(client, "image_version_deleted").wait(
            ImageName="img", Version=1, WaiterConfig={"Delay": 0, "MaxAttempts": 3}
        )


def test_botocore_image_version_deleted_waiter_does_not_accept_resource_not_found():
    """Documents why the custom waiter exists: the native one reports a finished delete as an error."""
    client = _sagemaker_client()
    stubber = Stubber(client)
    stubber.add_client_error("describe_image_version", service_error_code="ResourceNotFound", http_status_code=400)

    with stubber, pytest.raises(WaiterError):
        client.get_waiter("image_version_deleted").wait(
            ImageName="img", Version=1, WaiterConfig={"Delay": 0, "MaxAttempts": 2}
        )


def test_wait_for_image_version_deletion_is_skipped_when_wait_is_false():
    client = MagicMock()
    module = _delete_waiter_module()
    module.params = {"wait": False}

    wait_for_image_version_deletion(client, module)

    client.describe_image_version.assert_not_called()


def test_wait_for_image_version_deletion_reports_delete_failed_with_the_reason():
    client = _sagemaker_client()
    module = _delete_waiter_module()
    stubber = Stubber(client)
    stubber.add_response("describe_image_version", {"ImageVersionStatus": "DELETE_FAILED", "FailureReason": "boom"})

    with stubber, pytest.raises(SystemExit):
        wait_for_image_version_deletion(client, module)

    msg = module.fail_json.call_args.kwargs["msg"]
    assert "DELETE_FAILED" in msg
    assert "boom" in msg


def test_wait_for_image_version_deletion_reports_other_waiter_errors():
    client = _sagemaker_client()
    module = _delete_waiter_module()
    stubber = Stubber(client)
    stubber.add_client_error("describe_image_version", service_error_code="ValidationException", http_status_code=400)

    with stubber, pytest.raises(SystemExit):
        wait_for_image_version_deletion(client, module)

    assert "Error waiting for SageMaker image version img:1" in module.fail_json.call_args.kwargs["msg"]


@patch("ansible_collections.amazon.ai.plugins.module_utils.sagemaker.get_waiter")
def test_wait_for_space_status_uses_timeout(mock_get_waiter):
    waiter = MagicMock()
    mock_get_waiter.return_value = waiter
    module = MagicMock()
    module.params = {"wait_timeout": 30}

    wait_for_space_status(
        MagicMock(),
        module,
        "d-example",
        "example-space",
        SpaceStatus.IN_SERVICE,
    )

    mock_get_waiter.assert_called_once()
    waiter.wait.assert_called_once_with(
        DomainId="d-example",
        SpaceName="example-space",
        WaiterConfig={"Delay": 15, "MaxAttempts": 2},
    )


def _ic_module(wait_timeout=600):
    module = MagicMock()
    module.params = {"inference_component_name": "ic", "wait_timeout": wait_timeout}
    module.fail_json.side_effect = SystemExit
    return module


def _ic(status, **kwargs):
    now = datetime.datetime(2026, 11, 27)
    return {
        "InferenceComponentName": "ic",
        "InferenceComponentArn": "arn:aws:sagemaker:eu-north-1:123456789012:inference-component/ic",
        "EndpointName": "endpoint",
        "EndpointArn": "arn:aws:sagemaker:eu-north-1:123456789012:endpoint/endpoint",
        "VariantName": "AllTraffic",
        "CreationTime": now,
        "LastModifiedTime": now,
        "InferenceComponentStatus": status,
        **kwargs,
    }


def _wait_for_inference_component(waiter_name, *responses):
    # Each response is a describe response (dict) or the code of a client error (str).
    client = _sagemaker_client()
    stubber = Stubber(client)
    for response in responses:
        if isinstance(response, dict):
            stubber.add_response("describe_inference_component", response)
        else:
            stubber.add_client_error("describe_inference_component", service_error_code=response, http_status_code=400)

    with stubber:
        get_waiter(client, waiter_name).wait(
            InferenceComponentName="ic", WaiterConfig={"Delay": 0, "MaxAttempts": len(responses)}
        )

    stubber.assert_no_pending_responses()


@pytest.mark.parametrize(
    "waiter_name",
    ["inference_component_in_service", "inference_component_deleted", "inference_component_settled"],
)
def test_get_waiter_returns_inference_component_waiter(waiter_name):
    waiter = get_waiter(SageMaker(), waiter_name)

    assert waiter.name == waiter_name


@pytest.mark.parametrize(
    "waiter_name, responses",
    [
        pytest.param("inference_component_in_service", [_ic("Creating"), _ic("InService")], id="in-service"),
        pytest.param(
            "inference_component_in_service",
            ["ThrottlingException", _ic("InService")],
            id="in-service-after-throttling",
        ),
        pytest.param("inference_component_deleted", [_ic("Deleting"), "ValidationException"], id="deleted-when-gone"),
        pytest.param("inference_component_settled", [_ic("Updating"), _ic("InService")], id="settled-in-service"),
        pytest.param("inference_component_settled", [_ic("Creating"), _ic("Failed")], id="settled-failed"),
        pytest.param("inference_component_settled", ["ValidationException"], id="settled-when-gone"),
    ],
)
def test_inference_component_waiters_succeed(waiter_name, responses):
    _wait_for_inference_component(waiter_name, *responses)


@pytest.mark.parametrize(
    "waiter_name, responses",
    [
        pytest.param("inference_component_in_service", [_ic("Failed", FailureReason="boom")], id="in-service-failed"),
        pytest.param("inference_component_in_service", [_ic("Deleting")], id="in-service-deleting"),
        pytest.param("inference_component_in_service", ["ValidationException"], id="in-service-not-found"),
        pytest.param("inference_component_deleted", [_ic("Failed", FailureReason="boom")], id="deleted-failed"),
        pytest.param("inference_component_settled", [_ic("Deleting")], id="settled-deleting"),
    ],
)
def test_inference_component_waiters_fail(waiter_name, responses):
    with pytest.raises(WaiterError):
        _wait_for_inference_component(waiter_name, *responses)


@pytest.mark.parametrize(
    "kwargs, waiter_name",
    [
        ({}, "inference_component_in_service"),
        ({"deleted": True}, "inference_component_deleted"),
        ({"settle": True}, "inference_component_settled"),
    ],
)
@patch("ansible_collections.amazon.ai.plugins.module_utils.sagemaker.get_waiter")
def test_wait_for_inference_component_status_uses_timeout(mock_get_waiter, kwargs, waiter_name):
    waiter = mock_get_waiter.return_value
    client = MagicMock()

    wait_for_inference_component_status(client, _ic_module(wait_timeout=30), **kwargs)

    mock_get_waiter.assert_called_once_with(client, waiter_name)
    waiter.wait.assert_called_once_with(InferenceComponentName="ic", WaiterConfig={"Delay": 15, "MaxAttempts": 2})


@pytest.mark.parametrize(
    "reason, last_response, expected",
    [
        pytest.param(
            "Max attempts exceeded",
            {"InferenceComponentStatus": "Creating"},
            ["Timed out", "Last known status: 'Creating'"],
            id="timeout",
        ),
        pytest.param(
            "Waiter encountered a terminal failure state",
            {"InferenceComponentStatus": "Failed", "FailureReason": "no capacity"},
            ["status Failed", "no capacity"],
            id="failed",
        ),
        pytest.param(
            "Waiter encountered a terminal failure state",
            {"Error": {"Code": "ValidationException", "Message": "Could not find inference component"}},
            ["disappeared"],
            id="disappeared",
        ),
    ],
)
@patch("ansible_collections.amazon.ai.plugins.module_utils.sagemaker.get_waiter")
def test_wait_for_inference_component_status_reports_waiter_errors(mock_get_waiter, reason, last_response, expected):
    mock_get_waiter.return_value.wait.side_effect = WaiterError(name="w", reason=reason, last_response=last_response)
    module = _ic_module()
    client = MagicMock()

    with pytest.raises(SystemExit):
        wait_for_inference_component_status(client, module)

    message = module.fail_json.call_args.kwargs["msg"]
    assert all(text in message for text in expected)


def _ic_with_memory(memory, **kwargs):
    return _ic(
        "InService",
        Specification={"ModelName": "m", "ComputeResourceRequirements": {"MinMemoryRequiredInMb": memory}},
        **kwargs,
    )


def _ic_update_module():
    module = _ic_module()
    module.params["specification"] = {"compute_resource_requirements": {"min_memory_required_in_mb": 2048}}
    return module


@patch("ansible_collections.amazon.ai.plugins.module_utils.sagemaker.describe_inference_component")
def test_ensure_inference_component_updated_passes_when_values_are_reported(mock_describe):
    mock_describe.return_value = _ic_with_memory(2048)

    ensure_inference_component_updated(MagicMock(), _ic_update_module(), _ic_with_memory(1024))


@pytest.mark.parametrize(
    "described_failure, expected_detail",
    [
        pytest.param("Unable to deploy 0 out of 1 copies", "Unable to deploy 0 out of 1 copies", id="rolled-back"),
        pytest.param(None, None, id="not-reported-yet"),
    ],
)
@patch("ansible_collections.amazon.ai.plugins.module_utils.sagemaker.describe_inference_component")
def test_ensure_inference_component_updated_fails_when_values_are_not_reported(
    mock_describe, described_failure, expected_detail
):
    extra = {"FailureReason": described_failure} if described_failure else {}
    mock_describe.return_value = _ic_with_memory(1024, **extra)
    module = _ic_update_module()
    client = MagicMock()
    previous = _ic_with_memory(1024)

    with pytest.raises(SystemExit):
        ensure_inference_component_updated(client, module, previous)

    message = module.fail_json.call_args.kwargs["msg"]
    assert "does not report the requested specification" in message
    assert ("SageMaker reported" in message) == bool(expected_detail)


@patch("ansible_collections.amazon.ai.plugins.module_utils.sagemaker.describe_inference_component")
def test_ensure_inference_component_updated_ignores_a_failure_reason_from_before_the_update(mock_describe):
    mock_describe.return_value = _ic_with_memory(1024, FailureReason="old")
    module = _ic_update_module()
    client = MagicMock()
    previous = _ic_with_memory(1024, FailureReason="old")

    with pytest.raises(SystemExit):
        ensure_inference_component_updated(client, module, previous)

    assert "SageMaker reported" not in module.fail_json.call_args.kwargs["msg"]


@patch("ansible_collections.amazon.ai.plugins.module_utils.sagemaker.describe_inference_component")
def test_ensure_inference_component_updated_fails_when_the_component_is_gone(mock_describe):
    mock_describe.return_value = None
    module = _ic_update_module()
    client = MagicMock()
    previous = _ic_with_memory(1024)

    with pytest.raises(SystemExit):
        ensure_inference_component_updated(client, module, previous)

    assert "disappeared" in module.fail_json.call_args.kwargs["msg"]
