# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests for the sagemaker_prebuilt_ecr_image lookup plugin."""

import importlib.metadata
from unittest.mock import MagicMock
from unittest.mock import call
from unittest.mock import patch

import pytest
from ansible_collections.amazon.ai.plugins.lookup import sagemaker_prebuilt_ecr_image as plugin
from ansible_collections.amazon.ai.plugins.lookup.sagemaker_prebuilt_ecr_image import LookupModule

from ansible.errors import AnsibleLookupError

MOD = "ansible_collections.amazon.ai.plugins.lookup.sagemaker_prebuilt_ecr_image"
ACCOUNT = "763104351884"
REGION = "us-east-1"

# Built-in algorithm: flat config, scopes listed, no processors or py versions.
FLAT_CONFIG = {
    "scope": ["inference", "training"],
    "versions": {"1": {"registries": {REGION: "382416733822"}, "repository": "kmeans"}},
}

# Framework: one block per scope, scope-level processors, leaf-level py versions.
PYTORCH_CONFIG = {
    "training": {
        "processors": ["cpu", "gpu"],
        "version_aliases": {"2.5": "2.5.1", "latest": "2.5.1"},
        "versions": {
            "2.4.0": {"py_versions": ["py311"], "registries": {REGION: ACCOUNT}, "repository": "pytorch-training"},
            "2.5.1": {
                "py_versions": ["py39", "py311"],
                "registries": {REGION: ACCOUNT, "eu-west-1": ACCOUNT},
                "repository": "pytorch-training",
            },
        },
    },
    "inference": {
        "processors": ["cpu"],
        "versions": {"2.5.1": {"py_versions": ["py311"], "registries": {REGION: ACCOUNT}, "repository": "x"}},
    },
}

# Py-nested version entry (tensorflow 1.13.1).
PY_NESTED_VERSION = {
    "py2": {"registries": {"eu-west-1": "520713654638"}, "repository": "sagemaker-tensorflow-scriptmode"},
    "py3": {"registries": {REGION: ACCOUNT, "eu-west-1": ACCOUNT}, "repository": "tensorflow-training"},
}

# HuggingFace version entry nested by base framework, with its own aliases.
HF_VERSION = {
    "version_aliases": {"pytorch2.5": "pytorch2.5.1"},
    "pytorch2.5.1": {"py_versions": ["py311"], "registries": {REGION: ACCOUNT}, "repository": "hf-pytorch"},
    "tensorflow2.4.1": {"py_versions": ["py37"], "registries": {"eu-west-1": ACCOUNT}, "repository": "hf-tf"},
}

# Each case runs against PYTORCH_CONFIG with framework=pytorch, region=us-east-1, image_scope=training.
MISSING_SCENARIOS = [
    pytest.param(
        {"image_scope": "eia"},
        'Framework "pytorch" does not offer image scope "eia". Offered scopes: training, inference',
        id="scope-not-offered",
    ),
    pytest.param(
        {"version": ["0.0.1"]},
        'Unsupported version "0.0.1" for this framework and image scope. Valid versions: 2.4.0, 2.5.1, 2.5, latest',
        id="no-known-version",
    ),
    pytest.param(
        {"region": "xx-fake-1"},
        'No pytorch training image is published in region "xx-fake-1"',
        id="region-unsupported",
    ),
    pytest.param(
        {"py_version": "py27"},
        'No pytorch training image in region "us-east-1" matches py_version=py27',
        id="no-match",
    ),
]

_PROCESSOR_TAG = {None: None, "local": "cpu", "local_gpu": "gpu"}


def _fake_retrieve(**kwargs):
    parts = [
        kwargs["version"],
        kwargs["base_framework_version"],
        _PROCESSOR_TAG[kwargs["instance_type"]],
        kwargs["py_version"],
    ]
    return f"{kwargs['framework']}-{kwargs['image_scope']}:{'-'.join(p for p in parts if p)}"


