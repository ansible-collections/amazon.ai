#!/usr/bin/env python

# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests for the bedrock_agentcore_memory module helpers and _memory_update_params."""

from unittest.mock import MagicMock
from unittest.mock import patch

import pytest
from ansible_collections.amazon.ai.plugins.module_utils.bedrock_agentcore import MemoryStatus
from ansible_collections.amazon.ai.plugins.module_utils.bedrock_agentcore import _memory_update_params
from ansible_collections.amazon.ai.plugins.modules.bedrock_agentcore_memory import _check_botocore_features
from ansible_collections.amazon.ai.plugins.modules.bedrock_agentcore_memory import _memory_result
from ansible_collections.amazon.ai.plugins.modules.bedrock_agentcore_memory import _memory_status_check
from ansible_collections.amazon.ai.plugins.modules.bedrock_agentcore_memory import _uses_key

MEMORY_MODULE = "ansible_collections.amazon.ai.plugins.modules.bedrock_agentcore_memory"

MEMORY_OPTIONS = (
    "description",
    "event_expiry_duration",
    "encryption_key_arn",
    "memory_execution_role_arn",
    "memory_strategies",
    "indexed_keys",
    "namespace_keys",
    "stream_delivery_resources",
    "tags",
)

STREAM_ARN = "arn:aws:kinesis:us-east-1:123456789012:stream/memory"

EXISTING = {
    "id": "mem-1234567890",
    "arn": "arn:aws:bedrock-agentcore:us-east-1:123456789012:memory/mem-1234567890",
    "name": "mem",
    "description": "Old",
    "status": "ACTIVE",
    "eventExpiryDuration": 30,
    "encryptionKeyArn": "arn:aws:kms:us-east-1:123456789012:key/abc",
    "memoryExecutionRoleArn": "arn:aws:iam::123456789012:role/memory",
    "indexedKeys": [{"key": "k1", "type": "STRING"}],
    "namespaceKeys": [{"key": "ns", "validation": {"allowedValues": ["a", "b"]}}],
    "streamDeliveryResources": {
        "resources": [
            {
                "kinesis": {
                    "dataStreamArn": STREAM_ARN,
                    "contentConfigurations": [{"type": "MEMORY_RECORDS", "level": "FULL_CONTENT"}],
                }
            }
        ]
    },
    "strategies": [
        {
            "strategyId": "facts-abcdef1234",
            "name": "facts",
            "description": "Facts",
            "type": "SEMANTIC",
            "status": "ACTIVE",
        }
    ],
}


class FailJsonException(Exception):
    """Stand-in for AnsibleModule.fail_json, which terminates execution via sys.exit."""


class ExitJsonException(Exception):
    """Stand-in for AnsibleModule.exit_json, which terminates execution via sys.exit."""


def _make_module(check_mode=False, **params):
    module = MagicMock()
    module.check_mode = check_mode
    module.params = dict({option: None for option in MEMORY_OPTIONS}, state="present", wait=True, wait_timeout=600)
    module.params.update(params)
    module.fail_json.side_effect = FailJsonException()
    module.exit_json.side_effect = ExitJsonException()
    return module


def _semantic(name, description=None):
    """A memory_strategies element as AnsibleModule hands it over, unset keys included as None."""
    element = {
        key: None
        for key in (
            "semantic_memory_strategy",
            "summary_memory_strategy",
            "user_preference_memory_strategy",
            "episodic_memory_strategy",
            "custom_memory_strategy",
        )
    }
    element["semantic_memory_strategy"] = {"name": name, "description": description, "namespace_templates": None}
    return element


# --------------------------------
# _uses_key
# --------------------------------


@pytest.mark.parametrize(
    "data, expected",
    [
        ({"target": 1}, True),
        ({"target": None}, False),
        ({"other": 1}, False),
        ([{"a": {"b": [{"target": {"x": 1}}]}}], True),
        ([{"a": {"b": [{"target": None}]}}], False),
        ({"a": "target"}, False),
        (None, False),
        ("target", False),
        ([], False),
    ],
    ids=[
        "top-level-set",
        "top-level-none",
        "absent",
        "nested-in-list-and-dict",
        "nested-none",
        "value-not-key",
        "none",
        "scalar",
        "empty-list",
    ],
)
def test_uses_key(data, expected):
    assert _uses_key(data, "target") is expected


# --------------------------------
# _check_botocore_features
# --------------------------------


def _make_versioned_module(installed, **params):
    module = _make_module(**params)
    module.botocore_at_least.side_effect = lambda version: tuple(map(int, version.split("."))) <= installed
    return module


