# Copyright: (c) 2026, pypb
# Apache License 2.0 (see LICENSE or https://www.apache.org/licenses/LICENSE-2.0)

from __future__ import annotations

import pytest
from ansible.module_utils.connection import ConnectionError
from ansible_collections.pypb.homelab.plugins.modules.zabbix_api import call, is_read


class FakeConnection:
    """Stands in for the community.zabbix httpapi connection."""

    def __init__(self, answer=None, error=None):
        self.answer = answer
        self.error = error
        self.calls = []

    def api_version(self):
        self.calls.append("api_version")
        return "7.0.0"

    def send_request(self, data):
        self.calls.append(data)
        if self.error:
            raise self.error
        return self.answer


@pytest.mark.parametrize(
    ("method", "read"),
    [("host.get", True), ("httptest.get", True), ("host.delete", False), ("host.getsomething", False)],
)
def test_is_read(method, read):
    assert is_read(method) is read


def test_call_returns_the_result():
    connection = FakeConnection(answer=(200, [{"hostid": "1"}]))
    result, error = call(connection, "host.get", {"output": ["hostid"]})
    assert (result, error) == ([{"hostid": "1"}], None)
    # The API version comes first, so that the plugin knows its URL path.
    assert connection.calls[0] == "api_version"
    request = connection.calls[1]
    assert request["method"] == "host.get"
    assert request["params"] == {"output": ["hostid"]}
    assert request["jsonrpc"] == "2.0"


def test_call_passes_a_list_of_params():
    connection = FakeConnection(answer=(200, {"hostids": ["1", "2"]}))
    _result, error = call(connection, "host.delete", ["1", "2"])
    assert error is None
    assert connection.calls[1]["params"] == ["1", "2"]


def test_call_reports_api_errors():
    connection = FakeConnection(error=ConnectionError("REST API returned {'code': -32602}"))
    result, error = call(connection, "host.get", {})
    assert result is None
    assert "-32602" in error


def test_call_reports_http_errors():
    connection = FakeConnection(answer=(401, "Authentication failure"))
    result, error = call(connection, "host.get", {})
    assert result is None
    assert error == "HTTP 401: Authentication failure"