def _combination(version, py_version=None, instance_type=None, base_framework_version=None, framework="pytorch"):
    return dict(
        framework=framework,
        region=REGION,
        version=version,
        py_version=py_version,
        instance_type=instance_type,
        base_framework_version=base_framework_version,
    )


@pytest.fixture(name="lookup_plugin")
def fixture_lookup_plugin():
    lookup = LookupModule()
    lookup.params = {}

    def _get_option(option):
        return lookup.params.get(option)

    lookup.set_options = MagicMock()
    lookup.get_option = MagicMock(side_effect=_get_option)
    lookup._display = MagicMock()
    return lookup


class TestCheckSdk:
    def test_missing_package_raises(self):
        with patch(f"{MOD}.HAS_SAGEMAKER_CORE", False):
            with pytest.raises(AnsibleLookupError, match=r"^sagemaker-core >= 2\.24\.0 is required for this lookup$"):
                plugin._check_sdk()

    @patch.object(importlib.metadata, "version", side_effect=importlib.metadata.PackageNotFoundError("sagemaker-core"))
    @patch(f"{MOD}.HAS_SAGEMAKER_CORE", True)
    def test_missing_distribution_metadata_raises(self, _m_version):
        with pytest.raises(AnsibleLookupError, match=r"^sagemaker-core >= 2\.24\.0 is required for this lookup$"):
            plugin._check_sdk()

    @patch.object(importlib.metadata, "version", return_value="2.23.1")
    @patch(f"{MOD}.HAS_SAGEMAKER_CORE", True)
    def test_old_version_raises(self, m_version):
        with pytest.raises(AnsibleLookupError, match=r"required for this lookup, found 2\.23\.1$"):
            plugin._check_sdk()

        m_version.assert_called_once_with("sagemaker-core")

    @pytest.mark.parametrize("installed", ["2.24.0", "2.31.0", "3.0.0"])
    @patch(f"{MOD}.HAS_SAGEMAKER_CORE", True)
    def test_supported_version_passes(self, installed):
        with patch.object(importlib.metadata, "version", return_value=installed):
            plugin._check_sdk()


class TestNormalizePyVersion:
    @pytest.mark.parametrize(
        "value, expected",
        [("py312", "py312"), ("py3", "py3"), ("3.12", "py312"), ("3.9", "py39"), ("3", "py3")],
    )
    def test_valid_values(self, value, expected):
        assert plugin._normalize_py_version(value) == expected

    @pytest.mark.parametrize("value", ["python3", "py3.12", "3.12.1", "py", "", "3.x", "PY312"])
    def test_malformed_values_raise(self, value):
        with pytest.raises(AnsibleLookupError, match="py_version"):
            plugin._normalize_py_version(value)


class TestHandleMissing:
    def test_error_raises(self, lookup_plugin):
        lookup_plugin.params = {"on_missing": "error"}

        with pytest.raises(AnsibleLookupError, match="^nothing here$"):
            lookup_plugin._handle_missing("nothing here")

        lookup_plugin._display.warning.assert_not_called()

    def test_warn_warns_and_returns_empty_list(self, lookup_plugin):
        lookup_plugin.params = {"on_missing": "warn"}

        assert lookup_plugin._handle_missing("nothing here") == []
        lookup_plugin._display.warning.assert_called_once_with("nothing here")

    def test_skip_returns_empty_list_silently(self, lookup_plugin):
        lookup_plugin.params = {"on_missing": "skip"}

        assert lookup_plugin._handle_missing("nothing here") == []
        lookup_plugin._display.warning.assert_not_called()


