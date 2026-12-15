# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

DOCUMENTATION = r"""
name: sagemaker_prebuilt_ecr_image
short_description: Look up the ECR image URIs of prebuilt Amazon SageMaker AI containers
version_added: "2.1.0"
author:
  - Domen Dobnikar (@domendobnikar)
description:
  - Returns the Amazon ECR image URIs of AWS-owned prebuilt Amazon SageMaker AI container images for a framework, region and image scope.
  - Covers Deep Learning Containers, framework containers and built-in algorithm images.
  - URIs are resolved through the SageMaker Python SDK, so the correct account ID and tag scheme are used for each region and framework.
  - All published versions are returned unless narrowed down with O(version), O(py_version) and O(processor).
  - URIs are returned newest version first.
options:
  _terms:
    description:
      - This lookup takes no terms.
      - Passing any term raises an error.
    required: false
    type: list
    elements: str
  framework:
    description:
      - The framework or built-in algorithm whose images to return.
    required: true
    type: str
    choices:
      - autogluon
      - blazingtext
      - chainer
      - factorization-machines
      - forecasting-deepar
      - huggingface
      - image-classification
      - ipinsights
      - kmeans
      - knn
      - lda
      - linear-learner
      - mxnet
      - ntm
      - object-detection
      - object2vec
      - pca
      - pytorch
      - randomcutforest
      - semantic-segmentation
      - seq2seq
      - sklearn
      - spark
      - tensorflow
      - xgboost
  region:
    description:
      - The AWS region the images are published in, for example V(us-east-1).
      - Which regions are supported depends on the framework and version.
      - Versions not published in the region are omitted with a warning.
    required: true
    type: str
  image_scope:
    description:
      - The image scope to return images for.
      - Not every framework offers every scope; a scope the framework does not offer is handled according to O(on_missing).
    required: true
    type: str
    choices: ["training", "inference", "inference_graviton", "eia", "processing"]
  version:
    description:
      - Only return images for these framework versions.
      - Each element is a concrete version such as V(2.5.1) or V(1.7-1), or an alias such as V(2.5) or V(latest) that the SDK resolves to a concrete version.
      - Versions are matched exactly, there is no prefix matching.
      - A version unknown for O(framework) and O(image_scope) is skipped with a warning that lists the valid versions.
      - When none of the requested versions is known, O(on_missing) applies.
      - When not set, images for all versions are returned.
    required: false
    type: list
    elements: str
  py_version:
    description:
      - Only return images for this Python version.
      - Accepts V(py312) or V(3.12); both are normalised to V(py312), and V(3) to V(py3).
      - When not set, images for all Python versions are returned.
    required: false
    type: str
  processor:
    description:
      - Only return images for this processor type.
      - Ignored for versions that publish a single image for all processors, such as built-in algorithms.
      - When not set, images for all processor types are returned.
    required: false
    type: str
    choices: ["cpu", "gpu"]
  on_missing:
    description:
      - Action to take when no image matches.
      - This covers an O(image_scope) not offered by O(framework), no version published in O(region), and filters that match no image.
      - It also covers a O(version) list in which no element is known for O(framework) and O(image_scope).
      - V(error) will raise a fatal error.
      - V(skip) will silently return an empty list.
      - V(warn) will return an empty list and issue a warning.
    default: error
    type: str
    choices: ["error", "skip", "warn"]
requirements:
  - python >= 3.10
  - sagemaker-core >= 2.24.0
  - boto3 >= 1.43.90
notes:
  - No AWS API call is made and no IAM permissions are required; image URIs are resolved offline by the SageMaker Python SDK.
  - C(sagemaker-core) is not a dependency of the collection as a whole; it is only needed by this lookup and is not installed
    by C(pip install -r requirements.txt).
  - Lookup plugins run in the Python interpreter of the Ansible controller, so C(sagemaker-core) must be installed there,
    for example with C(pip install 'sagemaker-core>=2.24.0' six). Setting C(ansible_python_interpreter) has no effect on lookups.
  - C(sagemaker-core) imports C(six) but does not declare it as a dependency, so install C(six) alongside it.
  - The image catalogue is the one bundled with the installed C(sagemaker-core) package. Upgrade it to see newer images and regions.
  - The existence of an image in Amazon ECR is not verified.
seealso:
  - module: amazon.ai.sagemaker_model
  - module: amazon.ai.sagemaker_training_job
"""

