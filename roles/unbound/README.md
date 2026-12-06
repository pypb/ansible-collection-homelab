# pypb.homelab.unbound

Sets up the Unbound DNS resolver:

- Installs Unbound and `dns-root-data`.
- Writes the addresses it listens on to
  `/etc/unbound/unbound.conf.d/ansible-interfaces.conf`, and the rest of its
  configuration to `/etc/unbound/unbound.conf.d/ansible.conf`: the root trust
  anchor, `remote-control:`, then the clauses in `unbound_config`.
- Writes the files the configuration refers to, such as RPZ zone files, under
  `/etc/unbound`.
- Checks each file with `unbound-checkconf` before writing it, so a broken one
  never replaces the running one, then the whole configuration before Unbound
  loads it.
- Lets Unbound read the TLS key and certificate of `tls-service-key` and
  `tls-service-pem` through AppArmor, where Debian's profile only allows files
  under `/etc/unbound`, and loads the profile again before Unbound restarts.
- Removes the other `.conf` files in `/etc/unbound/unbound.conf.d`, such as the
  distribution's, so that only this role's configuration is read.
- Reloads Unbound after a change, keeping its cache, or restarts it when the
  interfaces change. Starts it at boot.

The configuration is given as clauses of `unbound.conf`, as in Unbound's own
files.

## Requirements

- ansible-core 2.21 or newer

## Supported platforms

- Debian 13
- Ubuntu 24.04 and 26.04

## Role variables

| Variable | Default | Description |
|---|---|---|
| `unbound_packages` | `[unbound, dns-root-data]` | Packages to install |
| `unbound_interfaces` | `[]` | Addresses to listen on, each an address or `address@port`. Empty listens on localhost only |
| `unbound_config` | `{}` | Configuration, as a dict of name and clauses with their headers, written in name order |
| `unbound_files` | `{}` | Files under `/etc/unbound` (`root:unbound`, `0640`), as a dict of relative path and content |
| `unbound_trust_anchor` | `true` | Validate DNSSEC with the root trust anchor in `/var/lib/unbound/root.key`. The role creates it from `dns-root-data` if it's missing, and Unbound keeps it up to date |
| `unbound_control_interface` | `/run/unbound.ctl` | Where `unbound-control` connects. The role reloads Unbound through it |
| `unbound_apparmor_rules` | `[]` | More rules for Unbound's AppArmor profile, such as `/srv/rpz/** r,`. The role already allows the TLS key and certificate in `unbound_config` |
| `unbound_purge_conf_d` | `true` | Remove the other `.conf` files in `/etc/unbound/unbound.conf.d` |

The names in `unbound_config` only order the clauses and label them in the file.
Several entries can each have their own `server:` clause; Unbound merges them.

Unbound reads the TLS key and certificate of `tls-service-key` and
`tls-service-pem` only when it starts, as root, so a key that only root can read
works, and a new certificate needs a restart. Unbound reads the configuration and
the files in `unbound_files` again on a reload, as the `unbound` user.

On Ubuntu, systemd-resolved listens on `127.0.0.53` and `127.0.0.54`, port 53.
Don't give Unbound a wildcard address there, such as `0.0.0.0`, or turn the
stub listener off first.

## Example playbook

A resolver for a local network that forwards to resolvers over TLS, and sends
one zone to an authoritative server on port 5300 of the same host:

```yaml
- name: Set up the resolver
  hosts: resolvers
  become: true
  roles:
    - role: pypb.homelab.unbound
      vars:
        unbound_interfaces:
          - 192.0.2.53
          - 127.0.0.1
        unbound_config:
          server: |
            server:
                access-control: 192.0.2.0/24 allow
                tls-cert-bundle: /etc/ssl/certs/ca-certificates.crt
                domain-insecure: example.org
                private-domain: example.org
          forward: |
            forward-zone:
                name: "."
                forward-tls-upstream: yes
                forward-addr: 9.9.9.9@853#dns.quad9.net
            forward-zone:
                name: "example.org."
                forward-addr: 127.0.0.1@5300
          rpz: |
            server:
                module-config: "respip validator iterator"
            rpz:
                name: rpz.local
                zonefile: /etc/unbound/rpz/rpz.local
        unbound_files:
          rpz/rpz.local: |
            $TTL 300
            @ SOA localhost. hostmaster.example.org. 1 1m 1m 5d 1m
              NS localhost.
            ads.example.com CNAME .
```

The authoritative server for the zone can be on another host, or on another
address of this one, such as PowerDNS set up with `powerdns.pdns`: point the
`forward-addr` or a `stub-zone:` there.

## Behaviour

- **Idempotent:** yes.
- **Atomic:** yes. Each file of configuration is checked before it's written.
- **Check mode:** yes. On a host without Unbound, only the installation is shown.
- **Applied right away:** Unbound reloads when the configuration or a file
  changes, keeping its cache, and restarts when the interfaces change or other
  files are removed from `unbound.conf.d`.
- **Replaced files:** `ansible.conf` and `ansible-interfaces.conf` in
  `/etc/unbound/unbound.conf.d`, the files in `unbound_files`, and
  `/etc/apparmor.d/local/usr.sbin.unbound`. Other `.conf`
  files there are removed unless `unbound_purge_conf_d` is false.
- **Rollback:** none needed, since a broken configuration is never written.

## License

Apache-2.0

## Author

pypb
