# pypb.homelab.zabbix_host_config

Registers a host in Zabbix through its API, with the checks of the services it
runs:

- Creates or updates the host, with its groups, templates, interfaces and tags,
  and tags it `managed-by: ansible`.
- Adds a web scenario for each web check and a simple check for each TCP check,
  each with a trigger that fires after a number of failed runs in a row.
- Removes the checks on the host that carry the tag but are no longer listed.
  Checks made by hand, or that come from templates, stay.
- Its `prune_hosts` entry point removes the hosts that carry the tag but are no
  longer in a list of hosts to keep.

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
| `zabbix_host_config_managed_tag` | `{tag: managed-by, value: ansible}` | The tag that marks what Ansible manages. Only hosts and checks with it are ever removed |
| `zabbix_host_config_web_checks` | `[]` | Web checks, see below |
| `zabbix_host_config_tcp_checks` | `[]` | TCP checks, see below |
| `zabbix_host_config_check_interval` | `1m` | How often checks run |
| `zabbix_host_config_check_severity` | `average` | The severity of the checks' triggers |
| `zabbix_host_config_check_failures` | `2` | Failed runs in a row before a check alerts |
| `zabbix_host_config_prune_checks` | `true` | Remove the managed checks that are no longer listed |
| `zabbix_host_config_prune_hosts_keep` | `[]` | For `prune_hosts`: the managed hosts to keep. Must not be empty |
| `zabbix_host_config_prune_hosts_max` | `3` | For `prune_hosts`: the most hosts one run may delete. More fails without deleting any |

A check's `name` must be unique among the host's web checks or TCP checks, and
can't contain `[`, `]`, `,` or `"`, since it ends up in item keys. Renaming a
check replaces it, losing its history.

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
zabbix_host_config_tcp_checks:
  - name: PostgreSQL
    port: 5432
```

```yaml
- name: Register the hosts in Zabbix
  hosts: servers
  gather_facts: false
  tasks:
    - name: Register the host
      ansible.builtin.include_role:
        name: pypb.homelab.zabbix_host_config

    - name: Remove the hosts that have left the group
      ansible.builtin.include_role:
        name: pypb.homelab.zabbix_host_config
        tasks_from: prune_hosts
      vars:
        zabbix_host_config_prune_hosts_keep: "{{ groups['servers'] }}"
      run_once: true
```

The account behind the API token needs write access to the hosts' groups and
read access to the templates.

## License

Apache-2.0