class TestScopeBlock:
    def test_flat_config_offered_scope_returns_config(self):
        assert plugin._scope_block(FLAT_CONFIG, "training") is FLAT_CONFIG

    def test_flat_config_unlisted_scope_returns_none(self):
        assert plugin._scope_block(FLAT_CONFIG, "processing") is None

    def test_flat_config_without_scope_list_returns_none(self):
        config = {"versions": {"1": {"registries": {}, "repository": "x"}}}

        assert plugin._scope_block(config, "training") is None
        assert plugin._offered_scopes(config) == []

    def test_nested_config_present_scope_returns_block(self):
        assert plugin._scope_block(PYTORCH_CONFIG, "training") is PYTORCH_CONFIG["training"]

    @pytest.mark.parametrize("image_scope", ["eia", "processors", "inference_graviton"])
    def test_nested_config_absent_or_invalid_scope_returns_none(self, image_scope):
        config = {
            "training": PYTORCH_CONFIG["training"],
            "processors": ["cpu"],
            "inference_graviton": {"processors": ["cpu"]},
        }

        assert plugin._scope_block(config, image_scope) is None

    def test_offered_scopes_flat(self):
        assert plugin._offered_scopes(FLAT_CONFIG) == ["inference", "training"]

    def test_offered_scopes_nested_lists_only_blocks_with_versions(self):
        config = {
            "processing": {"versions": {}},
            "processors": ["cpu"],
            "inference_graviton": {"processors": ["cpu"]},
            "training": {"versions": {}},
        }

        assert plugin._offered_scopes(config) == ["processing", "training"]


class TestIterLeaves:
    def test_plain_leaf(self):
        leaf = PYTORCH_CONFIG["training"]["versions"]["2.5.1"]

        assert list(plugin._iter_leaves("pytorch", leaf)) == [(None, None, leaf)]

    def test_py_nested_leaves(self):
        assert list(plugin._iter_leaves("tensorflow", PY_NESTED_VERSION)) == [
            (None, "py2", PY_NESTED_VERSION["py2"]),
            (None, "py3", PY_NESTED_VERSION["py3"]),
        ]

    def test_huggingface_base_framework_leaves_skip_version_aliases(self):
        assert list(plugin._iter_leaves("huggingface", HF_VERSION)) == [
            ("pytorch2.5.1", None, HF_VERSION["pytorch2.5.1"]),
            ("tensorflow2.4.1", None, HF_VERSION["tensorflow2.4.1"]),
        ]

    def test_non_leaf_children_skipped(self):
        version_config = {"py3": {"repository": "x"}, "notes": "text", "extra": {"registries": {}}}

        assert list(plugin._iter_leaves("mxnet", version_config)) == [(None, "py3", {"repository": "x"})]


class TestResolveVersions:
    BLOCK = PYTORCH_CONFIG["training"]

    def test_none_returns_all_concrete_versions(self):
        assert plugin._resolve_versions(self.BLOCK, None) == (["2.4.0", "2.5.1"], [])

    def test_concrete_match(self):
        assert plugin._resolve_versions(self.BLOCK, ["2.4.0"]) == (["2.4.0"], [])

    def test_alias_resolved(self):
        assert plugin._resolve_versions(self.BLOCK, ["2.5"]) == (["2.5.1"], [])

    def test_duplicates_collapsed_keeping_first_occurrence(self):
        result = plugin._resolve_versions(self.BLOCK, ["2.5", "2.4.0", "2.5.1", "latest"])

        assert result == (["2.5.1", "2.4.0"], [])

    def test_unknown_element_skipped_with_message(self):
        resolved, messages = plugin._resolve_versions(self.BLOCK, ["2.5.1", "0.0.1"])

        assert resolved == ["2.5.1"]
        assert messages == [
            'Unsupported version "0.0.1" for this framework and image scope. '
            "Valid versions: 2.4.0, 2.5.1, 2.5, latest"
        ]

    def test_all_unknown_returns_empty_list_and_one_message_each(self):
        resolved, messages = plugin._resolve_versions(self.BLOCK, ["0.0.1", "9.9"])

        assert resolved == []
        assert len(messages) == 2
        assert '"0.0.1"' in messages[0]
        assert '"9.9"' in messages[1]

    def test_alias_to_unpublished_version_is_unknown(self):
        block = {"version_aliases": {"3.0": "3.0.0"}, "versions": {"2.5.1": {}}}

        resolved, messages = plugin._resolve_versions(block, ["3.0"])

        assert resolved == []
        assert messages == ['Unsupported version "3.0" for this framework and image scope. Valid versions: 2.5.1, 3.0']

    def test_block_without_aliases(self):
        resolved, messages = plugin._resolve_versions(FLAT_CONFIG, ["1", "latest"])

        assert resolved == ["1"]
        assert messages == ['Unsupported version "latest" for this framework and image scope. Valid versions: 1']


