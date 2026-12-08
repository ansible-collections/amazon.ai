# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""AWS-free logic for the amazon.ai.sagemaker_instance_recommendation filter."""

import math
import re
from typing import Optional
from typing import Tuple

from ansible.module_utils.common.text.converters import to_text

# Total accelerator memory per instance, in GiB, as the "Accelerator memory" column of
# https://docs.aws.amazon.com/ec2/latest/instancetypes/ac.html gives it.
# Instance types valid for training and inference per
# https://docs.aws.amazon.com/sagemaker/latest/APIReference/API_ResourceConfig.html and
# https://docs.aws.amazon.com/sagemaker/latest/APIReference/API_ProductionVariant.html
INSTANCE_MEMORY_GIB = {
    "ml.g5.2xlarge": 22,
    "ml.g5.12xlarge": 89,
    "ml.g5.48xlarge": 178,
    "ml.p4d.24xlarge": 320,
    "ml.p5.48xlarge": 640,
    "ml.p5en.48xlarge": 1128,
}

# Candidate instances per task, smallest first.
INFERENCE_LADDER = (
    "ml.g5.2xlarge",
    "ml.g5.12xlarge",
    "ml.g5.48xlarge",
    "ml.p4d.24xlarge",
    "ml.p5.48xlarge",
)
TRAINING_LADDER = INFERENCE_LADDER + ("ml.p5en.48xlarge",)
LADDERS = {"inference": INFERENCE_LADDER, "training": TRAINING_LADDER}
TASK_TYPES = tuple(LADDERS)

# Weight bytes per parameter by precision:
# https://docs.djl.ai/master/docs/serving/serving/docs/lmi/deployment_guide/instance-type-selection.html
BYTES_PER_PARAM = {"fp32": 4, "fp16": 2, "bf16": 2, "int8": 1}

# Full fine-tune with mixed precision and Adam, activations excluded:
# https://docs.aws.amazon.com/sagemaker/latest/dg/model-parallel-intro-v2.html
TRAINING_BYTES_PER_PARAM = 20

# Headroom over the weights for KV cache, activations and runtime. Not an AWS figure: chosen so every
# row of the LMI instance-selection table (URL above) maps to one of the instances it lists, and the
# JumpStart Llama-3.1 8B inference default (22 GiB) holds.
INFERENCE_OVERHEAD = 1.4

GIB = 2**30

_SUFFIXES = {"": 10**9, "b": 10**9, "m": 10**6}
_MODEL_SIZE_RE = re.compile(r"^(\d+(?:\.\d+)?|\.\d+)\s*([bm]?)$")
_ACCEPTED_SIZES = "a parameter count such as '7b', '7.5B' or '350m', or a number of billions"


def instance_family(instance_type: str) -> str:
    """Return the family of an ``ml.<family>.<size>`` instance type."""
    return instance_type.split(".")[1]


def families(task_type: str) -> Tuple[str, ...]:
    """Return the instance families in a task's ladder, in ladder order."""
    return tuple(dict.fromkeys(instance_family(i) for i in LADDERS[task_type]))


ALL_FAMILIES = tuple(dict.fromkeys(f for task in TASK_TYPES for f in families(task)))


def parse_model_size(value) -> float:
    """Return the parameter count a model size such as ``'7b'``, ``'350m'`` or ``13`` stands for.

    A bare number means billions. Raises TypeError for an unsupported type and ValueError for a
    value that does not parse, or that is not a positive, finite number.
    """
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise TypeError(f"model size must be a string or a number, got {type(value).__name__}")

    if isinstance(value, str):
        match = _MODEL_SIZE_RE.match(to_text(value, errors="surrogate_or_strict").strip().lower())
        if not match:
            raise ValueError(f"model size {value!r} is not valid; expected {_ACCEPTED_SIZES}")
        params = float(match.group(1)) * _SUFFIXES[match.group(2)]
    else:
        try:
            params = float(value) * _SUFFIXES[""]
        except OverflowError as e:
            raise ValueError(
                f"model size {value!r} must be a positive, finite number; expected {_ACCEPTED_SIZES}"
            ) from e

    if not math.isfinite(params) or params <= 0:
        raise ValueError(f"model size {value!r} must be a positive number; expected {_ACCEPTED_SIZES}")
    return params


def estimate_memory_gib(params: float, task_type: str, precision: str) -> float:
    """Return the accelerator memory, in GiB, a model of ``params`` parameters needs.

    Inference: weights at ``precision`` times INFERENCE_OVERHEAD. Training: a full fine-tune at
    TRAINING_BYTES_PER_PARAM, whatever the precision.
    """
    if task_type == "training":
        return params * TRAINING_BYTES_PER_PARAM / GIB
    return params * BYTES_PER_PARAM[precision] * INFERENCE_OVERHEAD / GIB


def _check_choice(name: str, value, choices: Tuple[str, ...]) -> None:
    if value not in choices:
        raise ValueError(f"{name} {value!r} is not one of: {', '.join(choices)}")


def recommend_instance_type(
    model_size, *, task_type: str = "inference", precision: str = "bf16", family: Optional[str] = None
) -> str:
    """Return the smallest SageMaker instance type whose accelerator memory fits the model.

    Raises TypeError or ValueError for invalid arguments, and ValueError when no instance
    considered is large enough.
    """
    _check_choice("task_type", task_type, TASK_TYPES)
    _check_choice("precision", precision, tuple(BYTES_PER_PARAM))
    if family is not None:
        _check_choice("family", family, ALL_FAMILIES)
        if family not in families(task_type):
            raise ValueError(
                f"family {family!r} is not offered for task_type {task_type!r}; "
                f"accepted: {', '.join(families(task_type))}"
            )

    estimate = estimate_memory_gib(parse_model_size(model_size), task_type, precision)
    candidates = [i for i in LADDERS[task_type] if family is None or instance_family(i) == family]
    for instance_type in candidates:
        if INSTANCE_MEMORY_GIB[instance_type] >= estimate:
            return instance_type

    largest = candidates[-1]
    message = (
        f"model size {model_size!r} needs about {estimate:.1f} GiB of accelerator memory for {task_type}, "
        f"more than the largest instance considered, {largest} ({INSTANCE_MEMORY_GIB[largest]} GiB)"
    )
    if task_type == "training":
        message += (
            "; a full fine-tune this large needs multi-node training or a parameter-efficient method "
            "(LoRA/QLoRA), which this filter does not size"
        )
    raise ValueError(message)
