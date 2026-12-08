# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

import pytest
from ansible_collections.amazon.ai.plugins.plugin_utils.filter.sagemaker_instance_recommendation import ALL_FAMILIES
from ansible_collections.amazon.ai.plugins.plugin_utils.filter.sagemaker_instance_recommendation import GIB
from ansible_collections.amazon.ai.plugins.plugin_utils.filter.sagemaker_instance_recommendation import INFERENCE_LADDER
from ansible_collections.amazon.ai.plugins.plugin_utils.filter.sagemaker_instance_recommendation import (
    INSTANCE_MEMORY_GIB,
)
from ansible_collections.amazon.ai.plugins.plugin_utils.filter.sagemaker_instance_recommendation import TRAINING_LADDER
from ansible_collections.amazon.ai.plugins.plugin_utils.filter.sagemaker_instance_recommendation import (
    estimate_memory_gib,
)
from ansible_collections.amazon.ai.plugins.plugin_utils.filter.sagemaker_instance_recommendation import families
from ansible_collections.amazon.ai.plugins.plugin_utils.filter.sagemaker_instance_recommendation import parse_model_size
from ansible_collections.amazon.ai.plugins.plugin_utils.filter.sagemaker_instance_recommendation import (
    recommend_instance_type,
)

# -----------------------
# Encoded data
# -----------------------


def test_ladders_are_sorted_by_memory_and_known():
    for ladder in (INFERENCE_LADDER, TRAINING_LADDER):
        memories = [INSTANCE_MEMORY_GIB[i] for i in ladder]
        assert memories == sorted(memories)
        assert len(set(memories)) == len(memories)


def test_families():
    assert families("inference") == ("g5", "p4d", "p5")
    assert families("training") == ("g5", "p4d", "p5", "p5en")
    assert ALL_FAMILIES == ("g5", "p4d", "p5", "p5en")


# -----------------------
# parse_model_size
# -----------------------


@pytest.mark.parametrize(
    "value,expected",
    [
        ("7b", 7e9),
        ("7B", 7e9),
        ("7.5b", 7.5e9),
        ("350m", 350e6),
        ("350M", 350e6),
        (" 7b ", 7e9),
        ("7 b", 7e9),
        ("7", 7e9),
        (".5b", 0.5e9),
        (13, 13e9),
        (7.5, 7.5e9),
    ],
)
def test_parse_model_size(value, expected):
    assert parse_model_size(value) == pytest.approx(expected)


@pytest.mark.parametrize("value", ["", "   ", "abc", "7x", "7bb", "b", "-7b", "1e9", "0b", "0", 0, -7, 0.0])
def test_parse_model_size_rejects_bad_values(value):
    with pytest.raises(ValueError, match="model size"):
        parse_model_size(value)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_parse_model_size_rejects_non_finite(value):
    with pytest.raises(ValueError, match="positive number"):
        parse_model_size(value)


def test_parse_model_size_rejects_int_too_large_for_float():
    with pytest.raises(ValueError, match="positive, finite number") as exc_info:
        parse_model_size(10**400)
    assert isinstance(exc_info.value.__cause__, OverflowError)


@pytest.mark.parametrize("value", [None, True, False, [7], {"size": 7}, b"7b"])
def test_parse_model_size_rejects_bad_types(value):
    with pytest.raises(TypeError, match="must be a string or a number"):
        parse_model_size(value)


def test_parse_model_size_leaves_input_unchanged():
    value = " 7B "
    parse_model_size(value)
    assert value == " 7B "


# -----------------------
# estimate_memory_gib
# -----------------------


@pytest.mark.parametrize("precision,bytes_per_param", [("fp32", 4), ("fp16", 2), ("bf16", 2), ("int8", 1)])
def test_estimate_memory_gib_inference(precision, bytes_per_param):
    expected = 1e9 * bytes_per_param * 1.4 / GIB
    assert estimate_memory_gib(1e9, "inference", precision) == pytest.approx(expected)


@pytest.mark.parametrize("precision", ["fp32", "fp16", "bf16", "int8"])
def test_estimate_memory_gib_training_ignores_precision(precision):
    assert estimate_memory_gib(1e9, "training", precision) == pytest.approx(20e9 / GIB)


# -----------------------
# recommend_instance_type — the plan's §3.2 worked examples
# -----------------------


