# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from ansible_collections.amazon.ai.plugins.module_utils._nova_act_step.common import snake_calls


def test_snake_calls_keeps_input_keys_unchanged():
    calls = [{"callId": "c1", "name": "agentType", "input": {"someKey": {"nestedKey": 1}}}]

    assert snake_calls(calls) == [{"call_id": "c1", "name": "agentType", "input": {"someKey": {"nestedKey": 1}}}]
