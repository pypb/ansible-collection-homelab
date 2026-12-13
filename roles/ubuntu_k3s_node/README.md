# pypb.homelab.ubuntu_k3s_node

Prepares an Ubuntu server as a minimal k3s node. It strips the packages and units
that a node doesn't need, and sets up what k3s and its storage need around it:

- Purges packages that conflict with k3s, such as Docker and ufw, and packages a
  node doesn't need, such as snapd, cloud-init and apport. Masks units you list.
- Sets sysctl settings and blacklists unused kernel modules.
- Installs a [containerd AppArmor profile](#containerd-apparmor-profile) that lets
  processes in a container signal each other on Ubuntu 26.04.
- Optionally prepares the node for [Cilium](#cilium): its kernel modules, its
  rp_filter override and the systemd-networkd settings that keep its routes.
- Optionally installs the [NVIDIA driver and Container Toolkit](#nvidia-gpus).
- Installs the NFS client, configures `/etc/nfsmount.conf`, and runs cachefilesd
  with every NFS mount cached in it.
- Writes a `resolv.conf` for k3s to give to pods.
- Adds watchdogs that reboot the node when a mount, such as an iSCSI volume, is missing.
- Stops the k3s pods at shutdown, so that shared file systems such as OCFS2
  unmount cleanly.
- [Starts k3s again](#starting-k3s-again) when it couldn't start because a mount
  or another unit it requires failed at boot.
- On servers, writes the Pod Security Admission configuration and audit policy
  that k3s reads.

It doesn't install, configure or restart k3s. Install k3s with a role such as
[`xanmanning.k3s`](https://github.com/PyratLabs/ansible-role-k3s), and point its
options at the files this role writes. Run this role first: it works on a node
that doesn't have k3s yet, so k3s finds its configuration when it first starts.

## Requirements

- Root access on the target, for example through `become`

## Supported platforms

| Platform | Versions | Tested |
|---|---|---|
| Ubuntu | 24.04 (noble), 26.04 (resolute), including Raspberry Pi | Molecule, without kernel modules, cachefilesd or a reboot |

## Role variables

| Variable | Default | Description |
|---|---|---|
| `ubuntu_k3s_node_server` | `false` | Write the PSA configuration and audit policy for a k3s server |
| `ubuntu_k3s_node_data_dir` | `/var/lib/rancher/k3s` | k3s data directory. The server files go in its `server` subdirectory |
| `ubuntu_k3s_node_packages` | `[nfs-common]` | Packages to install |
| `ubuntu_k3s_node_conflicting_packages` | Docker, `prometheus-node-exporter`, `ufw` | Packages that conflict with k3s, or that the cluster runs itself. Purged |
| `ubuntu_k3s_node_unneeded_packages` | See [Removed packages](#removed-packages) | Packages a node doesn't need. Purged |
| `ubuntu_k3s_node_netplan_file` | `/etc/netplan/00-static-ethernet.yaml` | The host's own netplan file. Where it exists, cloud-init stops writing network configuration. See [cloud-init's network configuration](#cloud-inits-network-configuration) |
| `ubuntu_k3s_node_masked_units` | `[]` | Units to stop and mask, such as `thermald.service` |
| `ubuntu_k3s_node_sysctl` | `{vm.overcommit_memory: 1}` | Settings for `/etc/sysctl.d/95-k8s.conf` |
| `ubuntu_k3s_node_blacklisted_modules` | `btrfs` and the RAID modules | Kernel modules that may not be loaded |
| `ubuntu_k3s_node_containerd_apparmor_profile` | `true` | Install and load containerd's AppArmor profile with the stacked-label rules. See [containerd AppArmor profile](#containerd-apparmor-profile) |
| `ubuntu_k3s_node_cilium` | `false` | Prepare the node for Cilium. See [Cilium](#cilium) |
| `ubuntu_k3s_node_cilium_modules` | See `defaults/main.yml` | Kernel modules to load at boot for Cilium |
| `ubuntu_k3s_node_nvidia` | `false` | Install the NVIDIA driver and Container Toolkit. See [NVIDIA GPUs](#nvidia-gpus) |
| `ubuntu_k3s_node_nvidia_driver_version` | `"580"` | Branch of Ubuntu's server driver |
| `ubuntu_k3s_node_nvidia_kernel_flavour` | `generic` | Kernel flavour of the prebuilt modules |
| `ubuntu_k3s_node_nvidia_driver_packages` | Prebuilt modules, `nvidia-headless-no-dkms` and `nvidia-utils` | Driver packages. Empty installs no driver |
| `ubuntu_k3s_node_nvidia_toolkit_packages` | `[nvidia-container-toolkit]` | Packages from NVIDIA's repository |
| `ubuntu_k3s_node_nvidia_repo_url` | NVIDIA's stable repository | URI of the NVIDIA Container Toolkit repository |
| `ubuntu_k3s_node_nvidia_repo_key_url` | NVIDIA's key | URL of the repository's signing key |
| `ubuntu_k3s_node_nvidia_unattended_upgrades_blacklist` | `[linux-, nvidia-, libnvidia-]` | Packages unattended-upgrades leaves alone. See [NVIDIA GPUs](#nvidia-gpus) |
| `ubuntu_k3s_node_storage_dir` | `/srv/k8s-storage` | Directory for local persistent storage |
| `ubuntu_k3s_node_config_dir` | `/etc/k8s` | Directory for node configuration, such as `resolv.conf` |
| `ubuntu_k3s_node_resolvers` | `[]` | Nameservers for `resolv.conf` in the configuration directory. Not written when empty |
| `ubuntu_k3s_node_nfsmount_conf` | `true` | Write `/etc/nfsmount.conf` with NFS defaults for volumes |
| `ubuntu_k3s_node_cachefilesd` | `true` | Install and run cachefilesd, a local cache for NFS mounts, and turn on `fsc` in `/etc/nfsmount.conf` so that every NFS mount uses it. Mounts already made pick it up when mounted again |
| `ubuntu_k3s_node_cachefilesd_limits` | Run 25%, cull 20%, stop 15%, for blocks and files | Free space on the cache's file system at which cachefilesd stops culling, starts culling and stops caching. Above kubelet's eviction threshold of 10%, since the cache shares the file system with k3s |
| `ubuntu_k3s_node_mount_watchdog_paths` | `[]` | Mount points to check. See [Mount watchdogs](#mount-watchdogs) |
| `ubuntu_k3s_node_stop_pods_at_shutdown` | `true` | Stop the k3s pods at shutdown. See [Stopping pods at shutdown](#stopping-pods-at-shutdown) |
| `ubuntu_k3s_node_retry_k3s_start` | `true` | Start k3s again until it starts. See [Starting k3s again](#starting-k3s-again) |
| `ubuntu_k3s_node_retry_k3s_start_interval` | `30` | Seconds between attempts to start k3s |
| `ubuntu_k3s_node_k3s_service` | `k3s.service` | The k3s unit, which the pods are stopped after and which is started again |
| `ubuntu_k3s_node_k3s_killall` | `/usr/local/bin/k3s-killall.sh` | The script that stops k3s and its pods |
| `ubuntu_k3s_node_psa_defaults` | Enforce `privileged`, audit and warn `baseline` | Pod Security Admission defaults for namespaces without their own labels |
| `ubuntu_k3s_node_psa_exempt_namespaces` | `[kube-system]` | Namespaces that Pod Security Admission doesn't check |

## Example playbook

```yaml
- name: Prepare k3s nodes
  hosts: k3s_cluster
  become: true
  serial: 1
  roles:
    - role: pypb.homelab.ubuntu_k3s_node
      vars:
        ubuntu_k3s_node_server: true
        ubuntu_k3s_node_resolvers:
          - 192.0.2.53
        ubuntu_k3s_node_psa_exempt_namespaces:
          - kube-system
          - metallb-system
```

Then point k3s at the files, for example in its configuration:

```yaml
kube-apiserver-arg:
  - admission-control-config-file=/var/lib/rancher/k3s/server/psa.yaml
  - audit-policy-file=/var/lib/rancher/k3s/server/audit.yaml
  - audit-log-path=/var/lib/rancher/k3s/server/logs/audit.log
resolv-conf: /etc/k8s/resolv.conf
```

## Rolling out

The [`pypb.homelab.ubuntu_k3s_node`](../../playbooks/ubuntu_k3s_node.yml) playbook
runs the role on one node at a time, and stops at the first failure. On servers
that already run k3s, it waits for the node to be Ready before moving on to the
next one. Set `ubuntu_k3s_node_k3s_service` when the k3s unit isn't called
`k3s.service`. With `ubuntu_k3s_node_iscsi` set, it first runs the
[`iscsi_initiator`](../iscsi_initiator/README.md) role, and with
`ubuntu_k3s_node_ocfs2` set, the [`ocfs2`](#ocfs2) role.

With `ubuntu_k3s_node_reboot` set, it also reboots each node through the
[`reboot` entry point](#rebooting), unmounting `ocfs2_mounts` first when
`ubuntu_k3s_node_ocfs2` is set. The
[`pypb.homelab.upgrade`](../../playbooks/upgrade.yml) playbook reboots the same way.

Try it on one node in check mode first, then for real:

```shell
ansible-playbook pypb.homelab.ubuntu_k3s_node --limit node1 --check --diff
ansible-playbook pypb.homelab.ubuntu_k3s_node --limit node1 -e ubuntu_k3s_node_reboot=true
```

The wait uses the host's kernel host name as the node name. Set
`ubuntu_k3s_node_name` if k3s runs with `--node-name`.

## Rebooting

The `reboot` entry point reboots a node so that it leaves the cluster cleanly. When
`ubuntu_k3s_node_k3s_service` is loaded, it stops k3s and its pods with
`ubuntu_k3s_node_k3s_killall`. It then unmounts `ubuntu_k3s_node_reboot_unmount_paths`,
such as OCFS2 file systems, and reboots. If a file system is still busy, the play
fails and the node isn't rebooted. Afterwards, on servers that run k3s, it waits for
the node to be Ready. It doesn't drain nodes, so the pods stop without being moved.
On a host without k3s and without file systems to unmount, it's a plain reboot.
Unlike the main entry point, it also works on Debian.

The `wait` entry point only waits for a server node to be Ready, for up to 5 minutes.

```yaml
- name: Reboot the node
  ansible.builtin.include_role:
    name: pypb.homelab.ubuntu_k3s_node
    tasks_from: reboot.yml
  vars:
    ubuntu_k3s_node_server: true
    ubuntu_k3s_node_reboot_unmount_paths:
      - /srv/shared
```

| Variable | Default | Description |
|---|---|---|
| `ubuntu_k3s_node_reboot_unmount_paths` | `[]` | Mount points to unmount before rebooting |
| `ubuntu_k3s_node_reboot_msg` | `Reboot initiated by Ansible` | Message shown to logged-in users |
| `ubuntu_k3s_node_post_reboot_delay` | `0` | Seconds to wait after the host is back, before checking it |
| `ubuntu_k3s_node_name` | The kernel host name | The node name k3s registers, if k3s runs with `--node-name` |

`ubuntu_k3s_node_server`, `ubuntu_k3s_node_k3s_service` and
`ubuntu_k3s_node_k3s_killall` work as for the main entry point.

## Removed packages

`ubuntu_k3s_node_unneeded_packages` purges `apport`, `byobu`, `cloud-init`,
`landscape-common`, `lxd-installer`, `modemmanager`, `motd-news-config`, `plymouth`,
`pollinate`, `popularity-contest`, `snapd`, `sosreport`, `ubuntu-advantage-tools`,
`ubuntu-pro-client`, `update-notifier-common` and `whoopsie`. Packages that aren't
installed are skipped. Override the list to keep any of them.

- **snapd:** purging it removes every installed snap with its data.
- **cloud-init:** the role fails before purging it if `/etc/netplan/50-cloud-init.yaml`
  exists, because nothing would update that configuration afterwards. Write your
  own netplan file as `ubuntu_k3s_node_netplan_file` first, or keep cloud-init.
- **ubuntu-pro-client:** apt also removes `update-manager-core` with it.
- **Leftovers:** the role doesn't run `apt autoremove`. Dependencies that are no
  longer needed stay until you remove them.

`unattended-upgrades` isn't on the list, so the node keeps installing security
updates.

## cloud-init's network configuration

cloud-init can write `/etc/netplan/50-cloud-init.yaml` again at boot, even after
it was deleted. netplan merges every file in `/etc/netplan`, so on a host that also has
its own file, an interface can end up with a DHCP lease beside its static
addresses.

On hosts that have their own file, `ubuntu_k3s_node_netplan_file`, by default
`/etc/netplan/00-static-ethernet.yaml`, the role:

- writes `network: {config: disabled}` to
  `/etc/cloud/cloud.cfg.d/99-disable-network-config.cfg`, where `/etc/cloud/cloud.cfg.d`
  exists;
- deletes `/etc/netplan/50-cloud-init.yaml`, and when it did, runs `netplan generate`
  and restarts systemd-networkd, which drops the addresses only that file configured.

The host's own file must hold its whole network configuration, since netplan no
longer merges cloud-init's into it. With cloud-init's file gone, the role can also
purge `cloud-init` if it's in `ubuntu_k3s_node_unneeded_packages`. Hosts without
that file are left alone, so cloud-init's file is never the only one deleted. Set
the variable to another file name, or to `""` to leave cloud-init's network
configuration alone everywhere.

## containerd AppArmor profile

Ubuntu 26.04 sets `kernel.apparmor_restrict_unprivileged_unconfined=1`. runc's
change to containerd's `cri-containerd.apparmor.d` profile is then turned into a
stack, and container processes run as `cri-containerd.apparmor.d//&unconfined`.
The profile that containerd generates only lets processes signal and trace peers
named `cri-containerd.apparmor.d`, so processes in the same container can't signal
each other. The kernel logs denials like this one:

```text
apparmor="DENIED" operation="signal" profile="cri-containerd.apparmor.d" comm="postgres"
  requested_mask="send" denied_mask="send" signal=int peer="cri-containerd.apparmor.d//&unconfined"
```

PostgreSQL never finishes starting after a crash, because its startup process
can't ask the checkpointer for the end-of-recovery checkpoint. Other programs
lose signals more quietly.

With `ubuntu_k3s_node_containerd_apparmor_profile: true`, the role writes
`/etc/apparmor.d/cri-containerd.apparmor.d`: containerd 2.2's default profile with
the rules for the stacked peer from
[containerd#14487](https://github.com/containerd/containerd/pull/14487), and loads
it with `apparmor_parser --replace`. Running containers get it right away, without
a restart. containerd only loads its own profile when none of that name is loaded,
and AppArmor loads the file at boot before k3s starts, so the role's profile stays
in use. On Ubuntu 24.04 the extra rules match nothing. The role skips it where
AppArmor isn't enabled.

Because containerd then never loads its own profile, changes to containerd's
template don't reach the node. Turn it off once k3s ships a containerd with the
fix. Setting it to false deletes the file. The loaded profile stays until the next
reboot, when containerd loads its own.

To check that nothing is denied any more:

```shell
journalctl -k --since -10min | grep 'apparmor="DENIED" operation="signal"'
```

## Cilium

With `ubuntu_k3s_node_cilium: true`, the role:

- Loads `ubuntu_k3s_node_cilium_modules` at boot, from `/etc/modules-load.d/cilium.conf`.
  They aren't loaded right away. Reboot, or run `systemctl restart systemd-modules-load`.
  Add `wireguard` for WireGuard encryption.
- Writes `/etc/sysctl.d/99-zzz-override_cilium.conf` from the Cilium documentation.
  It turns rp_filter off for Cilium's interfaces and for `all`, because rp_filter
  can drop packets that Cilium has rewritten. It's applied right away.
- Writes `/etc/systemd/networkd.conf.d/cilium.conf` with `ManageForeignRoutes=no`
  and `ManageForeignRoutingPolicyRules=no`, from the Cilium documentation. Without
  them, systemd-networkd deletes Cilium's routes and routing policy rules whenever
  it starts or reloads, such as when a package upgrade restarts it. The role
  restarts systemd-networkd when the file changes, if it is running.

Set it before switching the CNI to Cilium. With flannel it does no harm. The role
fails if a Cilium module is also in `ubuntu_k3s_node_blacklisted_modules`.

Setting it back to false removes the three files and restarts systemd-networkd.
The sysctl settings already applied stay until the next reboot.

## NVIDIA GPUs

With `ubuntu_k3s_node_nvidia: true`, the role installs:

- Ubuntu's server driver, `ubuntu_k3s_node_nvidia_driver_version`, as prebuilt,
  signed kernel modules, without DKMS or a compiler. The modules follow the
  `ubuntu_k3s_node_nvidia_kernel_flavour` kernel, `generic` by default, which
  `linux-image-virtual` also runs. Set it to, for example, `generic-hwe-24.04` on
  the HWE kernel. Set `ubuntu_k3s_node_nvidia_driver_packages: []` to leave the
  driver alone.
- The NVIDIA Container Toolkit, from NVIDIA's repository, which the role adds as
  `/etc/apt/sources.list.d/nvidia-container-toolkit.sources`. It removes
  `nvidia-container-toolkit.list` from NVIDIA's own instructions, since apt refuses
  the same repository with two signing keys.

The role doesn't configure containerd. When k3s starts and finds
`nvidia-container-runtime`, it adds an `nvidia` runtime to its containerd
configuration. Reboot the node after the first run, so that the driver loads and
k3s restarts. Then check for the runtime:

```shell
nvidia-smi
grep -A3 nvidia /var/lib/rancher/k3s/agent/etc/containerd/config.toml
```

Pods only get the GPU through that runtime. In the cluster, add a `RuntimeClass`
with the handler `nvidia`, and the NVIDIA device plugin, which advertises the
`nvidia.com/gpu` resource. Alternatively, start k3s with `default-runtime: nvidia`
on the node.

### Kernel upgrades

The driver's modules are built for one kernel, so the kernel and the driver have
to be upgraded together. unattended-upgrades can't do that: it doesn't install new
packages, and the driver's packages sometimes need one, such as when Ubuntu moves
a driver branch to a newer one. It then upgrades the kernel, keeps the driver
back, and the node reboots into a kernel without the driver. Pods that ask for
`nvidia.com/gpu` are then refused.

So the role writes `/etc/apt/apt.conf.d/53ubuntu-k3s-node-nvidia`, which keeps
unattended-upgrades away from the packages in
`ubuntu_k3s_node_nvidia_unattended_upgrades_blacklist`: those starting with
`linux-`, `nvidia-` and `libnvidia-`. Other updates still install. The kernel and
driver are upgraded by the [`pypb.homelab.upgrade`](../../playbooks/upgrade.yml)
playbook, which runs `apt-get dist-upgrade` on these nodes and doesn't reboot
when the newest kernel has no `nvidia` module.

Setting it back to false changes nothing that's already installed.

## OCFS2

The [`pypb.homelab.ocfs2`](../ocfs2/README.md) role sets up OCFS2, usually on
iSCSI disks from the [`pypb.homelab.iscsi_initiator`](../iscsi_initiator/README.md)
role. The [`pypb.homelab.ubuntu_k3s_node`](../../playbooks/ubuntu_k3s_node.yml)
playbook runs them before this role when `ubuntu_k3s_node_iscsi` and
`ubuntu_k3s_node_ocfs2` are true, so that the mounts exist before the watchdogs
check them:

```yaml
ubuntu_k3s_node_iscsi: true
iscsi_initiator_targets:
  - target: iqn.2003-01.org.linux-iscsi.nas.x8664:sn.0123456789ab
    portal: 192.0.2.30
ubuntu_k3s_node_ocfs2: true
ocfs2_cluster_name: k3s
ocfs2_nodes:
  - {name: node1, number: 1, ip_address: 192.0.2.11}
  - {name: node2, number: 2, ip_address: 192.0.2.12}
ocfs2_mounts:
  - path: /srv/k8s-storage
    src: UUID=00000000-0000-0000-0000-000000000000
ubuntu_k3s_node_mount_watchdog_paths:
  - /srv/k8s-storage
```

## Mount watchdogs

For each path in `ubuntu_k3s_node_mount_watchdog_paths`, a timer checks every 15
minutes, starting 5 minutes after boot, that the path is a mount point. If it isn't,
the node reboots 2 minutes later. This is for volumes, such as iSCSI ones, that
pods can't run without and that a reboot reliably brings back.

The units are named `iscsi-mount-repair-<path>`. Removing a path from the list
doesn't remove its units.

With `x-systemd.automount`, the automount point counts as mounted even when the
volume behind it isn't.

## Stopping pods at shutdown

k3s leaves its containers running when it stops. At shutdown they keep the file
systems they use busy, so those don't unmount until the containers are killed.
For OCFS2 that's too late: by then the network is down, and the other nodes block
until they declare the node dead. See the clean shutdown note in the
[`ocfs2`](../ocfs2/README.md#things-to-know) role.

With `ubuntu_k3s_node_stop_pods_at_shutdown`, the role installs and starts
`stop-k3s-pods.service`. It does nothing at boot. At shutdown, it runs
`k3s-killall.sh` after k3s stops and before the file systems unmount and the network
goes down. Its name doesn't start with `k3s`, because `k3s-killall.sh` stops the
units with those names. Stopping it by hand also stops the pods.

Turning it off disables and deletes the unit without stopping it. The unit that's
already loaded may still run once, at the next shutdown.

## Starting k3s again

k3s can require units of its own, such as the mounts of its storage, for example
with `Requires=` and `After=` in a drop-in. When one of them fails, systemd logs
`Dependency failed for k3s.service` and leaves k3s stopped. It doesn't try again,
and k3s's `Restart=` doesn't apply, because k3s never ran. An OCFS2 mount at boot
fails like this when another node still holds a connection to this one from before
the reboot, although it mounts a minute later.

With `ubuntu_k3s_node_retry_k3s_start`, the role installs and enables
`retry-k3s-start.service`, wanted by `ubuntu_k3s_node_k3s_service`. It starts
whenever k3s is started, after k3s's start job finishes, and runs `systemctl start`
on k3s every `ubuntu_k3s_node_retry_k3s_start_interval` seconds until it succeeds.
Each attempt also starts the failed units k3s requires again. When k3s is already
running, it exits at once. Its name doesn't start with `k3s`, because
`k3s-killall.sh` stops the units with those names.

The role only enables it, so it doesn't start k3s on a node where k3s is stopped or
not installed yet. While k3s keeps failing to start, the unit keeps trying: stop
`retry-k3s-start.service` to stop it, for example before stopping k3s by hand.
To see the attempts:

```shell
journalctl -b -u retry-k3s-start.service -u k3s.service
```

Turning it off disables and deletes the unit.

## Behaviour

- **Idempotent:** yes.
- **Atomic:** no.
- **Check mode:** yes.
- **Applied right away:** packages, units, sysctl settings, the cachefilesd service
  and its limits, the units that stop the pods at shutdown and start k3s again,
  containerd's AppArmor profile, and the systemd-networkd settings for Cilium.
- **Applied at reboot:** the module blacklist, for which the initramfs is updated,
  the Cilium modules, the NVIDIA driver, and the removal of containerd's AppArmor
  profile.
- **Applied at the next k3s restart:** the PSA configuration and audit policy, and
  the `nvidia` containerd runtime. The role doesn't restart k3s.
- **Replaced files:** `/etc/sysctl.d/95-k8s.conf`, `/etc/modprobe.d/blacklist-unused-storage.conf`,
  `/etc/nfsmount.conf`, `/etc/cachefilesd.conf`, `/etc/apparmor.d/cri-containerd.apparmor.d`, the `resolv.conf` and the server files are replaced in full.
- **Rollback:** none. Purged packages have to be installed again by hand.

## License

Apache-2.0

## Author

pypb
