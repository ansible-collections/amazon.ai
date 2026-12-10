# Copyright: Contributors to the Ansible project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from typing import Any
from typing import Dict
from typing import List

from ansible.module_utils.common.dict_transformations import camel_dict_to_snake_dict


def snake_calls(calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    # ignore_list does not reach dicts inside lists, so convert each call to keep its input unchanged.
    return [camel_dict_to_snake_dict(call, ignore_list=["input"]) for call in calls]
