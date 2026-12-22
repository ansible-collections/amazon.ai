# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from ansible_collections.amazon.ai.plugins.module_utils._nova_act_session.common import build_session


def test_build_session_returns_session_and_parent_identifiers():
    assert build_session("sid", "def", "run") == {
        "session_id": "sid",
        "workflow_definition_name": "def",
        "workflow_run_id": "run",
    }