@pytest.mark.parametrize(
    "model_size,kwargs,expected",
    [
        ("7b", {}, "ml.g5.2xlarge"),
        ("8b", {}, "ml.g5.2xlarge"),
        ("8.4b", {}, "ml.g5.2xlarge"),
        ("8.5b", {}, "ml.g5.12xlarge"),
        (13, {}, "ml.g5.12xlarge"),
        ("35B", {}, "ml.g5.48xlarge"),
        ("70b", {}, "ml.p4d.24xlarge"),
        ("180b", {}, "ml.p5.48xlarge"),
        ("245b", {}, "ml.p5.48xlarge"),
        ("7b", {"precision": "fp32"}, "ml.g5.12xlarge"),
        ("70b", {"precision": "int8"}, "ml.g5.48xlarge"),
        ("70b", {"precision": "fp32"}, "ml.p5.48xlarge"),
        ("7b", {"family": "p5"}, "ml.p5.48xlarge"),
        ("350m", {"task_type": "training"}, "ml.g5.2xlarge"),
        ("7b", {"task_type": "training"}, "ml.g5.48xlarge"),
        ("13b", {"task_type": "training"}, "ml.p4d.24xlarge"),
        ("60.5b", {"task_type": "training"}, "ml.p5en.48xlarge"),
        ("7b", {"task_type": "training", "precision": "int8"}, "ml.g5.48xlarge"),
    ],
)
def test_recommend_instance_type_worked_examples(model_size, kwargs, expected):
    assert recommend_instance_type(model_size, **kwargs) == expected


@pytest.mark.parametrize(
    "model_size,kwargs,match",
    [
        ("246b", {}, r"641\.5 GiB.*ml\.p5\.48xlarge \(640 GiB\)"),
        ("60.6b", {"task_type": "training"}, r"1128\.8 GiB.*ml\.p5en\.48xlarge \(1128 GiB\)"),
        ("70b", {"task_type": "training"}, r"1303\.9 GiB.*multi-node training.*LoRA/QLoRA"),
        ("7b", {"family": "p5en"}, r"family 'p5en' is not offered for task_type 'inference'; accepted: g5, p4d, p5"),
    ],
)
def test_recommend_instance_type_worked_example_errors(model_size, kwargs, match):
    with pytest.raises(ValueError, match=match):
        recommend_instance_type(model_size, **kwargs)


# -----------------------
# recommend_instance_type — every ladder entry and family
# -----------------------


@pytest.mark.parametrize(
    "model_size,task_type,expected",
    [
        ("1b", "inference", "ml.g5.2xlarge"),
        ("13b", "inference", "ml.g5.12xlarge"),
        ("35b", "inference", "ml.g5.48xlarge"),
        ("70b", "inference", "ml.p4d.24xlarge"),
        ("180b", "inference", "ml.p5.48xlarge"),
        ("1b", "training", "ml.g5.2xlarge"),
        ("4b", "training", "ml.g5.12xlarge"),
        ("7b", "training", "ml.g5.48xlarge"),
        ("13b", "training", "ml.p4d.24xlarge"),
        ("30b", "training", "ml.p5.48xlarge"),
        ("60b", "training", "ml.p5en.48xlarge"),
    ],
)
def test_recommend_instance_type_reaches_every_ladder_entry(model_size, task_type, expected):
    assert recommend_instance_type(model_size, task_type=task_type) == expected


