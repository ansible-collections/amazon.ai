# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from unittest.mock import MagicMock

import pytest
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.common import build_session
from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.common import validate_client_token

TOKEN = "11111111-2222-3333-4444-555555555555"


class FailJson(Exception):
    pass


def _module():
    module = MagicMock()
    module.fail_json.side_effect = FailJson
    return module


@pytest.mark.parametrize("token", [TOKEN, "a" * 33, "a" * 256, "a--b" + "c" * 30])
def test_validate_client_token_accepts_valid(token):
    module = _module()

    validate_client_token(module, token)

    module.fail_json.assert_not_called()


@pytest.mark.parametrize("token", ["a" * 32, "a" * 257, "-" + "a" * 35, "a" * 35 + "-", "a" * 35 + "_", "abc"])
def test_validate_client_token_rejects_invalid(token):
    module = _module()

    with pytest.raises(FailJson):
        validate_client_token(module, token)

    assert "33-256 characters" in module.fail_json.call_args.kwargs["msg"]


def test_build_session_returns_session_and_parent_identifiers():
    assert build_session("sid", "def", "run") == {
        "session_id": "sid",
        "workflow_definition_name": "def",
        "workflow_run_id": "run",
    }
