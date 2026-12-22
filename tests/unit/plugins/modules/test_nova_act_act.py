# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from unittest.mock import MagicMock

import pytest
from ansible_collections.amazon.ai.plugins.modules.nova_act_act import _act_status_check

ACT_ID = "aaaaaaaa-1111-2222-3333-444444444444"


class FailJson(Exception):
    pass


def _module(status):
    module = MagicMock()
    module.params = {"status": status}
    module.fail_json.side_effect = FailJson
    return module


@pytest.mark.parametrize(
    "current,desired",
    [("SUCCEEDED", "SUCCEEDED"), ("PENDING_CLIENT_ACTION", "FAILED"), ("RUNNING", "SUCCEEDED"), ("FAILED", None)],
)
def test_act_status_check_passes(current, desired):
    module = _module(desired)

    _act_status_check(module, {"act_id": ACT_ID, "status": current}, False)

    module.fail_json.assert_not_called()


@pytest.mark.parametrize("current,desired", [("SUCCEEDED", "FAILED"), ("FAILED", "SUCCEEDED"), ("TIMED_OUT", "FAILED")])
def test_act_status_check_fails_on_finished_act(current, desired):
    module = _module(desired)
    act = {"act_id": ACT_ID, "status": current}

    with pytest.raises(FailJson):
        _act_status_check(module, act, True)

    kwargs = module.fail_json.call_args.kwargs
    assert "cannot be changed" in kwargs["msg"]
    assert kwargs["changed"] is True
    assert kwargs["act"] == act
