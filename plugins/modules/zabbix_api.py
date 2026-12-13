# Copyright: (c) 2026, pypb
# Apache License 2.0 (see LICENSE or https://www.apache.org/licenses/LICENSE-2.0)

from __future__ import annotations

DOCUMENTATION = r"""
---
module: zabbix_api
short_description: Call a method of the Zabbix API
version_added: 0.15.0
description:
  - Sends one JSON-RPC request to the Zabbix API and returns its result.
  - For the API calls that C(community.zabbix) has no module for, such as listing
    a host's web scenarios or items by tag.
  - Runs over the C(community.zabbix.zabbix) httpapi connection, like the
    C(community.zabbix) modules, so the host it runs on, or is delegated to,
    sets C(ansible_connection=httpapi), C(ansible_network_os=community.zabbix.zabbix)
    and how to log in.
author:
  - pypb (@pypb)
options:
  method:
    description:
      - The API method, such as C(host.get) or C(httptest.delete).
    type: str
    required: true
  params:
    description:
      - The method's parameters, a dict or, for methods such as C(host.delete), a list.
    type: raw
    default: {}
notes:
  - A method whose name ends in C(.get) reports no change, and runs in check mode.
    Any other method reports a change, and is skipped in check mode.
  - Requires C(community.zabbix) for the httpapi connection plugin.
attributes:
  check_mode:
    description: Can run in check mode and return changed status prediction without modifying target.
    support: partial
    details: Only C(.get) methods run in check mode.
seealso:
  - name: Zabbix API reference
    description: The methods and their parameters.
    link: https://www.zabbix.com/documentation/current/en/manual/api
"""

EXAMPLES = r"""
- name: List the web scenarios on a host that carry a tag
  pypb.homelab.zabbix_api:
    method: httptest.get
    params:
      output: [name]
      hostids: "{{ host_id }}"
      tags:
        - tag: managed-by
          value: ansible
          operator: 1
  delegate_to: zabbix-api.example.com
  register: scenarios

- name: Delete them
  pypb.homelab.zabbix_api:
    method: httptest.delete
    params: "{{ scenarios.result | map(attribute='httptestid') }}"
  delegate_to: zabbix-api.example.com
"""

RETURN = r"""
result:
  description: The C(result) member of the API's answer.
  returned: success, and not skipped in check mode
  type: raw
  sample:
    - httptestid: "12"
      name: Home page
"""

from uuid import uuid4

from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.common.text.converters import to_text
from ansible.module_utils.connection import Connection, ConnectionError


def is_read(method):
    return method.endswith(".get")


def call(connection, method, params):
    """Send one request, returning (result, error message).

    The community.zabbix httpapi plugin raises ConnectionError when the API
    answers with an error, and otherwise returns the HTTP status and the
    answer's result member.
    """
    payload = {"jsonrpc": "2.0", "method": method, "params": params, "id": str(uuid4())}
    try:
        # The plugin only takes zabbix_url_path into account once it has asked
        # for the API version, as the community.zabbix modules always do first.
        connection.api_version()
        code, result = connection.send_request(data=payload)
    except ConnectionError as e:
        return None, to_text(e)
    if not 200 <= code < 300:
        return None, f"HTTP {code}: {to_text(result)}"
    return result, None


def main():
    module = AnsibleModule(
        argument_spec={
            "method": {"type": "str", "required": True},
            "params": {"type": "raw", "default": {}},
        },
        supports_check_mode=True,
    )
    method = module.params["method"]
    params = module.params["params"]
    if not isinstance(params, (dict, list)):
        module.fail_json(msg="params must be a dict or a list")

    read = is_read(method)
    if not read and isinstance(params, list) and not params:
        # Deleting nothing: the API refuses an empty list.
        module.exit_json(changed=False, result=[])
    if module.check_mode and not read:
        module.exit_json(changed=True, skipped=True, msg=f"{method} is skipped in check mode")

    if module._socket_path is None:
        module.fail_json(msg="Needs the community.zabbix.zabbix httpapi connection")
    result, error = call(Connection(module._socket_path), method, params)
    if error:
        module.fail_json(msg=f"{method} failed: {error}")
    module.exit_json(changed=not read, result=result)


if __name__ == "__main__":
    main()