class TestVersionSortKey:
    def test_numeric_parts_compared_as_integers(self):
        assert plugin._version_sort_key("2.10.0") > plugin._version_sort_key("2.9.1")

    def test_dash_separated_versions(self):
        versions = ["1", "1.0-1", "1.4-2-py312", "1.7-1"]

        assert sorted(versions, key=plugin._version_sort_key, reverse=True) == ["1.7-1", "1.4-2-py312", "1.0-1", "1"]

    def test_split_into_typed_parts(self):
        assert plugin._version_sort_key("1.4-2-py312") == ((0, 1), (0, 4), (0, 2), (1, "py312"))

    def test_mixed_numeric_and_string_parts_do_not_raise(self):
        versions = ["latest", "1.0-a", "1.0-1", "1", ""]

        assert sorted(versions, key=plugin._version_sort_key) == ["1", "1.0-1", "1.0-a", "", "latest"]


class TestSortUris:
    def test_orders_by_version_then_py_version_descending_then_processor(self):
        uris = {
            "a": _combination("2.4.0", "py311", "local_gpu"),
            "b": _combination("2.10.0", "py39", "local"),
            "c": _combination("2.10.0", "py312", "local_gpu"),
            "d": _combination("2.10.0", "py312", "local"),
            "e": _combination("2.4.0", "py311", None),
            "f": _combination("1", None, None),
        }

        assert plugin._sort_uris(uris) == ["d", "c", "b", "e", "a", "f"]


