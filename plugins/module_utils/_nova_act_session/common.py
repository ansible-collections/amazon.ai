# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

import re
from typing import Dict

_CLIENT_TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9](-*[a-zA-Z0-9]){0,256}")
_CLIENT_TOKEN_MIN_LENGTH = 33
_CLIENT_TOKEN_MAX_LENGTH = 256


def validate_client_token(module, client_token: str) -> None:
    if not (
        _CLIENT_TOKEN_MIN_LENGTH <= len(client_token) <= _CLIENT_TOKEN_MAX_LENGTH
        and _CLIENT_TOKEN_PATTERN.fullmatch(client_token)
    ):
        module.fail_json(
            msg=(
                f"client_token must be {_CLIENT_TOKEN_MIN_LENGTH}-{_CLIENT_TOKEN_MAX_LENGTH} characters long, "
                "contain only letters, numbers, and hyphens, and start and end with a letter or number."
            )
        )


def build_session(session_id: str, workflow_definition_name: str, workflow_run_id: str) -> Dict[str, str]:
    return {
        "session_id": session_id,
        "workflow_definition_name": workflow_definition_name,
        "workflow_run_id": workflow_run_id,
    }