EXAMPLES = r"""
- name: Look up all PyTorch training images in the current region
  ansible.builtin.debug:
    msg: "{{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='pytorch', region='us-east-1', image_scope='training') }}"

- name: Look up PyTorch inference images for a concrete version and an alias
  ansible.builtin.set_fact:
    pytorch_images: >-
      {{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='pytorch', region='us-east-1',
               image_scope='inference', version=['2.5.1', '2.4']) }}

- name: Look up the GPU image for Python 3.11
  ansible.builtin.set_fact:
    pytorch_gpu_images: >-
      {{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='pytorch', region='us-east-1',
               image_scope='training', version=['2.5.1'], py_version='3.11', processor='gpu') }}

- name: Look up the image of a built-in algorithm
  ansible.builtin.set_fact:
    kmeans_image: "{{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='kmeans', region='eu-west-1', image_scope='training') | first }}"

- name: Return an empty list instead of failing when the framework does not offer the scope
  ansible.builtin.set_fact:
    spark_images: "{{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='spark', region='us-east-1', image_scope='training', on_missing='skip') }}"

- name: Create a SageMaker model from the newest matching prebuilt image
  amazon.ai.sagemaker_model:
    state: present
    model_name: "example-model"
    execution_role_arn: "arn:aws:iam::123456789012:role/SageMakerExecutionRole"
    primary_container:
      image: >-
        {{ query('amazon.ai.sagemaker_prebuilt_ecr_image', framework='xgboost', region='us-east-1',
                 image_scope='inference', version=['1.7-1']) | first }}
      model_data_url: "s3://example-bucket/model.tar.gz"
"""

RETURN = r"""
_raw:
  description:
    - The ECR image URIs of the matching prebuilt images, newest version first.
    - An empty list when nothing matches and O(on_missing) is V(warn) or V(skip).
  type: list
  elements: str
  sample:
    - "763104351884.dkr.ecr.us-east-1.amazonaws.com/pytorch-training:2.5.1-gpu-py311"
    - "763104351884.dkr.ecr.us-east-1.amazonaws.com/pytorch-training:2.5.1-cpu-py311"
"""

import importlib.metadata
import re
from typing import Dict
from typing import Iterator
from typing import List
from typing import Optional
from typing import Tuple

from ansible.errors import AnsibleLookupError
from ansible.module_utils.compat.version import LooseVersion
from ansible.plugins.lookup import LookupBase

try:
    from sagemaker.core import image_uris

    HAS_SAGEMAKER_CORE = True
except ImportError:
    HAS_SAGEMAKER_CORE = False

_MIN_SAGEMAKER_CORE_VERSION = "2.24.0"
_SDK_REQUIRED_MSG = f"sagemaker-core >= {_MIN_SAGEMAKER_CORE_VERSION} is required for this lookup"

# The SDK maps these pseudo instance types to the cpu / gpu processor without needing a real instance type.
_INSTANCE_TYPE = {"cpu": "local", "gpu": "local_gpu", None: None}
_INSTANCE_TYPE_ORDER = {None: 0, "local": 1, "local_gpu": 2}


def _check_sdk() -> None:
    if not HAS_SAGEMAKER_CORE:
        raise AnsibleLookupError(_SDK_REQUIRED_MSG)
    try:
        installed = importlib.metadata.version("sagemaker-core")
    except importlib.metadata.PackageNotFoundError:
        raise AnsibleLookupError(_SDK_REQUIRED_MSG)
    if LooseVersion(installed) < LooseVersion(_MIN_SAGEMAKER_CORE_VERSION):
        raise AnsibleLookupError(f"{_SDK_REQUIRED_MSG}, found {installed}")


def _normalize_py_version(value: str) -> str:
    if re.fullmatch(r"py\d+", value):
        return value
    match = re.fullmatch(r"(\d+)(?:\.(\d+))?", value)
    if match:
        return f"py{match.group(1)}{match.group(2) or ''}"
    raise AnsibleLookupError(f'"py_version" must look like "py312" or "3.12", not "{value}"')


def _scope_block(config: dict, image_scope: str) -> Optional[dict]:
    # Flat configs (built-in algorithms, chainer) list their scopes; the others nest one block per scope.
    if "versions" in config:
        return config if image_scope in config.get("scope", []) else None
    block = config.get(image_scope)
    if isinstance(block, dict) and "versions" in block:
        return block
    return None


def _offered_scopes(config: dict) -> List[str]:
    if "versions" in config:
        return list(config.get("scope", []))
    return [key for key, value in config.items() if isinstance(value, dict) and "versions" in value]


def _iter_leaves(framework: str, version_config: dict) -> Iterator[Tuple[Optional[str], Optional[str], dict]]:
    if "repository" in version_config:
        yield None, None, version_config
        return
    for key, child in version_config.items():
        if not isinstance(child, dict) or "repository" not in child:
            continue
        # HuggingFace nests by base framework (pytorch2.5.1), the others by Python version (py3).
        if framework == "huggingface":
            yield key, None, child
        else:
            yield None, key, child


def _resolve_versions(block: dict, requested: Optional[List[str]]) -> Tuple[List[str], List[str]]:
    concrete = list(block["versions"])
    if requested is None:
        return concrete, []
    aliases = block.get("version_aliases", {})
    resolved = []
    warn_msg = []
    for version in requested:
        target = version if version in block["versions"] else aliases.get(version)
        if target not in block["versions"]:
            valid = ", ".join(concrete + list(aliases))
            warn_msg.append(
                f'Unsupported version "{version}" for this framework and image scope. Valid versions: {valid}'
            )
            continue
        if target not in resolved:
            resolved.append(target)
    return resolved, warn_msg