class TestBuildCombinations:
    def test_scope_level_processors_and_leaf_py_versions(self):
        block = PYTORCH_CONFIG["training"]

        result = plugin._build_combinations("pytorch", block, REGION, ["2.5.1"], None, None)

        assert result == (
            [
                _combination("2.5.1", "py39", "local"),
                _combination("2.5.1", "py39", "local_gpu"),
                _combination("2.5.1", "py311", "local"),
                _combination("2.5.1", "py311", "local_gpu"),
            ],
            [],
            True,
        )

    def test_scope_level_processors_take_precedence_over_leaf(self):
        block = {
            "processors": ["gpu"],
            "versions": {"1.0": {"processors": ["cpu"], "registries": {REGION: ACCOUNT}, "repository": "x"}},
        }

        combinations, _omitted, _found = plugin._build_combinations("pytorch", block, REGION, ["1.0"], None, None)

        assert combinations == [_combination("1.0", None, "local_gpu")]

    def test_leaf_level_processors(self):
        block = {
            "versions": {
                "1.7-1": {
                    "processors": ["cpu"],
                    "py_versions": ["py3"],
                    "registries": {REGION: ACCOUNT},
                    "repository": "sagemaker-xgboost",
                }
            }
        }

        combinations, _omitted, _found = plugin._build_combinations("xgboost", block, REGION, ["1.7-1"], None, None)

        assert combinations == [_combination("1.7-1", "py3", "local", framework="xgboost")]

    def test_no_processors_and_no_py_versions(self):
        result = plugin._build_combinations("kmeans", FLAT_CONFIG, REGION, ["1"], None, None)

        assert result == ([_combination("1", framework="kmeans")], [], True)

    def test_unknown_processor_dropped(self):
        block = {
            "processors": ["cpu", "inf"],
            "versions": {"1.0": {"registries": {REGION: ACCOUNT}, "repository": "x"}},
        }

        combinations, _omitted, _found = plugin._build_combinations("pytorch", block, REGION, ["1.0"], None, None)

        assert combinations == [_combination("1.0", None, "local")]

    def test_py_nested_leaves_with_region_missing_for_some(self):
        block = {"processors": ["cpu"], "versions": {"1.13.1": PY_NESTED_VERSION}}

        result = plugin._build_combinations("tensorflow", block, REGION, ["1.13.1"], None, None)

        assert result == (
            [_combination("1.13.1", "py3", "local", framework="tensorflow")],
            ["1.13.1 (py2)"],
            True,
        )

    def test_huggingface_leaves_carry_base_framework_version(self):
        block = {"processors": ["gpu"], "versions": {"4.48.0": HF_VERSION}}

        result = plugin._build_combinations("huggingface", block, REGION, ["4.48.0"], None, None)

        assert result == (
            [_combination("4.48.0", "py311", "local_gpu", "pytorch2.5.1", framework="huggingface")],
            ["4.48.0 (tensorflow2.4.1)"],
            True,
        )

    def test_version_without_region_omitted(self):
        block = PYTORCH_CONFIG["training"]

        combinations, omitted, found = plugin._build_combinations(
            "pytorch", block, "eu-west-1", ["2.4.0", "2.5.1"], "py311", "cpu"
        )

        assert [c["version"] for c in combinations] == ["2.5.1"]
        assert omitted == ["2.4.0"]
        assert found is True

    def test_region_in_no_leaf(self):
        block = PYTORCH_CONFIG["training"]

        result = plugin._build_combinations("pytorch", block, "xx-fake-1", ["2.4.0", "2.5.1"], None, None)

        assert result == ([], ["2.4.0", "2.5.1"], False)

    def test_py_version_filter(self):
        block = PYTORCH_CONFIG["training"]

        combinations, _omitted, _found = plugin._build_combinations(
            "pytorch", block, REGION, ["2.4.0", "2.5.1"], "py39", None
        )

        assert combinations == [_combination("2.5.1", "py39", "local"), _combination("2.5.1", "py39", "local_gpu")]

    def test_py_version_filter_excludes_leaf_without_py_versions(self):
        result = plugin._build_combinations("kmeans", FLAT_CONFIG, REGION, ["1"], "py3", None)

        assert result == ([], [], True)

    def test_processor_filter(self):
        block = PYTORCH_CONFIG["training"]

        combinations, _omitted, _found = plugin._build_combinations("pytorch", block, REGION, ["2.4.0"], None, "gpu")

        assert combinations == [_combination("2.4.0", "py311", "local_gpu")]

    def test_processor_filter_ignored_for_leaf_without_processors(self):
        combinations, _omitted, _found = plugin._build_combinations("kmeans", FLAT_CONFIG, REGION, ["1"], None, "gpu")

        assert combinations == [_combination("1", framework="kmeans")]

    def test_filtered_out_leaf_not_listed_as_omitted(self):
        block = PYTORCH_CONFIG["training"]

        combinations, omitted, found = plugin._build_combinations(
            "pytorch", block, "eu-west-1", ["2.4.0", "2.5.1"], "py39", None
        )

        assert [(c["version"], c["py_version"]) for c in combinations] == [("2.5.1", "py39"), ("2.5.1", "py39")]
        assert omitted == []
        assert found is True


