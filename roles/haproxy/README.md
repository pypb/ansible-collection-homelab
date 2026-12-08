# pypb.homelab.haproxy

Sets up HAProxy:

- Installs HAProxy and writes `/etc/haproxy/haproxy.cfg`: the global section,
  any crt-store sections, the defaults section, then the frontends, backends
  and listen sections.
- Writes the files the sections refer to, such as a `ca-file` or a map, to
  `/etc/haproxy`.
- Checks the configuration with `haproxy -c` before writing it, so a broken one
  never replaces the running one.
- Reloads HAProxy after a change, which keeps established connections, and
  starts it at boot.

Each section is given as its lines, as in HAProxy's own configuration.

## Requirements

- ansible-core 2.21 or newer

## Supported platforms

- Debian 13
- Ubuntu 24.04 and 26.04

## Role variables

| Variable | Default | Description |
|---|---|---|
| `haproxy_global` | Logging to stdout, and an admin stats socket | Lines of the global section, after the distribution's `chroot`, `user`, `group` and `daemon` |
| `haproxy_crt_stores` | `{}` | crt-store sections, as a dict of name and lines. See [Certificates with a separate key](#certificates-with-a-separate-key) |
| `haproxy_defaults` | HTTP mode, with the distribution's timeouts and error files | Lines of the defaults section |
| `haproxy_frontends` | `{}` | Frontends, as a dict of name and lines |
| `haproxy_backends` | `{}` | Backends, as a dict of name and lines |
| `haproxy_listens` | `{}` | Listen sections, as a dict of name and lines |
| `haproxy_files` | `{}` | Files in `/etc/haproxy` (`root:root`, `0640`), as a dict of file name and content |

Replacing `haproxy_global` drops the default logging and stats socket. Keep
`expose-fd listeners` on the stats socket, so that reloads keep the listening
sockets. Section names must be unique across frontends, backends and listen
sections.

`haproxy_files` is for what a section reads from a file, such as the client
certificates in `ca-file`. The names have no directories, and `haproxy.cfg`
isn't allowed. When a file changes and the configuration doesn't, the
configuration is checked again before HAProxy reloads. Removing an entry leaves
its file behind; remove the section's reference to it as well.

## Certificates with a separate key

`bind ... ssl crt <file>` finds the key only in that file, or in `<file>.key`
next to it. A certificate whose key is elsewhere, such as one with the chain in
`/etc/ssl/certs` and the key in `/etc/ssl/private`, is loaded in a crt-store
section instead, which takes both paths. The bind then names it as
`@<store>/<alias>`. crt-store needs HAProxy 3.0 or newer: Debian 13 and
Ubuntu 26.04, not Ubuntu 24.04.

```yaml
haproxy_crt_stores:
  host: |
    load crt /etc/ssl/certs/host.example.com.fullchain.pem key /etc/ssl/private/host.example.com.key alias api
haproxy_frontends:
  api_https: |
    bind :8443 ssl crt @host/api
    default_backend api
```

HAProxy reads certificates when it starts or reloads, so reload it when one is
renewed, for example from the renewing tool's hook.

## Example playbook

```yaml
- name: Pass HTTPS through to the ingress, by SNI
  hosts: load_balancers
  become: true
  roles:
    - role: pypb.homelab.haproxy
      vars:
        haproxy_defaults: |
          mode tcp
          log global
          timeout connect 5s
          timeout client 30s
          timeout server 30s
        haproxy_frontends:
          https: |
            bind :443
            tcp-request inspect-delay 2s
            tcp-request content accept if { req_ssl_hello_type 1 }
            use_backend ingress if { req_ssl_sni -m end .example.org }
            default_backend deny
        haproxy_backends:
          ingress: |
            server ingress 192.0.2.10:443 check send-proxy-v2
          deny: |
            tcp-request content reject
```

## Behaviour

- **Idempotent:** yes.
- **Atomic:** yes. The configuration is checked before it's written.
- **Check mode:** yes. The configuration isn't checked with `haproxy -c`.
- **Applied right away:** HAProxy reloads when the configuration or a file
  changes.
- **Replaced files:** `/etc/haproxy/haproxy.cfg`, and the files in
  `haproxy_files`.
- **Rollback:** none needed, since a broken configuration is never written.

## License

Apache-2.0

## Author

pypb
