==========================
pypb.homelab Release Notes
==========================

.. contents:: Topics

v0.27.0
=======

Minor Changes
-------------

- server_baseline - add ``server_baseline_purge_dependents``, packages that may go with a purge because they depend on a package it removes, without being purged on their own. It holds ``bsd-mailx`` by default.
- smtp_client - add ``smtp_client_extra_packages``, more packages to install in the same apt transaction as msmtp, such as ``bsd-mailx`` for a ``mail`` command. Packages that need an MTA get msmtp-mta rather than the distribution's default MTA, so a host that minimizes with ``server_baseline`` can have its MTA purged first and a mail command installed afterwards.

Bugfixes
--------

- server_baseline - install console-setup with ``server_baseline_keyboard_layout`` on hosts that aren't containers. It provides ``keyboard-setup.service``, which the role restarts to load the keymap. Debian's cloud images don't have it, so the handler failed there.
- server_baseline - no longer purge ``bsd-mailx`` with ``server_baseline_minimize`` on Debian, as 0.26.1 did. It goes with exim4 through ``server_baseline_purge_dependents`` instead, and stays on a host where another MTA is installed, so a role that installs it with that MTA doesn't fight the purge on every run.

v0.26.1
=======

Bugfixes
--------

- server_baseline - purge bsd-mailx with ``server_baseline_minimize`` on Debian. Debian's standard system utilities install it with exim4, and it depends on an MTA, so purging exim4 would remove it as well, and the role stopped before purging anything.

v0.26.0
=======

Minor Changes
-------------

- nftables - ``nftables_forward_rules`` filters forwarded traffic, dropping what the rules don't accept. Without them everything is still forwarded.
- nftables - ``nftables_nat_prerouting_rules`` and ``nftables_nat_postrouting_rules`` add an ``inet nat`` table, for port forwards and masquerading. The role removes the table when both are empty.

v0.25.0
=======

Minor Changes
-------------

- server_baseline - new ``server_baseline_netplan_file``, by default ``/etc/netplan/00-static-ethernet.yaml``. Where it exists, cloud-init stops writing network configuration and ``/etc/netplan/50-cloud-init.yaml`` is deleted, as ``ubuntu_k3s_node`` already does on k3s nodes. With ``systemd-resolved`` and nameservers, the interfaces in it that have nameservers get ``server_baseline_nameservers`` and the search domains, since systemd-resolved keeps asking an interface's own nameservers despite ``~.``. systemd-networkd restarts once where anything changes. Set the variable to ``""`` to keep the old behaviour.

v0.24.2
=======

Bugfixes
--------

- server_baseline - purging the kernel tools no longer fails on hosts with another kernel flavour, such as a Raspberry Pi: the guarded purge also lets ``linux-raspi-tools-*`` and the other flavours' tools packages go with ``linux-tools-common``.

v0.24.1
=======

Bugfixes
--------

- server_baseline - autoremove now runs when ``cache_valid_time`` or ``update_cache`` is set for ``ansible.builtin.apt`` with ``module_defaults``, as ``pypb.homelab.site`` does. The apt module returned after its cache check without autoremoving, so packages that purged ones had pulled in stayed.

v0.24.0
=======

Minor Changes
-------------

- server_baseline - ``open-iscsi`` is kept on hosts with iSCSI targets in ``/etc/iscsi/nodes``, discovery records in ``/etc/iscsi/send_targets`` or sessions in ``/sys/class/iscsi_session``.
- server_baseline - ``server_baseline_guest_agent`` (default true) installs ``qemu-guest-agent`` on KVM and ``open-vm-tools`` on VMware virtual machines. With ``server_baseline_minimize``, the other one is purged, and on physical hosts both.
- server_baseline - ``server_baseline_keep_packages`` lists packages that the role never purges. They and the packages in ``server_baseline_packages`` are marked as manually installed, so that autoremove keeps them.
- server_baseline - ``server_baseline_minimize`` (default false) brings a server or cloud image install of Ubuntu 24.04 or 26.04 close to a minimal install, by purging ``server_baseline_minimize_packages``, on Ubuntu ``server_baseline_minimize_ubuntu_packages``, on Debian ``server_baseline_minimize_debian_packages`` and, on virtual machines and containers, ``server_baseline_minimize_vm_packages``. ``ubuntu-release-upgrader-core`` is on the Ubuntu list: install it again for a release upgrade.
- server_baseline - ``server_baseline_ubuntu_minimal`` (default true) installs ``ubuntu-minimal`` on Ubuntu, without its recommended packages. What it depends on is never purged.
- server_baseline - ``server_baseline_ubuntu_pro`` (default false) turns off the Ubuntu Pro client's daemon, timers, apt hooks, apt news and message of the day scripts on hosts that aren't attached to Ubuntu Pro, by masking its units and diverting its files. Set it to true, or attach the host, to get them back.
- server_baseline - before the metapackages ``ubuntu-server``, ``ubuntu-server-minimal`` and ``ubuntu-standard`` are purged, the packages they depend on or recommend are marked as manually installed.