def test_memory_botocore_gate_fails_on_top_level_option():
    module = _make_versioned_module((1, 43, 74), namespace_keys=[{"key": "ns"}])

    with pytest.raises(FailJsonException):
        _check_botocore_features(module)

    assert module.fail_json.call_args.kwargs["msg"] == "The namespace_keys option requires botocore >= 1.43.75."


def test_memory_botocore_gate_passes_when_every_feature_is_supported():
    strategies = [{"episodic_memory_strategy": {"name": "episodes", "record_expiry_specification": {"x": 1}}}]
    module = _make_versioned_module(
        (1, 43, 112),
        tags={"a": "b"},
        stream_delivery_resources={"resources": []},
        indexed_keys=[{"key": "k1", "type": "STRING"}],
        namespace_keys=[{"key": "ns"}],
        memory_strategies=strategies,
    )

    _check_botocore_features(module)

    module.fail_json.assert_not_called()


def test_memory_botocore_gate_ignores_unused_strategy_keys():
    strategies = [{"semantic_memory_strategy": {"name": "facts", "record_expiry_specification": None}}]
    module = _make_versioned_module((1, 39, 7), memory_strategies=strategies)

    _check_botocore_features(module)

    module.fail_json.assert_not_called()


# --------------------------------
# _memory_result
# --------------------------------


@pytest.mark.parametrize("memory", [None, {}])
@patch(f"{MEMORY_MODULE}.list_tags")
def test_memory_result_empty(mock_list_tags, memory):
    module = _make_module(tags={"a": "b"})

    assert _memory_result(MagicMock(), module, memory) == {}
    mock_list_tags.assert_not_called()


@patch(f"{MEMORY_MODULE}.list_tags")
def test_memory_result_snake_cases_without_tags(mock_list_tags):
    module = _make_module()
    memory = {"id": "mem-1", "arn": "arn:mem", "eventExpiryDuration": 30, "strategies": [{"strategyId": "s-1"}]}

    result = _memory_result(MagicMock(), module, memory)

    assert result == {
        "id": "mem-1",
        "arn": "arn:mem",
        "event_expiry_duration": 30,
        "strategies": [{"strategy_id": "s-1"}],
    }
    mock_list_tags.assert_not_called()


@pytest.mark.parametrize("tags", [{}, {"Env": "test"}])
@patch(f"{MEMORY_MODULE}.list_tags")
def test_memory_result_adds_tags_when_option_given(mock_list_tags, tags):
    mock_list_tags.return_value = {"Env": "test", "CamelKey": "v"}
    client = MagicMock()
    module = _make_module(tags=tags)

    result = _memory_result(client, module, {"arn": "arn:mem", "eventExpiryDuration": 30})

    mock_list_tags.assert_called_once_with(client, "arn:mem")
    assert result == {"arn": "arn:mem", "event_expiry_duration": 30, "tags": {"Env": "test", "CamelKey": "v"}}


# --------------------------------
# _memory_status_check
# --------------------------------


def _memory(status):
    return {"id": "mem-1", "arn": "arn:mem", "name": "mem", "status": status, "eventExpiryDuration": 30}


@patch(f"{MEMORY_MODULE}.get_memory")
@patch(f"{MEMORY_MODULE}.wait_for_memory_status")
def test_status_check_missing_memory(mock_wait, mock_get):
    module = _make_module()

    assert _memory_status_check(MagicMock(), module, None, "present") is None
    mock_wait.assert_not_called()
    mock_get.assert_not_called()


@pytest.mark.parametrize("check_mode", [False, True])
@pytest.mark.parametrize("status", ["ACTIVE", "FAILED"])
@pytest.mark.parametrize("state", ["present", "absent"])
@patch(f"{MEMORY_MODULE}.get_memory")
@patch(f"{MEMORY_MODULE}.wait_for_memory_status")
def test_status_check_settled_memory_is_returned_as_is(mock_wait, mock_get, state, status, check_mode):
    existing = _memory(status)
    module = _make_module(check_mode=check_mode, wait=False)

    assert _memory_status_check(MagicMock(), module, existing, state) is existing
    mock_wait.assert_not_called()
    mock_get.assert_not_called()


@pytest.mark.parametrize(
    "check_mode, wait, suffix",
    [(True, True, "(check mode)"), (False, False, "(not waiting)")],
)
@pytest.mark.parametrize("status", ["CREATING", "UPDATING", "DELETING"])
@patch(f"{MEMORY_MODULE}.wait_for_memory_status")
def test_status_check_transitional_memory_exits_without_waiting(mock_wait, status, check_mode, wait, suffix):
    existing = _memory(status)
    module = _make_module(check_mode=check_mode, wait=wait)

    with pytest.raises(ExitJsonException):
        _memory_status_check(MagicMock(), module, existing, "present")

    mock_wait.assert_not_called()
    module.exit_json.assert_called_once_with(
        changed=False,
        msg=f"Memory mem is currently in {status} state {suffix}.",
        memory={"id": "mem-1", "arn": "arn:mem", "name": "mem", "status": status, "event_expiry_duration": 30},
    )


