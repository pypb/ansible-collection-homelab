# pypb.homelab.zabbix_host_config

Registers a host in Zabbix through its API, with the checks of the services it
runs:

- Creates or updates the host, with its groups, templates, interfaces and tags,
  and tags it `managed-by: ansible`.
- Adds a web scenario for each web check and a simple check for each TCP check,
  each with a trigger that fires after a number of failed runs in a row.
- Adds a certificate check for each https web check and each listed TLS endpoint,
  with a trigger that fires when the certificate is about to expire.

Every task is delegated to `zabbix_host_config_api_host`, an inventory host with
the `community.zabbix.zabbix` httpapi connection. The host being registered isn't
contacted, so the role works for devices Ansible can't log in to.

## Requirements

- ansible-core 2.21 or newer
- `community.zabbix`
- Zabbix 6.4 or newer

## Role variables

| Variable | Default | Description |
|---|---|---|
| `zabbix_host_config_api_host` | | The inventory host that the API calls are delegated to. Required |
| `zabbix_host_config_host_name` | `{{ inventory_hostname }}` | The host's technical name |
| `zabbix_host_config_visible_name` | `{{ inventory_hostname_short }}` | The host's visible name |
| `zabbix_host_config_description` | `""` | The host's description. Left alone when empty |
| `zabbix_host_config_groups` | `[]` | Host groups, which must exist |
| `zabbix_host_config_link_templates` | `[]` | Templates to link. Others are unlinked |
| `zabbix_host_config_interface_dns` | `{{ inventory_hostname }}` | The DNS name of the default agent interface, and the host TCP checks connect to by default |
| `zabbix_host_config_interfaces` | an agent interface on port 10050 | The interfaces, as in `community.zabbix.zabbix_host` |
| `zabbix_host_config_tls_connect` | `4` | How the server connects to the agent: 1 unencrypted, 2 PSK, 4 certificate |
| `zabbix_host_config_tls_accept` | `4` | What the server accepts from the agent, a sum of 1, 2 and 4 |
| `zabbix_host_config_tags` | `[]` | Host tags, each with `tag` and `value` |
| `zabbix_host_config_managed_tag` | `{tag: managed-by, value: ansible}` | The tag that marks what Ansible manages |
| `zabbix_host_config_web_checks` | `[]` | Web checks, see below |
| `zabbix_host_config_tcp_checks` | `[]` | TCP checks, see below |
| `zabbix_host_config_check_interval` | `1m` | How often checks run |
| `zabbix_host_config_check_severity` | `average` | The severity of the checks' triggers |
| `zabbix_host_config_check_failures` | `2` | Failed runs in a row before a check alerts |
| `zabbix_host_config_cert_checks` | `[]` | Certificate checks of other TLS endpoints, see below |
| `zabbix_host_config_cert_check_interval` | `1h` | How often certificate checks run |
| `zabbix_host_config_cert_expiry_warning` | `14d` | How long before a certificate expires its check alerts |
| `zabbix_host_config_cert_agent_ip` | `127.0.0.1` | The Zabbix agent 2 that fetches certificates |
| `zabbix_host_config_cert_agent_port` | `10050` | That agent's port |

A check's `name` must be unique among the host's web checks or TCP checks, and
can't contain `[`, `]`, `,` or `"`, since it ends up in item keys.

The role never removes anything. When a check is dropped from the list or
renamed, or a host leaves the inventory, delete the old one in Zabbix. Hosts,
web scenarios, items and triggers created by the role are tagged
`managed-by: ansible`, which makes them easy to find.

A web check is a web scenario with one step, run by the Zabbix server. Besides
`name` and `url`, it takes `status_codes` (default `[200]`), `required`, text the
page must contain, `follow_redirects` (default true), `verify_peer` and
`verify_host` (default true), `timeout` (default `15s`), `headers`, a list of
`name` and `value`, and `attempts` (default 1). Its trigger is called
`Web check <name> failed`.

A TCP check is a simple check, `net.tcp.service`, run by the Zabbix server. Besides
`name` and `port`, it takes `host`, which defaults to
`zabbix_host_config_interface_dns`. Its trigger is called `TCP check <name> failed`.

Both also take `interval`, `failures` and `severity`, overriding the defaults
above.

A certificate check is an item, `web.certificate.get[<host>,<port>]`, holding
when the certificate expires, and a trigger, `Certificate <host>:<port> expires
soon`, that fires when that's less than `zabbix_host_config_cert_expiry_warning`
away, or past. Every https web check gets one for its URL's host and port, with
the web check's `severity`, unless it sets `cert_check: false`; it can set
`cert_expiry_warning` too. For other TLS endpoints, such as an API on its own
port, list them in `zabbix_host_config_cert_checks`, each with `host` (default
`zabbix_host_config_interface_dns`), `port` (default 443), and optionally
`expiry_warning`, `interval` and `severity`. There's one check per host and
port: when several web checks share one, the first sets it, and a listed
endpoint replaces it. Give short-lived certificates an
`expiry_warning` below their lifetime, such as `12h` for a day-long one.

The web scenarios only fail once a certificate has expired, and only for
https; the certificate checks warn ahead, for any TLS port.

The certificates are fetched by a Zabbix agent 2, which returns them even when
they're expired or not trusted. By default that's the agent on the Zabbix server,
at `127.0.0.1`: the role adds an agent interface with
`zabbix_host_config_cert_agent_ip` to hosts with certificate checks, the main one
if the host has no other agent interface. The server connects to it the way the
host's `zabbix_host_config_tls_connect` says, so that has to match what the agent
accepts, even on a host that's otherwise only watched over SNMP.

## Example

```yaml
# group_vars/all/zabbix.yml
zabbix_host_config_api_host: zabbix-api.example.com

# host_vars/zabbix-api.example.com/zabbix.yml
ansible_connection: httpapi
ansible_network_os: community.zabbix.zabbix
ansible_host: zabbix.example.com
ansible_httpapi_port: 443
ansible_httpapi_use_ssl: true
ansible_zabbix_url_path: ""
ansible_zabbix_auth_key: "{{ vault_zabbix_auth_key }}"

# host_vars/web1.example.com/zabbix.yml
zabbix_host_config_groups:
  - Linux servers
zabbix_host_config_link_templates:
  - Linux by Zabbix agent
zabbix_host_config_web_checks:
  - name: Wiki
    url: https://wiki.example.com/
  - name: Wiki health
    url: https://wiki.example.com/healthz
    required: ok
    severity: high
    cert_check: false
zabbix_host_config_tcp_checks:
  - name: PostgreSQL
    port: 5432
zabbix_host_config_cert_checks:
  - port: 8443
    expiry_warning: 12h
```

```yaml
- name: Register the hosts in Zabbix
  hosts: servers
  gather_facts: false
  tasks:
    - name: Register the host
      ansible.builtin.include_role:
        name: pypb.homelab.zabbix_host_config
```

The account behind the API token needs write access to the hosts' groups and
read access to the templates.

## License

Apache-2.0