Breaking Changes / Porting Guide
--------------------------------

- server_baseline - ``server_baseline_snapd`` (default true) installs snapd on Ubuntu. Set it to false to purge it, with every snap.
- server_baseline - ``server_baseline_ubuntu_purged_packages`` and ``server_baseline_vm_purged_packages`` are replaced by ``server_baseline_minimize_ubuntu_packages`` and ``server_baseline_minimize_vm_packages``, which are only purged with the new ``server_baseline_minimize`` (default false). By default the role no longer purges Landscape, snapd, ufw, fwupd and the other packages those lists held. Set ``server_baseline_minimize: true`` to purge them again, along with many more.
- server_baseline - every purge is simulated first, and fails without purging anything if another package would go with the listed ones. A package in ``server_baseline_packages`` is no longer refused when it's also on a purge list: installing wins.
- server_baseline - the kernel tracing tools moved from ``server_baseline_virtual_kernel_purged_packages`` to ``server_baseline_minimize_ubuntu_packages``.

v0.23.0
=======

Breaking Changes / Porting Guide
--------------------------------

- server_baseline - the new ``server_baseline_docs`` is ``false`` by default, and purges the packages in ``server_baseline_docs_packages`` (``info``, ``man-db`` and ``manpages``), with the packages that depend on them, such as ``manpages-dev``. Set it to ``true`` to install them instead, and keep ``man`` and ``info`` on a host.

v0.22.1
=======

Bugfixes
--------

- swap - the encrypted swap is ``nofail`` in ``/etc/crypttab`` and ``/etc/fstab``, with ``x-systemd.device-timeout=30s``, so that a missing or slow swap device no longer holds up the boot indefinitely. Existing lines are updated.

v0.22.0
=======

Minor Changes
-------------

- server_baseline - ``server_baseline_keyboard_layout`` and ``server_baseline_keyboard_variant`` set the console keyboard layout in ``/etc/default/keyboard``, such as ``se``, and apply it right away by restarting ``keyboard-setup.service``. Not managed when the layout is empty.

v0.21.0
=======

Minor Changes
-------------

- server_baseline - ``server_baseline_virtual_kernel`` also purges ``server_baseline_virtual_kernel_purged_packages``, by default ``linux-firmware`` and the tracing tools (``ubuntu-kernel-accessories``, ``linux-tools-common``, ``linux-perf``), and does so on hosts that run ``linux-image-virtual`` already, such as ones upgraded from an earlier release.

v0.20.0
=======

Minor Changes
-------------

- server_baseline - ``server_baseline_virtual_kernel: true`` replaces the generic kernel metapackages with ``linux-image-virtual`` on virtual machines with Ubuntu 26.04 or later, dropping the firmware, the microcode and the headers. Containers, other releases and kernels, and hosts with HWE kernels, DKMS or prebuilt NVIDIA modules are skipped, and nothing is purged if a simulated purge would remove any other package.

v0.19.0
=======

Minor Changes
-------------

- server_baseline - ``server_baseline_dns_resolver: systemd-resolved`` sets up systemd-resolved with the nameservers and search domains, and links ``/etc/resolv.conf`` to its stub resolver, undoing a static resolv.conf. ``server_baseline_resolved`` adds other settings, such as ``Cache``. The default, ``static``, writes resolv.conf as before.

v0.18.0
=======

Minor Changes
-------------

