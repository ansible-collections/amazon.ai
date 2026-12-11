# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from unittest.mock import patch

import pytest
from ansible_collections.amazon.ai.plugins.filter.sagemaker_instance_recommendation import FilterModule

from ansible.errors import AnsibleFilterError

HELPER = "ansible_collections.amazon.ai.plugins.filter.sagemaker_instance_recommendation.recommend_instance_type"


@pytest.fixture(name="sagemaker_instance_recommendation")
def fixture_sagemaker_instance_recommendation():
    return FilterModule().filters()["sagemaker_instance_recommendation"]


def test_filters_maps_only_the_public_name():
    assert set(FilterModule().filters()) == {"sagemaker_instance_recommendation"}


@pytest.mark.parametrize(
    "value,kwargs,expected",
    [
        ("7b", {}, "ml.g5.2xlarge"),
        (13, {}, "ml.g5.12xlarge"),
        ("7b", {"task_type": "training"}, "ml.g5.48xlarge"),
        ("70b", {"precision": "int8"}, "ml.g5.48xlarge"),
        ("7b", {"family": "p5"}, "ml.p5.48xlarge"),
    ],
)
def test_filter_returns_the_recommended_instance_type(sagemaker_instance_recommendation, value, kwargs, expected):
    result = sagemaker_instance_recommendation(value, **kwargs)
    assert result == expected
    assert type(result) is str  # pylint: disable=unidiomatic-typecheck


def test_filter_passes_arguments_to_the_helper(sagemaker_instance_recommendation):
    with patch(HELPER, return_value="ml.g5.2xlarge") as helper:
        result = sagemaker_instance_recommendation("7b", task_type="training", precision="int8", family="g5")
    assert result == "ml.g5.2xlarge"
    helper.assert_called_once_with("7b", task_type="training", precision="int8", family="g5")


@pytest.mark.parametrize("error", [ValueError("bad value"), TypeError("bad type")])
def test_filter_converts_helper_errors_to_ansible_filter_error(sagemaker_instance_recommendation, error):
    with patch(HELPER, side_effect=error):
        with pytest.raises(AnsibleFilterError, match=str(error)) as exc_info:
            sagemaker_instance_recommendation("7b")
    assert exc_info.value.__cause__ is error


@pytest.mark.parametrize(
    "value,kwargs,match",
    [
        ("seven", {}, "model size 'seven' is not valid"),
        (None, {}, "got NoneType"),
        ("70b", {"task_type": "training"}, r"ml\.p5en\.48xlarge \(1128 GiB\)"),
        ("7b", {"family": "p5en"}, "family 'p5en' is not offered for task_type 'inference'"),
    ],
)
def test_filter_reports_invalid_input(sagemaker_instance_recommendation, value, kwargs, match):
    with pytest.raises(AnsibleFilterError, match=match):
        sagemaker_instance_recommendation(value, **kwargs)


def test_filter_rejects_unknown_keyword(sagemaker_instance_recommendation):
    with pytest.raises(TypeError):
        sagemaker_instance_recommendation("7b", model="7b")


def test_filter_rejects_positional_arguments_after_input(sagemaker_instance_recommendation):
    with pytest.raises(TypeError):
        sagemaker_instance_recommendation("7b", "training")