@patch(f"{MEMORY_MODULE}.get_memory")
@patch(f"{MEMORY_MODULE}.wait_for_memory_status")
def test_status_check_deleting_with_state_absent_exits_after_wait(mock_wait, mock_get):
    client = MagicMock()
    module = _make_module()

    with pytest.raises(ExitJsonException):
        _memory_status_check(client, module, _memory("DELETING"), "absent")

    mock_wait.assert_called_once_with(client, module, "mem-1", MemoryStatus.DELETED)
    module.exit_json.assert_called_once_with(changed=False, msg="Memory mem is deleted.", memory={})
    mock_get.assert_not_called()


@patch(f"{MEMORY_MODULE}.get_memory")
@patch(f"{MEMORY_MODULE}.wait_for_memory_status")
def test_status_check_deleting_with_state_present_returns_refreshed_memory(mock_wait, mock_get):
    mock_get.return_value = None
    client = MagicMock()
    module = _make_module()

    assert _memory_status_check(client, module, _memory("DELETING"), "present") is None

    mock_wait.assert_called_once_with(client, module, "mem-1", MemoryStatus.DELETED)
    mock_get.assert_called_once_with(client, "mem-1")
    module.exit_json.assert_not_called()


@pytest.mark.parametrize("state", ["present", "absent"])
@pytest.mark.parametrize("status", ["CREATING", "UPDATING"])
@patch(f"{MEMORY_MODULE}.get_memory")
@patch(f"{MEMORY_MODULE}.wait_for_memory_status")
def test_status_check_in_progress_waits_for_active_and_refreshes(mock_wait, mock_get, status, state):
    refreshed = _memory("ACTIVE")
    mock_get.return_value = refreshed
    client = MagicMock()
    module = _make_module()

    assert _memory_status_check(client, module, _memory(status), state) is refreshed

    mock_wait.assert_called_once_with(client, module, "mem-1", MemoryStatus.ACTIVE)
    mock_get.assert_called_once_with(client, "mem-1")
    module.exit_json.assert_not_called()


# --------------------------------
# _memory_update_params
# --------------------------------


def _desired_matching_existing():
    """Module params that declare exactly what EXISTING already has."""
    return dict(
        description="Old",
        event_expiry_duration=30,
        encryption_key_arn=EXISTING["encryptionKeyArn"],
        memory_execution_role_arn=EXISTING["memoryExecutionRoleArn"],
        indexed_keys=[{"key": "k1", "type": "STRING"}],
        namespace_keys=[{"key": "ns", "validation": {"allowed_values": ["a", "b"], "regex_pattern": None}}],
        stream_delivery_resources={
            "resources": [
                {
                    "kinesis": {
                        "data_stream_arn": STREAM_ARN,
                        "content_configurations": [{"type": "MEMORY_RECORDS", "level": "FULL_CONTENT"}],
                    }
                }
            ]
        },
        memory_strategies=[_semantic("facts", description="Facts")],
    )


def test_update_params_no_options_supplied():
    assert _memory_update_params(_make_module(), EXISTING) == {}


def test_update_params_matching_options_is_idempotent():
    module = _make_module(**_desired_matching_existing())

    assert _memory_update_params(module, EXISTING) == {}
    module.fail_json.assert_not_called()


def test_update_params_scalar_changes():
    module = _make_module(description="New", event_expiry_duration=90, memory_execution_role_arn="arn:role/new")

    assert _memory_update_params(module, EXISTING) == {
        "description": "New",
        "event_expiry_duration": 90,
        "memory_execution_role_arn": "arn:role/new",
    }


def test_update_params_encryption_key_change_fails():
    module = _make_module(encryption_key_arn="arn:aws:kms:us-east-1:123456789012:key/other")

    with pytest.raises(FailJsonException):
        _memory_update_params(module, EXISTING)

    assert module.fail_json.call_args.kwargs["msg"] == (
        "encryption_key_arn cannot be changed on an existing memory; delete and recreate it."
    )


def test_update_params_encryption_key_on_unencrypted_memory_fails():
    existing = {k: v for k, v in EXISTING.items() if k != "encryptionKeyArn"}
    module = _make_module(encryption_key_arn="arn:aws:kms:us-east-1:123456789012:key/abc")

    with pytest.raises(FailJsonException):
        _memory_update_params(module, existing)


def test_update_params_adds_only_new_indexed_keys():
    module = _make_module(indexed_keys=[{"key": "k1", "type": "STRING"}, {"key": "k2", "type": "NUMBER"}])

    assert _memory_update_params(module, EXISTING) == {"add_indexed_keys": [{"key": "k2", "type": "NUMBER"}]}