# Each rung's capacity in billions of parameters is memory_gib * 2**30 / bytes_per_param / 1e9, with
# 2.8 bytes per parameter for bf16 inference (2 x 1.4) and 20 for training. The sizes sit 0.001B
# either side of it.
@pytest.mark.parametrize(
    "model_size,task_type,expected",
    [
        ("8.436b", "inference", "ml.g5.2xlarge"),
        ("8.438b", "inference", "ml.g5.12xlarge"),
        ("34.129b", "inference", "ml.g5.12xlarge"),
        ("34.131b", "inference", "ml.g5.48xlarge"),
        ("68.258b", "inference", "ml.g5.48xlarge"),
        ("68.26b", "inference", "ml.p4d.24xlarge"),
        ("122.712b", "inference", "ml.p4d.24xlarge"),
        ("122.714b", "inference", "ml.p5.48xlarge"),
        ("245.426b", "inference", "ml.p5.48xlarge"),
        ("1.18b", "training", "ml.g5.2xlarge"),
        ("1.182b", "training", "ml.g5.12xlarge"),
        ("4.777b", "training", "ml.g5.12xlarge"),
        ("4.779b", "training", "ml.g5.48xlarge"),
        ("9.555b", "training", "ml.g5.48xlarge"),
        ("9.557b", "training", "ml.p4d.24xlarge"),
        ("17.179b", "training", "ml.p4d.24xlarge"),
        ("17.181b", "training", "ml.p5.48xlarge"),
        ("34.359b", "training", "ml.p5.48xlarge"),
        ("34.361b", "training", "ml.p5en.48xlarge"),
        ("60.558b", "training", "ml.p5en.48xlarge"),
    ],
)
def test_recommend_instance_type_both_sides_of_each_transition(model_size, task_type, expected):
    assert recommend_instance_type(model_size, task_type=task_type) == expected


@pytest.mark.parametrize(
    "model_size,task_type,largest",
    [
        ("245.428b", "inference", r"ml\.p5\.48xlarge \(640 GiB\)"),
        ("60.56b", "training", r"ml\.p5en\.48xlarge \(1128 GiB\)"),
    ],
)
def test_recommend_instance_type_just_above_the_largest_instance(model_size, task_type, largest):
    with pytest.raises(ValueError, match=largest):
        recommend_instance_type(model_size, task_type=task_type)


# 17179869184 and 34359738368 parameters x 20 bytes are exactly 320 and 640 GiB: an estimate equal to
# an instance's memory fits it (>=, not >).
@pytest.mark.parametrize(
    "model_size,expected_gib,expected",
    [
        ("17.179869184b", 320.0, "ml.p4d.24xlarge"),
        ("34.359738368b", 640.0, "ml.p5.48xlarge"),
    ],
)
def test_recommend_instance_type_exact_fit(model_size, expected_gib, expected):
    assert estimate_memory_gib(parse_model_size(model_size), "training", "bf16") == expected_gib
    assert recommend_instance_type(model_size, task_type="training") == expected


@pytest.mark.parametrize(
    "task_type,family,expected",
    [
        ("inference", "g5", "ml.g5.2xlarge"),
        ("inference", "p4d", "ml.p4d.24xlarge"),
        ("inference", "p5", "ml.p5.48xlarge"),
        ("training", "g5", "ml.g5.2xlarge"),
        ("training", "p4d", "ml.p4d.24xlarge"),
        ("training", "p5", "ml.p5.48xlarge"),
        ("training", "p5en", "ml.p5en.48xlarge"),
    ],
)
def test_recommend_instance_type_family_restricts_choice(task_type, family, expected):
    assert recommend_instance_type("1b", task_type=task_type, family=family) == expected


def test_recommend_instance_type_family_too_small():
    with pytest.raises(ValueError, match=r"largest instance considered, ml\.g5\.48xlarge \(178 GiB\)"):
        recommend_instance_type("70b", family="g5")


# -----------------------
# recommend_instance_type — invalid arguments
# -----------------------


@pytest.mark.parametrize(
    "kwargs,match",
    [
        ({"task_type": "serving"}, "task_type 'serving' is not one of: inference, training"),
        ({"precision": "fp8"}, "precision 'fp8' is not one of: fp32, fp16, bf16, int8"),
        ({"task_type": "training", "precision": "fp8"}, "precision 'fp8' is not one of"),
        ({"family": "g6"}, "family 'g6' is not one of: g5, p4d, p5, p5en"),
    ],
)
def test_recommend_instance_type_rejects_bad_arguments(kwargs, match):
    with pytest.raises(ValueError, match=match):
        recommend_instance_type("7b", **kwargs)


def test_recommend_instance_type_rejects_bad_model_size():
    with pytest.raises(ValueError, match="model size 'seven' is not valid"):
        recommend_instance_type("seven")


def test_recommend_instance_type_rejects_bad_model_size_type():
    with pytest.raises(TypeError, match="got NoneType"):
        recommend_instance_type(None)


def test_recommend_instance_type_rejects_positional_arguments():
    with pytest.raises(TypeError):
        recommend_instance_type("7b", "training")  # pylint: disable=too-many-function-args