- ubuntu_k3s_node - add ``ubuntu_k3s_node_netplan_file``, the host's own netplan file, by default ``/etc/netplan/00-static-ethernet.yaml``. On hosts where it exists, the role stops cloud-init from writing network configuration, deletes ``/etc/netplan/50-cloud-init.yaml``, and regenerates the netplan configuration and restarts systemd-networkd, so that cloud-init no longer adds a DHCP lease beside the host's own addresses.

v0.17.0
=======

Minor Changes
-------------

- zabbix_host_config - certificate checks. Every https web check now also gets an item with its certificate's expiry and a trigger that fires ``zabbix_host_config_cert_expiry_warning`` (default ``14d``) before it, and ``zabbix_host_config_cert_checks`` adds them for other TLS endpoints. A Zabbix agent 2, by default the one on the Zabbix server, fetches the certificates, through an agent interface the role adds to the host.

v0.16.1
=======

Bugfixes
--------

- server_baseline, ubuntu_k3s_node - when they purge ``update-notifier-common``, they install its APT hook that marks each successful update in ``/var/lib/apt/periodic/update-success-stamp``. The apt module times ``cache_valid_time`` from that stamp, which stayed as it was when the package was purged, so every apt task with ``cache_valid_time`` refreshed the package lists.

v0.16.0
=======

Minor Changes
-------------

