# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from typing import Dict


def build_session(session_id: str, workflow_definition_name: str, workflow_run_id: str) -> Dict[str, str]:
    return {
        "session_id": session_id,
        "workflow_definition_name": workflow_definition_name,
        "workflow_run_id": workflow_run_id,
    }