def test_update_params_adds_indexed_keys_to_memory_without_any():
    existing = {k: v for k, v in EXISTING.items() if k != "indexedKeys"}
    module = _make_module(indexed_keys=[{"key": "k1", "type": "STRING"}])

    assert _memory_update_params(module, existing) == {"add_indexed_keys": [{"key": "k1", "type": "STRING"}]}


@pytest.mark.parametrize(
    "indexed_keys",
    [[], [{"key": "k2", "type": "STRING"}], [{"key": "k1", "type": "NUMBER"}]],
    ids=["remove-all", "replace", "retype"],
)
def test_update_params_rejects_removing_or_retyping_indexed_keys(indexed_keys):
    module = _make_module(indexed_keys=indexed_keys)

    with pytest.raises(FailJsonException):
        _memory_update_params(module, EXISTING)

    assert module.fail_json.call_args.kwargs["msg"] == "Indexed keys cannot be removed or changed once declared: k1."


@pytest.mark.parametrize(
    "namespace_keys, expected",
    [
        (
            [{"key": "ns", "validation": {"allowed_values": ["a"], "regex_pattern": None}}],
            [{"key": "ns", "validation": {"allowed_values": ["a"]}}],
        ),
        (
            [{"key": "ns", "validation": None}, {"key": "ns2", "validation": None}],
            [{"key": "ns"}, {"key": "ns2"}],
        ),
        ([], []),
    ],
    ids=["validation-changed", "key-added", "keys-removed"],
)
def test_update_params_namespace_keys_send_full_desired_list(namespace_keys, expected):
    module = _make_module(namespace_keys=namespace_keys)

    assert _memory_update_params(module, EXISTING) == {"namespace_keys": expected}


def test_update_params_namespace_keys_without_validation_match_existing():
    module = _make_module(namespace_keys=[{"key": "ns", "validation": None}])

    assert _memory_update_params(module, EXISTING) == {}


def test_update_params_stream_delivery_change():
    desired = {
        "resources": [
            {
                "kinesis": {
                    "data_stream_arn": STREAM_ARN,
                    "content_configurations": [{"type": "MEMORY_RECORDS", "level": "METADATA_ONLY"}],
                }
            }
        ]
    }
    module = _make_module(stream_delivery_resources=desired)

    assert _memory_update_params(module, EXISTING) == {"stream_delivery_resources": desired}


def test_update_params_empty_stream_delivery_matches_memory_without_any():
    existing = {k: v for k, v in EXISTING.items() if k != "streamDeliveryResources"}
    module = _make_module(stream_delivery_resources={"resources": []})

    assert _memory_update_params(module, existing) == {}


def test_update_params_memory_strategy_changes():
    module = _make_module(memory_strategies=[_semantic("facts", description="Durable facts"), _semantic("more")])

    assert _memory_update_params(module, EXISTING) == {
        "memory_strategies": {
            "add_memory_strategies": [{"semantic_memory_strategy": {"name": "more"}}],
            "modify_memory_strategies": [{"memory_strategy_id": "facts-abcdef1234", "description": "Durable facts"}],
        }
    }


def test_update_params_empty_memory_strategies_deletes_all():
    module = _make_module(memory_strategies=[])

    assert _memory_update_params(module, EXISTING) == {
        "memory_strategies": {"delete_memory_strategies": [{"memory_strategy_id": "facts-abcdef1234"}]}
    }


def test_update_params_invalid_memory_strategies_fail():
    strategies = [_semantic("dup"), _semantic("dup")]
    module = _make_module(memory_strategies=strategies)

    with pytest.raises(FailJsonException):
        _memory_update_params(module, EXISTING)

    assert module.fail_json.call_args.kwargs["msg"] == "Memory strategy name dup is declared more than once."


def test_update_params_strategy_change_on_managed_memory_fails():
    existing = dict(EXISTING, managedByResourceArn="arn:aws:bedrock-agentcore:us-east-1:123456789012:harness/h-1")
    module = _make_module(memory_strategies=[])

    with pytest.raises(FailJsonException):
        _memory_update_params(module, existing)

    assert module.fail_json.call_args.kwargs["msg"] == (
        "Memory mem is managed by arn:aws:bedrock-agentcore:us-east-1:123456789012:harness/h-1; "
        "change it through that resource."
    )


def test_update_params_unchanged_strategies_on_managed_memory_pass():
    existing = dict(EXISTING, managedByResourceArn="arn:aws:bedrock-agentcore:us-east-1:123456789012:harness/h-1")
    module = _make_module(description="New", memory_strategies=[_semantic("facts", description="Facts")])

    assert _memory_update_params(module, existing) == {"description": "New"}
