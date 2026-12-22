# pypb.homelab.nftables

A host firewall with nftables. It writes `/etc/nftables.conf` with an
`inet filter` table, and an `inet nat` table when there are NAT rules, checks it with `nft --check`, loads it, and enables the
nftables service so that it loads at boot.

The input chain accepts:

- loopback traffic, and packets of established connections
- DHCP replies, ICMP, IPv6 echo requests and neighbour discovery
- what `nftables_input_rules` and `nftables_input_extra_rules` accept

It drops everything else, optionally logging it first. Outgoing traffic is
accepted. So is forwarded traffic, unless `nftables_forward_rules` has rules:
then the forward chain accepts packets of established connections and what
those rules accept, and drops the rest.

`nftables_nat_prerouting_rules` and `nftables_nat_postrouting_rules` go in an
`inet nat` table, for port forwards (`dnat`) and masquerading. Without them the
table is removed.

Only the `inet filter` and `inet nat` tables are replaced. Tables of other
tools stay, such as fail2ban's, or those of Kubernetes and its network plugins,
which use `ip nat` rather than `inet nat`.

## Requirements

- ansible-core 2.21 or newer

## Supported platforms

- Debian 13
- Ubuntu 24.04 and 26.04, including on a Raspberry Pi

## Role variables

| Variable | Default | Description |
|---|---|---|
| `nftables_input_rules` | `[]` | Input rules, one nft rule per item |
| `nftables_input_extra_rules` | `[]` | More input rules after those |
| `nftables_input_log_prefix` | `""` | Log dropped input packets with this prefix. Not logged when empty |
| `nftables_forward_rules` | `[]` | Forward rules, one nft rule per item. Empty forwards everything |
| `nftables_nat_prerouting_rules` | `[]` | Rules for the prerouting chain of the `inet nat` table, such as port forwards |
| `nftables_nat_postrouting_rules` | `[]` | Rules for the postrouting chain of the `inet nat` table, such as masquerading |

The two rule lists let a group and a host each add rules without repeating
the other's: for example SSH from the admin network for every server in
`group_vars/all`, and a web server's ports in its `host_vars`.

## Example playbook

```yaml
- name: Configure the firewall
  hosts: servers
  become: true
  roles:
    - role: pypb.homelab.nftables
      vars:
        nftables_input_rules:
          - tcp dport 22 ip saddr { 192.0.2.0/24 } ct state new accept
          - tcp dport 9100 ip saddr { 192.0.2.10 } ct state new accept
        nftables_input_extra_rules:
          - tcp dport { 80, 443 } ct state new accept
        nftables_input_log_prefix: "inet_filter_drop: "
```

### Forwarding a port through a tunnel

A host with a public address passes UDP port 51820 on to 192.0.2.10 at the
other end of its `wg0` tunnel. Masquerading makes the replies come back
through the host, which the far end sees as the source. Forwarding has to be
on, for example with the `wireguard` role's `wireguard_ip_forward: true`.

```yaml
nftables_input_rules:
  - tcp dport 22 ip saddr { 192.0.2.0/24 } ct state new accept
nftables_forward_rules:
  - iifname != "wg0" oifname "wg0" ip daddr 192.0.2.10 udp dport 51820 ct status dnat accept
nftables_nat_prerouting_rules:
  - iifname != "wg0" udp dport 51820 dnat ip to 192.0.2.10
nftables_nat_postrouting_rules:
  - oifname "wg0" ip daddr 192.0.2.10 udp dport 51820 ct status dnat masquerade
```

Forwarded packets don't pass the input chain, so the port needs no input rule.

Make sure the rules accept SSH from where Ansible connects before the first
run, since the next connection would otherwise be dropped.

## Behaviour

- **Idempotent:** yes.
- **Atomic:** yes for the rules. The tables are deleted and created again in one
  nft transaction, so a rule that fails to load leaves the old ones in place.
- **Check mode:** yes.
- **Applied right away:** the rules are loaded when the file changes.
- **Replaced files:** `/etc/nftables.conf`, and with it the `inet filter` and
  `inet nat` tables.
- **Rollback:** none. Earlier versions of the file aren't kept.

## License

Apache-2.0

## Author

pypb