- site - every phase sets ``cache_valid_time`` for ``ansible.builtin.apt`` in ``module_defaults``, from the new ``site_apt_cache_valid_time`` (default 3600, as in the collection's roles), so roles from elsewhere that refresh the package lists on every run, such as ``community.zabbix.zabbix_agent``, refresh them only when they're stale.

v0.15.1
=======

Bugfixes
--------

- zabbix_host_config - web checks without ``required`` text now send GET, not HEAD. Apps that refuse HEAD, such as Home Assistant and Navidrome, answered 405 and the check failed.

v0.15.0
=======

Minor Changes
-------------

- site - registers hosts in Zabbix with the ``zabbix_host_config`` role, which also tags them ``managed-by: ansible``.
- zabbix_host_config - new role that registers a host in Zabbix through its API, with web and TCP checks of its services, and tags what it creates ``managed-by: ansible``.

v0.14.0
=======

Minor Changes
-------------

- server_baseline - write ``RESUME=none`` to ``/etc/initramfs-tools/conf.d/resume`` by default and update the initramfs, so that the initramfs doesn't look for a swap device to resume from, such as the swap role's encrypted swap. Set ``server_baseline_initramfs_resume`` to a device for a host that hibernates, or to an empty string to leave the file alone.

v0.13.0
=======

Minor Changes
-------------

- swap - install ``linux-modules-extra`` on Ubuntu when the running kernel or the newest installed one has no ``zram`` module, instead of failing. The newest kernel, which the next boot uses, is now checked too.

v0.12.0
=======

Bugfixes
--------

- upgrade - reboot a host when one of ``upgrade_kernel_modules`` isn't loaded, and fail when it still isn't after the reboot. A driver installed for the running kernel, such as one that had been kept back, asks for no reboot, so the playbook passed while the node had no driver.

v0.11.0
=======

Minor Changes
-------------

- ubuntu_k3s_node - with ``ubuntu_k3s_node_nvidia``, keep unattended-upgrades away from the kernel and NVIDIA driver packages, listed in ``ubuntu_k3s_node_nvidia_unattended_upgrades_blacklist``. It upgraded the kernel while keeping back a driver whose new branch needed a new package, and the node rebooted into a kernel without the driver.
- upgrade - add ``upgrade_kernel_modules``, ``[nvidia]`` on nodes with ``ubuntu_k3s_node_nvidia``. A host whose newest kernel lacks one of them fails instead of rebooting.
- upgrade - add ``upgrade_mode``, ``dist`` on nodes with ``ubuntu_k3s_node_nvidia`` and ``safe`` elsewhere, so that a new NVIDIA driver branch is installed with the kernel.

v0.10.0
=======

Minor Changes
-------------

- ubuntu_k3s_node - add ``retry-k3s-start.service``, wanted by k3s and on by default with ``ubuntu_k3s_node_retry_k3s_start``, which starts k3s again every 30 seconds until it starts. systemd doesn't start k3s, and doesn't try again, when a unit that k3s requires fails, such as an OCFS2 mount at boot.

v0.9.0
======

Minor Changes
-------------

- ubuntu_k3s_node - with ``ubuntu_k3s_node_cilium``, write ``/etc/systemd/networkd.conf.d/cilium.conf`` with ``ManageForeignRoutes=no`` and ``ManageForeignRoutingPolicyRules=no``, as the Cilium documentation asks, so that systemd-networkd no longer deletes Cilium's routes and routing policy rules when it starts or reloads.

v0.8.0
======

Minor Changes
-------------

- haproxy - add ``haproxy_crt_stores`` for crt-store sections, which load a certificate with its key in a separate file (HAProxy 3.0 or newer).

v0.7.1
======

Bugfixes
--------

- acme_certificates - add and remove the DNS-01 challenge records one host at a time (``throttle: 1``), since some DNS servers, such as PowerDNS with the sqlite3 backend, fail when several updates arrive at once.

v0.7.0
======

Minor Changes
-------------

- step_ca - ``step_ca_init`` creates a new CA, a root and an intermediate, when the host has none, with the keys encrypted with ``step_ca_password``, and with ``step_ca_password_credential`` the credential too. Off by default.
- step_ca - ``step_ca_root_cert`` and ``step_ca_intermediate_cert`` are optional: empty leaves the files on the host as they are.
- step_ca - build ``ca.json`` from ``step_ca_dns_names``, ``step_ca_address``, ``step_ca_provisioners`` and ``step_ca_db_type``, with ``step_ca_config`` merged over them, so that it's no longer required. ``defaults.json`` gets ``ca-url`` and ``fingerprint`` unless ``step_ca_defaults`` sets them.

Bugfixes
--------

- step_ca - install all the TPM libraries that systemd-creds loads (``libtss2-esys``, which brings ``libtss2-mu``, and ``libtss2-rc``), not only ``libtss2-rc``. On a host without one of them, creating or decrypting the credential failed with "Failed to create TPM2 context: Operation not supported".
- step_ca - remove ``/etc/apt/sources.list.d/smallstep.list`` and ``/etc/apt/trusted.gpg.d/smallstep.asc``, as Smallstep's earlier installation instructions added them. With them, apt failed with "Conflicting values set for option Signed-By" once the role added the repository.
- ubuntu_k3s_node - install ``python3-debian`` and ``ca-certificates`` before adding the NVIDIA Container Toolkit repository, which needs them, so that the role works on hosts without ``server_baseline``.

v0.6.0
======

Minor Changes
-------------

- server_baseline - purge friendly-recovery, lxd-installer, multipath-tools, os-prober, plymouth, plymouth-theme-ubuntu-text, pollinate, sosreport, ufw and usbmuxd on Ubuntu by default, and thermald on virtual machines and containers. Take multipath-tools out of server_baseline_ubuntu_purged_packages on hosts that use multipathing, such as with iscsi_initiator_multipathd.
- site - step-ca is set up in the services phase, where site_step_ca is true.
- step_ca - new role that sets up Smallstep step-ca from Smallstep's apt repository, run by systemd as the step account with its files in /etc/step-ca, as in Smallstep's production guide. It writes ca.json and defaults.json from dicts, with the paths of its own files filled in, and the root and intermediate certificates, checked to chain. The intermediate key and the password are optional, and the password can come from a systemd credential encrypted with the host's TPM instead of a file.

Breaking Changes / Porting Guide
--------------------------------

- server_baseline - purges snapd on Ubuntu by default, which removes every installed snap. Take snapd out of server_baseline_ubuntu_purged_packages on hosts that use snaps.

v0.5.0
======

Minor Changes
-------------

- unbound - unbound_apparmor_rules adds more rules to Unbound's AppArmor profile.

Bugfixes
--------

- unbound - Unbound failed to start with a TLS key outside /etc/unbound, such as one in /etc/ssl/private, because Debian's AppArmor profile only lets it read files there. The role now allows the files of tls-service-key and tls-service-pem in /etc/apparmor.d/local/usr.sbin.unbound and loads the profile again before Unbound restarts.

v0.4.0
======

Minor Changes
-------------

- dns - new playbook that sets up authoritative DNS with powerdns.pdns, the PowerDNS project's role, which also creates a sqlite3 database with its schema, then resolvers with unbound, on the same hosts or on others.
- site - PowerDNS and Unbound are set up at the start of the services phase, where site_powerdns and site_unbound are true. powerdns.pdns is added to requirements.yml.
- unbound - new role that sets up the Unbound DNS resolver. It writes the interfaces and the configuration to unbound.conf.d, checked with unbound-checkconf before they're written, and the files the configuration refers to, such as RPZ zone files. Unbound reloads keeping its cache, or restarts when the interfaces change. The other files in unbound.conf.d are removed unless unbound_purge_conf_d is false.

v0.3.2
======

Bugfixes
--------

- ubuntu_k3s_node - install and load containerd's default AppArmor profile with rules for the stacked ``cri-containerd.apparmor.d//&unconfined`` label that Ubuntu 26.04 gives container processes. Without them, processes in a container can't signal each other, and PostgreSQL never finishes starting after a crash. Set ``ubuntu_k3s_node_containerd_apparmor_profile=false`` to leave containerd's own profile in place.

v0.3.1
======

Bugfixes
--------

- upgrade playbook - the newest kernel is found among the kernels with both an image in /boot and modules, sorted with sort -V. It failed on a host whose /lib/modules held a directory whose name doesn't parse as a version, and could count modules left over from a removed kernel.

v0.3.0
======

Release Summary
---------------

New roles for k3s nodes and their storage, server baseline and hardening, networking, HAProxy, certificates, Traefik and RouterOS, the site, k3s_cluster, upgrade and routeros playbooks, and the RouterOS filters.

Minor Changes
-------------

- The collection now depends on ansible.posix 2.0.0 or newer.
- The collection now depends on community.crypto 3.1.1 or newer and community.general 9.0.0 or newer.
- acme_certificates - new role that trusts private CAs, and requests certificates from an ACME server with the DNS-01 challenge and dynamic DNS updates. Certificates can be written to any path and installed in a Unifi Network controller keystore, and commands can run when they change.
- chrony - new role that keeps the clock in sync with chrony and purges the other time daemons. It writes NTP servers, pools and other settings to chrony's drop-in directories, checked with chronyd -p, and turns the distribution's sources off while it has its own. A chrony.conf that doesn't read the drop-in directories is replaced by the distribution's.
- docker_traefik - containers of the project's services that aren't in the Compose file any more are removed.
- docker_traefik - log files in the logs volume are rotated by the host's logrotate, and Traefik gets USR1 to reopen them. Set docker_traefik_logrotate to false to leave this out, and change the directives with docker_traefik_logrotate_options.
- docker_traefik - new role that runs Traefik with Docker Compose. It writes the static configuration, restarting Traefik when it changes, and files of dynamic configuration, which Traefik reloads by itself, removing files that aren't listed. Secret environment variables go to a .env that only root can read.
- fail2ban - new role that installs fail2ban and writes its settings, jails and action settings to .local files, checked with fail2ban-client --test before reloading. By default the sshd jail reads the journal and bans through nftables.
- haproxy - add haproxy_files, files in /etc/haproxy that sections refer to, such as a ca-file of client certificates. They're written before the configuration is checked, and a change to one alone is checked before HAProxy reloads.
- haproxy - new role that installs HAProxy and writes its global and defaults sections, frontends, backends and listen sections. The configuration is checked with haproxy -c before it's written, and HAProxy reloads after a change.
- haproxy_geoip - new role that writes lists of countries' IP prefixes, for src -f in HAProxy ACLs, from DB-IP's IP to Country Lite. A systemd timer downloads each new month, keeps a country's last good prefixes when a download fails or looks broken, and reloads HAProxy when a list changes. A new host can start from seeds on the controller, and a country without one is downloaded while the role runs. It only writes the lists when haproxy_geoip_enabled is true; false, the default, removes them with the script and its timer, and fails while HAProxy's variables still refer to them.
- iscsi_initiator - new role that sets up open-iscsi and logs in to targets now and at boot. It discovers only targets without a node record, applies the iscsid node settings to their records, optionally sets a disk timeout for chosen SCSI vendors, and runs or disables multipathd.
- k3s_cluster - new playbook that sets up one k3s cluster - the ubuntu_k3s_node playbook, k3s with the xanmanning.k3s role, and restic_k8up_users on the first node - with a tag per step.
- lego - new role for certificates from Let's Encrypt, or another ACME server, with lego and DNS-01, including wildcards. A systemd timer renews them and runs each certificate's hooks when it changes. New and changed certificates are issued while the role runs.
- nftables - new role for a host firewall. It writes an inet filter table whose input chain drops what its rules don't accept, checks it with nft --check and loads it, leaving the tables of other tools alone.
- ocfs2 - new role that sets up the OCFS2 cluster file system with the o2cb cluster stack. It installs the kernel module when a kernel lacks it, writes the cluster configuration, sets the sysctl settings that make a fenced node reboot, and mounts the file systems after the cluster stack.
- restic_k8up_users - new role that gives the k8up backup Schedules of a cluster their own rest-server logins. A Schedule whose credential Secret is missing, or holds another username, gets a new password through restic_server_users and its Secret is written. Users with a prefix and no Schedule are reported.
- routeros - new playbook that runs the routeros_config role on the routeros group, one device at a time.
- routeros_config - new role that configures MikroTik RouterOS devices through the API, in numbered steps merged from every routeros_config_steps_* variable, so that any number of group and host files can add to the same step without replacing each other. The steps are checked before anything is applied, and operations on the same path in a step are joined into one api_modify call. Switch ports are described once, with their comment, PoE, bridge, PVID and tagged VLANs. It also manages SSH keys by fingerprint, saves /export on the controller before a change and an encrypted backup on the device after one.
- routeros_config_plan, routeros_config_ports and routeros_ssh_fingerprint - new filters used by the routeros_config role.
- server_baseline - new role for the basic configuration of a Debian or Ubuntu server. It installs and purges packages, optionally points Ubuntu at an archive mirror, sets the host's domain name in /etc/hosts and /etc/mailname, and can write a static, immutable resolv.conf. It sets sysctl settings, the time zone, the sudo password timeout, vim's mouse, /tmp as tmpfs and Ubuntu's motd-news, sets journald settings and can purge rsyslog and its log files, masks systemd units, sets login.defs and coredump settings and the modes of files, writes the message of the day and login banners, and sets the kernel consoles and the GRUB menu, or the consoles on a Raspberry Pi's kernel command line.
- server_hardening - new role that hardens a Debian or Ubuntu server beyond server_baseline. It installs AppArmor, debsums and passwdqc, purges network services, auditing tools and crash reporting, purges wifi and bluetooth and turns the radios off on a Raspberry Pi, writes sysctl settings, blocks kernel modules, stops and masks services such as rpcbind, limits core dumps, closes idle login shells, sets how often debsums runs, and deletes given files.
- site - HAProxy's country lists are set up in the services phase, before HAProxy, where site_haproxy_geoip is true.
- site - Traefik is set up in the services phase, after Docker, where site_docker_traefik is true.
- site - lego is set up in the services phase, before HAProxy, where site_lego is true.
- site - new playbook that configures servers in phases, access, base, firewall, services, monitoring and backup, with a tag for each phase and each role. A role runs on a host only where its site_<role> variable is true. The roles and collections it uses from outside this collection are listed in requirements.yml.
- swap - new role that sets up swap in compressed RAM with systemd-zram-generator, and optionally swap in a file on disk, encrypted with a new random key at every boot through crypttab and fstab. It turns off and deletes other swap files, removes fstab lines for zram devices, writes sysctl settings for swap, and turns each kind of swap off again when it's disabled.
- ubuntu_k3s_node - new playbook that runs the ubuntu_k3s_node role, and before it the iscsi_initiator and ocfs2 roles when ubuntu_k3s_node_iscsi and ubuntu_k3s_node_ocfs2 are true, on one node at a time. It optionally reboots each node after stopping k3s and its pods and unmounting OCFS2, and waits for servers that already run k3s to be Ready before moving on.
- ubuntu_k3s_node - new reboot entry point that stops k3s and its pods, unmounts the listed file systems, reboots and waits for servers to be Ready, and a wait entry point that only waits. The ubuntu_k3s_node playbook uses them.
- ubuntu_k3s_node - new role that strips Ubuntu down to a minimal k3s node. It purges unneeded and conflicting packages, masks units, sets sysctl settings, blacklists kernel modules, and optionally loads Cilium's kernel modules and turns off rp_filter for its interfaces. It also sets up NFS, cachefilesd, a resolv.conf for k3s and mount watchdogs, stops the k3s pods at shutdown so that shared file systems such as OCFS2 unmount cleanly, and writes the Pod Security Admission configuration and audit policy on k3s servers. It doesn't install k3s, and can run before a k3s role such as xanmanning.k3s.
- ubuntu_k3s_node - the role writes /etc/cachefilesd.conf with the limits in the new ubuntu_k3s_node_cachefilesd_limits, by default keeping 15-25% of the file system free rather than 3-10%, so that the cache doesn't push the node below kubelet's eviction threshold.
- ubuntu_k3s_node - with ``ubuntu_k3s_node_nvidia`` set, install Ubuntu's NVIDIA server driver as prebuilt kernel modules, without DKMS, and the NVIDIA Container Toolkit from NVIDIA's repository, which k3s picks up as an ``nvidia`` containerd runtime when it next starts. An empty ``ubuntu_k3s_node_nvidia_driver_packages`` installs only the toolkit.
- ubuntu_k3s_node - with ubuntu_k3s_node_cachefilesd, /etc/nfsmount.conf turns on the fsc option, so that NFS mounts, such as k8s NFS volumes, use cachefilesd. Mounts already made pick it up when they are mounted again.
- unattended_upgrades - new role that installs upgrades automatically with unattended-upgrades. It turns the daily package list updates and upgrades on or off, and writes the report, reboot and cleanup settings, and any other apt settings, to one file that overrides the distribution's, checked with apt-config.
- upgrade - new playbook that installs every pending upgrade on Debian and Ubuntu, one host at a time, and reboots the hosts that need it. k3s nodes leave the cluster cleanly before the reboot, and servers are Ready before the next host.
- users - new role that manages local groups and accounts with their SSH keys, and deletes accounts and groups such as an image's default ones. It never deletes the account Ansible is logged in as, so a first run as an image's bootstrap account can create the account Ansible uses from then on.
- wireguard - new role for a WireGuard interface with wg-quick. It generates the key pair on the host, keeping the private key out of the configuration, and sets up listed peers and a mesh of inventory hosts. Changes of peers are applied with a reload that keeps the other sessions. Optionally registers the host as a peer on OPNsense through its API, only updating it when it differs.

Breaking Changes / Porting Guide
--------------------------------

- ubuntu_k3s_node playbook - it targets the k3s_cluster group by default, the group the k3s_cluster playbook targets, rather than k3s_nodes. Set ubuntu_k3s_node_hosts=k3s_nodes to keep the old target.
- users - users_removed_accounts and users_removed_groups now default to pi, ubuntu and debian, the accounts that Raspberry Pi OS, Ubuntu and Debian cloud images come with, instead of nothing. Set them to [] to keep those accounts.

Bugfixes
--------

- restic_server_users - read the existing users from at most five hosts at a time. Every host read them from the server at once, and with more hosts than the server's SSH MaxStartups allows (10 by default), some were cut off with "Connection reset by peer".

New Plugins
-----------

Filter
~~~~~~

- routeros_config_plan - Order and check RouterOS configuration steps
- routeros_config_ports - Turn a description of RouterOS ports and bridges into configuration steps
- routeros_ssh_fingerprint - The SHA256 fingerprint of an SSH public key, as RouterOS shows it

v0.2.0
======

Minor Changes
-------------

- restic_backup - add the role, migrated from the standalone ``pypb.restic_backup`` role.
- restic_backup playbook - add a playbook that sets up rest-server users and restic backups.
- restic_server_users - add a role that manages logins on a containerised rest-server.
- smtp_client - add the role, which replaces the standalone ``pypb.msmtp`` role and adds mail aliases through ``smtp_client_aliases``. It no longer replaces other MTAs unless ``smtp_client_remove_other_mta`` is true. All variables now start with ``smtp_client_``, and ``install_msmtp_mta`` is now ``smtp_client_install_sendmail``.