@patch(f"{MOD}._check_sdk")
@patch(f"{MOD}.image_uris", create=True)
class TestRun:
    @pytest.fixture(name="run_plugin")
    def fixture_run_plugin(self, lookup_plugin):
        lookup_plugin.params = {
            "framework": "pytorch",
            "region": REGION,
            "image_scope": "training",
            "on_missing": "error",
        }
        return lookup_plugin

    @staticmethod
    def _setup_sdk(m_image_uris, config=None):
        m_image_uris.config_for_framework.return_value = PYTORCH_CONFIG if config is None else config
        m_image_uris.retrieve.side_effect = _fake_retrieve

    def test_terms_rejected(self, m_image_uris, m_check_sdk, run_plugin):
        run_plugin.params["on_missing"] = "skip"

        with pytest.raises(AnsibleLookupError, match="takes no terms"):
            run_plugin.run(["x"], {})

        m_check_sdk.assert_not_called()
        m_image_uris.config_for_framework.assert_not_called()

    def test_sets_options_and_checks_sdk(self, m_image_uris, m_check_sdk, run_plugin):
        self._setup_sdk(m_image_uris)
        variables = {"some_var": "value"}

        run_plugin.run([], variables, framework="pytorch")

        run_plugin.set_options.assert_called_once_with(var_options=variables, direct={"framework": "pytorch"})
        m_check_sdk.assert_called_once_with()
        m_image_uris.config_for_framework.assert_called_once_with("pytorch")

    def test_sdk_error_propagates(self, m_image_uris, m_check_sdk, run_plugin):
        m_check_sdk.side_effect = AnsibleLookupError("sagemaker-core >= 2.24.0 is required for this lookup")

        with pytest.raises(AnsibleLookupError, match="sagemaker-core"):
            run_plugin.run([], {})

        m_image_uris.config_for_framework.assert_not_called()

    def test_malformed_py_version_raises_even_with_skip(self, m_image_uris, _m_check_sdk, run_plugin):
        run_plugin.params.update(py_version="python3", on_missing="skip")

        with pytest.raises(AnsibleLookupError, match="py_version"):
            run_plugin.run([], {})

        m_image_uris.config_for_framework.assert_not_called()

    def test_returns_sorted_uris_and_maps_instance_types(self, m_image_uris, _m_check_sdk, run_plugin):
        self._setup_sdk(m_image_uris)

        result = run_plugin.run([], {})

        assert result == [
            "pytorch-training:2.5.1-cpu-py311",
            "pytorch-training:2.5.1-gpu-py311",
            "pytorch-training:2.5.1-cpu-py39",
            "pytorch-training:2.5.1-gpu-py39",
            "pytorch-training:2.4.0-cpu-py311",
            "pytorch-training:2.4.0-gpu-py311",
        ]
        assert m_image_uris.retrieve.call_count == 6
        m_image_uris.retrieve.assert_any_call(
            image_scope="training",
            framework="pytorch",
            region=REGION,
            version="2.4.0",
            py_version="py311",
            instance_type="local_gpu",
            base_framework_version=None,
        )
        run_plugin._display.warning.assert_not_called()

    def test_filters_applied(self, m_image_uris, _m_check_sdk, run_plugin):
        self._setup_sdk(m_image_uris)
        run_plugin.params.update(version=["2.5"], py_version="3.11", processor="gpu")

        result = run_plugin.run([], {})

        assert result == ["pytorch-training:2.5.1-gpu-py311"]

    def test_empty_version_list_means_all_versions(self, m_image_uris, _m_check_sdk, run_plugin):
        self._setup_sdk(m_image_uris)
        run_plugin.params["version"] = []

        result = run_plugin.run([], {})

        assert len(result) == 6

    def test_duplicate_uris_collapsed(self, m_image_uris, _m_check_sdk, run_plugin):
        self._setup_sdk(m_image_uris)
        m_image_uris.retrieve.side_effect = None
        m_image_uris.retrieve.return_value = "kmeans:1"

        result = run_plugin.run([], {})

        assert result == ["kmeans:1"]
        assert m_image_uris.retrieve.call_count == 6

    def test_one_warning_per_unknown_version(self, m_image_uris, _m_check_sdk, run_plugin):
        self._setup_sdk(m_image_uris)
        run_plugin.params["version"] = ["2.4.0", "0.0.1", "9.9"]

        result = run_plugin.run([], {})

        assert result == ["pytorch-training:2.4.0-cpu-py311", "pytorch-training:2.4.0-gpu-py311"]
        valid = "Valid versions: 2.4.0, 2.5.1, 2.5, latest"
        assert run_plugin._display.warning.call_args_list == [
            call(f'Unsupported version "0.0.1" for this framework and image scope. {valid}'),
            call(f'Unsupported version "9.9" for this framework and image scope. {valid}'),
        ]

    def test_partial_region_warns_once(self, m_image_uris, _m_check_sdk, run_plugin):
        self._setup_sdk(m_image_uris)
        run_plugin.params["region"] = "eu-west-1"

        result = run_plugin.run([], {})

        assert len(result) == 4
        run_plugin._display.warning.assert_called_once_with("Versions not published in eu-west-1, omitted: 2.4.0")

    def test_no_match_names_versions_not_in_region(self, m_image_uris, _m_check_sdk, run_plugin):
        config = {
            "training": {
                "processors": ["cpu", "gpu"],
                "versions": {
                    "2.4.0": {"py_versions": ["py310"], "registries": {REGION: ACCOUNT}, "repository": "x"},
                    "2.5.1": {"py_versions": ["py311"], "registries": {"eu-west-1": ACCOUNT}, "repository": "x"},
                },
            }
        }
        self._setup_sdk(m_image_uris, config)
        run_plugin.params.update(region="eu-west-1", version=["2.4.0", "2.5.1"], py_version="py310", processor="gpu")

        with pytest.raises(AnsibleLookupError) as exc_info:
            run_plugin.run([], {})

        assert str(exc_info.value) == (
            "No pytorch training image in region \"eu-west-1\" matches version=['2.4.0', '2.5.1'], py_version=py310, "
            "processor=gpu; matching versions not published in the region: 2.4.0"
        )
        run_plugin._display.warning.assert_not_called()

    def test_value_error_from_retrieve_raises(self, m_image_uris, _m_check_sdk, run_plugin):
        self._setup_sdk(m_image_uris)
        m_image_uris.retrieve.side_effect = ValueError("Unsupported processor")
        run_plugin.params.update(version=["2.4.0"], processor="cpu")

        with pytest.raises(AnsibleLookupError) as exc_info:
            run_plugin.run([], {})

        assert str(exc_info.value) == (
            "Failed to resolve image URI for framework=pytorch, region=us-east-1, version=2.4.0, "
            "py_version=py311, instance_type=local: Unsupported processor"
        )

    @pytest.mark.parametrize("params, message", MISSING_SCENARIOS)
    def test_on_missing_error_raises(self, m_image_uris, _m_check_sdk, run_plugin, params, message):
        self._setup_sdk(m_image_uris)
        run_plugin.params.update(params)

        with pytest.raises(AnsibleLookupError) as exc_info:
            run_plugin.run([], {})

        assert str(exc_info.value) == message
        run_plugin._display.warning.assert_not_called()
        m_image_uris.retrieve.assert_not_called()

    @pytest.mark.parametrize("params, message", MISSING_SCENARIOS)
    def test_on_missing_warn_warns(self, m_image_uris, _m_check_sdk, run_plugin, params, message):
        self._setup_sdk(m_image_uris)
        run_plugin.params.update(params, on_missing="warn")

        assert run_plugin.run([], {}) == []
        run_plugin._display.warning.assert_called_once_with(message)
        m_image_uris.retrieve.assert_not_called()

    @pytest.mark.parametrize("params, message", MISSING_SCENARIOS)
    def test_on_missing_skip_is_silent(self, m_image_uris, _m_check_sdk, run_plugin, params, message):
        self._setup_sdk(m_image_uris)
        run_plugin.params.update(params, on_missing="skip")

        assert run_plugin.run([], {}) == []
        run_plugin._display.warning.assert_not_called()
        m_image_uris.retrieve.assert_not_called()