def _version_sort_key(version: str) -> tuple:
    return tuple((0, int(part)) if part.isdigit() else (1, part) for part in re.split(r"[.-]", version))


def _build_combinations(
    framework: str,
    block: dict,
    region: str,
    versions: List[str],
    py_version: Optional[str],
    processor: Optional[str],
) -> Tuple[List[dict], List[str], bool]:
    combinations = []
    omitted = []
    region_found = False
    for version in versions:
        for base_framework_version, py_key, leaf in _iter_leaves(framework, block["versions"][version]):
            in_region = region in leaf.get("registries", {})
            region_found = region_found or in_region

            leaf_py_versions = [py_key] if py_key else (leaf.get("py_versions") or [None])
            leaf_py_versions = [p for p in leaf_py_versions if py_version is None or p == py_version]
            leaf_processors = block.get("processors") or leaf.get("processors") or [None]
            leaf_processors = [
                p for p in leaf_processors if p in _INSTANCE_TYPE and (p is None or processor is None or p == processor)
            ]
            if not leaf_py_versions or not leaf_processors:
                continue

            if not in_region:
                detail = base_framework_version or py_key
                label = f"{version} ({detail})" if detail else version
                if label not in omitted:
                    omitted.append(label)
                continue

            for leaf_py_version in leaf_py_versions:
                for leaf_processor in leaf_processors:
                    combinations.append(
                        dict(
                            framework=framework,
                            region=region,
                            version=version,
                            py_version=leaf_py_version,
                            instance_type=_INSTANCE_TYPE[leaf_processor],
                            base_framework_version=base_framework_version,
                        )
                    )
    return combinations, omitted, region_found


def _sort_uris(uris: Dict[str, dict]) -> List[str]:
    # Two stable sorts: processor ascending, then (version, py version) descending.
    ordered = sorted(uris.items(), key=lambda item: _INSTANCE_TYPE_ORDER[item[1]["instance_type"]])
    ordered.sort(
        key=lambda item: (
            _version_sort_key(item[1]["version"]),
            _version_sort_key((item[1]["py_version"] or "").removeprefix("py")),
        ),
        reverse=True,
    )
    return [item[0] for item in ordered]


class LookupModule(LookupBase):
    def run(self, terms, variables=None, **kwargs) -> List[str]:
        self.set_options(var_options=variables, direct=kwargs)

        if terms:
            raise AnsibleLookupError(
                "The sagemaker_prebuilt_ecr_image lookup takes no terms; use the framework, region and image_scope options"
            )

        _check_sdk()

        framework = self.get_option("framework")
        region = self.get_option("region")
        image_scope = self.get_option("image_scope")
        versions = self.get_option("version")
        processor = self.get_option("processor")
        py_version = self.get_option("py_version")
        if py_version is not None:
            py_version = _normalize_py_version(py_version)

        config = image_uris.config_for_framework(framework)
        block = _scope_block(config, image_scope)
        if block is None:
            return self._handle_missing(
                f'Framework "{framework}" does not offer image scope "{image_scope}". '
                f"Offered scopes: {', '.join(_offered_scopes(config))}"
            )

        resolved_versions, warn_msg = _resolve_versions(block, versions or None)
        if not resolved_versions:
            return self._handle_missing(" ".join(warn_msg))
        for msg in warn_msg:
            self._display.warning(msg)

        combinations, omitted, region_found = _build_combinations(
            framework, block, region, resolved_versions, py_version, processor
        )
        if not region_found:
            # Worst case scenario: nothing was found in this region
            return self._handle_missing(f'No {framework} {image_scope} image is published in region "{region}"')
        if not combinations:
            # Other "bad" scenario: region found but no combinations match the filters
            filters = [
                f"{name}={value}"
                for name, value in (("version", versions), ("py_version", py_version), ("processor", processor))
                if value
            ]
            message = (
                f'No {framework} {image_scope} image in region "{region}" matches {", ".join(filters) or "the request"}'
            )
            if omitted:
                message += f"; matching versions not published in the region: {', '.join(omitted)}"
            return self._handle_missing(message)
        if omitted:
            # Some combinations found but not all, we inform the user but proceed with the available ones
            self._display.warning(f"Versions not published in {region}, omitted: {', '.join(omitted)}")

        uris = {}
        for combination in combinations:
            try:
                uri = image_uris.retrieve(image_scope=image_scope, **combination)
            except ValueError as e:
                described = ", ".join(f"{name}={value}" for name, value in combination.items() if value is not None)
                raise AnsibleLookupError(f"Failed to resolve image URI for {described}: {e}") from e
            uris.setdefault(uri, combination)

        return _sort_uris(uris)

    def _handle_missing(self, message: str) -> list:
        on_missing = self.get_option("on_missing")
        if on_missing == "error":
            raise AnsibleLookupError(message)
        if on_missing == "warn":
            self._display.warning(message)
        return []
