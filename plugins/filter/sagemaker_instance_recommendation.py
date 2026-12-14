# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
name: sagemaker_instance_recommendation
short_description: Recommend a SageMaker instance type for a model of a given size
version_added: "2.1.0"
author:
  - Matej Artač (@matejart)
description:
  - Returns the smallest Amazon SageMaker AI instance type whose total accelerator memory fits a model with the given number of parameters.
  - Parameters are counted in decimal, so V(7b) is 7 x 10^9 parameters. Memory is compared in GiB (bytes / 2^30), the unit of the accelerator
    memory column in the EC2 instance type specifications.
  - For O(task_type=inference), the memory needed is the number of parameters multiplied by the bytes per parameter of O(precision) (V(fp32) 4,
    V(fp16) 2, V(bf16) 2, V(int8) 1) and by an overhead factor of 1.4 for the KV cache, activations and runtime.
  - For O(task_type=training), the memory needed is the number of parameters multiplied by 20 bytes, which is a full fine-tune with mixed
    precision and the Adam optimizer. Activations are not included, and O(precision) is ignored.
  - The first instance type of the ordered ladder whose accelerator memory is greater than or equal to the memory needed is returned. The
    ladder, the same for both tasks, is V(ml.g5.2xlarge) (22 GiB), V(ml.g5.12xlarge) (89 GiB), V(ml.g5.48xlarge) (178 GiB),
    V(ml.p4d.24xlarge) (320 GiB), V(ml.p5.48xlarge) (640 GiB) and V(ml.p5en.48xlarge) (1128 GiB).
  - The result is a heuristic memory estimate for a single instance. It assumes that the model is split across the GPUs of the instance, with
    tensor parallelism for inference and sharded training state (FSDP or DeepSpeed ZeRO-3) for training.
  - Host vCPU, RAM, network and price are not considered, and the filter does not check that the instance type is offered in the Region of the user.
  - The filter fails when no instance type considered is large enough.
options:
  _input:
    description:
      - The number of parameters of the model.
      - A string with a suffix V(b) for billions or V(m) for millions, in either case, such as V(7b), V(7.5B) or V(350m).
        A number without a suffix is a number of billions.
      - Must be a positive, finite string, integer or float. A null value, an empty string, a boolean or any other type makes the filter fail.
    type: raw
    required: true
  task_type:
    description:
      - Whether to size the instance for serving the model or for fine-tuning it.
    type: str
    default: inference
    choices: ["inference", "training"]
  precision:
    description:
      - The numeric precision of the model weights, which sets the bytes per parameter.
      - Used only for O(task_type=inference). It is ignored for O(task_type=training).
    type: str
    default: bf16
    choices: ["fp32", "fp16", "bf16", "int8"]
  family:
    description:
      - Restrict the choice to the instance types of one instance family of the ladder.
      - If omitted, no family restriction applies and all the instance types of the ladder are considered.
    type: str
    default: null
    choices: ["g5", "p4d", "p5", "p5en"]
positional: _input
notes:
  - The accelerator memory of each instance type comes from the EC2 accelerated computing instance specifications at
    U(https://docs.aws.amazon.com/ec2/latest/instancetypes/ac.html).
  - The 20 bytes per parameter for training come from U(https://docs.aws.amazon.com/sagemaker/latest/dg/model-parallel-intro-v2.html).
  - The bytes per parameter for inference come from
    U(https://docs.djl.ai/master/docs/serving/serving/docs/lmi/deployment_guide/instance-type-selection.html).
  - The overhead factor of 1.4 for inference is not an AWS figure. It is chosen so that each estimate falls in the same accelerator memory
    tier as an instance type that the instance type selection table of the Large Model Inference (LMI) deployment guide, or the default
    inference instance type of SageMaker JumpStart, gives for that model size.
  - Within a tier, the filter returns the smallest instance type, so it can differ from those recommendations. For a 7 billion parameter
    model, the LMI table gives V(ml.g5.4xlarge) and the filter returns V(ml.g5.2xlarge), both with one A10G GPU.
  - O(task_type=training) sizes a full fine-tune. The default fine-tunes of SageMaker JumpStart use LoRA and run on smaller instance types.
    A full fine-tune of a model larger than about 60 billion parameters needs multi-node training, which this filter does not size.
  - For recommendations measured on real endpoints, use SageMaker Inference Recommender.
seealso:
  - module: amazon.ai.sagemaker_training_job
  - module: amazon.ai.sagemaker_endpoint_config
  - name: Amazon SageMaker Inference Recommender
    description: Measured instance type recommendations.
    link: https://docs.aws.amazon.com/sagemaker/latest/dg/inference-recommender.html
"""

EXAMPLES = r"""
# Inference with the default precision (bf16)
inference_instance: "{{ '7b' | amazon.ai.sagemaker_instance_recommendation }}"
# => ml.g5.2xlarge

# A bare number is a number of billions
billions_instance: "{{ 13 | amazon.ai.sagemaker_instance_recommendation }}"
# => ml.g5.12xlarge

# Full fine-tune
training_instance: "{{ '7b' | amazon.ai.sagemaker_instance_recommendation(task_type='training') }}"
# => ml.g5.48xlarge

# Inference with 8-bit weights
int8_instance: "{{ '70b' | amazon.ai.sagemaker_instance_recommendation(precision='int8') }}"
# => ml.g5.48xlarge

# Restrict the choice to one instance family
p5_instance: "{{ '7b' | amazon.ai.sagemaker_instance_recommendation(family='p5') }}"
# => ml.p5.48xlarge

# Models measured in millions of parameters
millions_instance: "{{ '350m' | amazon.ai.sagemaker_instance_recommendation(task_type='training') }}"
# => ml.g5.2xlarge
"""

RETURN = r"""
_value:
  description: The recommended SageMaker instance type.
  type: str
  sample: "ml.g5.12xlarge"
"""

from typing import Callable
from typing import Dict
from typing import Optional

from ansible_collections.amazon.ai.plugins.plugin_utils.filter.sagemaker_instance_recommendation import (
    recommend_instance_type,
)

from ansible.errors import AnsibleFilterError


def _sagemaker_instance_recommendation(
    _input, *, task_type: str = "inference", precision: str = "bf16", family: Optional[str] = None
) -> str:
    try:
        return recommend_instance_type(_input, task_type=task_type, precision=precision, family=family)
    except (TypeError, ValueError) as e:
        raise AnsibleFilterError(str(e)) from e


class FilterModule:
    def filters(self) -> Dict[str, Callable[..., str]]:
        return {"sagemaker_instance_recommendation": _sagemaker_instance_recommendation}
