# pypb.homelab.server_baseline

Basic configuration of a Debian or Ubuntu server, applied to every server before
the roles that give it a purpose:

- Installs and purges packages, with extra lists for Ubuntu and for virtual
  machines, and optionally points Ubuntu at an archive mirror.
- Sets the host's domain name in `/etc/mailname`, and in the `127.0.1.1` line of
  `/etc/hosts` when there is one.
- Optionally writes a static, immutable `/etc/resolv.conf`, and stops
  NetworkManager, dhclient and resolvconf from rewriting it, or sets up
  systemd-resolved with the nameservers and links `/etc/resolv.conf` to it.
- Takes the network configuration from cloud-init where the host has its own
  netplan file, and gives the interfaces in it the nameservers. See [Netplan](#netplan).
- Sets sysctl settings, the time zone, the sudo password timeout, vim's mouse,
  `/tmp` as tmpfs on Debian and Ubuntu's motd-news.
- Sets journald settings, and optionally purges rsyslog. See [Logging](#logging).
- Masks systemd units, and sets login.defs settings, coredump settings and the
  modes and owners of files. See [Hardening](#hardening).
- Writes the message of the day and the login banners.
- Sets the kernel consoles and the GRUB menu, or the consoles on a Raspberry Pi's
  kernel command line, and turns off resuming from hibernation in the initramfs.
  See [Consoles and boot menu](#consoles-and-boot-menu).

Most settings are left alone until you set them. The defaults only install and
purge packages, turn off ICMP redirects, turn off resuming from hibernation, and
keep motd-news as it is.

## Requirements

- ansible-core 2.21 or newer
- `community.general`, for the time zone

## Supported platforms

- Debian 13, including Proxmox VE 9
- Ubuntu 24.04 and 26.04, including on a Raspberry Pi

## Role variables

| Variable | Default | Description |
|---|---|---|
| `server_baseline_packages` | `[]` | Packages to install. They're never purged, and they're marked as manually installed |
| `server_baseline_purged_packages` | `[]` | Packages to purge. See [Packages](#packages) |
| `server_baseline_keep_packages` | `[]` | Packages never to purge, marked as manually installed so that autoremove keeps them. See [Packages](#packages) |
| `server_baseline_purge_dependents` | `[bsd-mailx]` | Packages that may go with a purge, because they depend on a package it removes, but aren't purged on their own. See [Safe purging](#safe-purging) |
| `server_baseline_ubuntu_packages` | `[python3-debian, ssl-cert]` | Packages to install on Ubuntu |
| `server_baseline_minimize` | `false` | Bring the host close to a minimal install, by purging the three lists below. See [Minimize](#minimize) |
| `server_baseline_minimize_packages` | aptitude, at, exim4, logwatch, nano, ruby, tree, X11 and FTP clients and other packages | Packages to purge with `server_baseline_minimize` on Debian and Ubuntu |
| `server_baseline_minimize_ubuntu_packages` | What the server and cloud images add to a minimal install: apport, Landscape, LXD stubs, multipath-tools, Ubuntu Pro, the tracing tools, the metapackages and other packages | Packages to purge with `server_baseline_minimize` on Ubuntu. Leave out multipath-tools on hosts that use multipathing |
| `server_baseline_minimize_debian_packages` | `[raspinfo, reportbug, rpi-update]` | Packages to purge with `server_baseline_minimize` on Debian, including Raspberry Pi OS |
| `server_baseline_minimize_vm_packages` | fwupd, smartmontools, thermald, udisks2 | Packages to purge with `server_baseline_minimize` on virtual machines and containers |
| `server_baseline_ubuntu_minimal` | `true` | Install `ubuntu-minimal` on Ubuntu, without recommends. Its dependencies are never purged |
| `server_baseline_ubuntu_pro` | `false` | Let the Ubuntu Pro client run in the background. `false` turns it off on hosts not attached to Pro. See [Ubuntu Pro client](#ubuntu-pro-client) |
| `server_baseline_snapd` | `true` | Install snapd on Ubuntu. `false` purges it, and with it every snap |
| `server_baseline_guest_agent` | `true` | Install the hypervisor's guest agent on virtual machines, `qemu-guest-agent` on KVM and `open-vm-tools` on VMware. With `server_baseline_minimize`, purge the other one, and on physical hosts both |
| `server_baseline_virtual_kernel` | `false` | On virtual machines with Ubuntu 26.04 or later, replace the generic kernel with `linux-image-virtual`. See [Virtual kernel](#virtual-kernel) |
| `server_baseline_virtual_kernel_purged_packages` | `[linux-firmware]` | Packages to purge with `server_baseline_virtual_kernel`, also on hosts that run `linux-image-virtual` already |
| `server_baseline_docs` | `false` | Install the manual pages and the info reader. `false` purges them, with the packages that depend on them, such as `manpages-dev` |
| `server_baseline_docs_packages` | `[info, man-db, manpages]` | Documentation packages that `server_baseline_docs` installs or purges |
| `server_baseline_autoremove` | `false` | Purge the packages nothing depends on any more |
| `server_baseline_apt_clean` | `false` | Empty the package cache |
| `server_baseline_ubuntu_mirror` | `""` | Mirror for `archive.ubuntu.com` and `security.ubuntu.com`. `ports.ubuntu.com` is left alone |
| `server_baseline_domain` | `""` | The host's DNS domain, for `/etc/mailname`, the resolv.conf search domain and an existing `127.0.1.1` line in `/etc/hosts` |
| `server_baseline_dns_resolver` | `static` | `static` resolv.conf or `systemd-resolved`. See [DNS](#dns) |
| `server_baseline_nameservers` | `[]` | Nameservers, for resolv.conf or systemd-resolved |
| `server_baseline_dns_search` | The domain | Search domains |
| `server_baseline_resolved` | `{}` | Other systemd-resolved settings, such as `Cache: no-negative` |
| `server_baseline_resolv_options` | `[edns0, "timeout:2"]` | Options for a static resolv.conf |
| `server_baseline_resolv_conf_immutable` | `true` | Make a static resolv.conf immutable |
| `server_baseline_netplan_file` | `/etc/netplan/00-static-ethernet.yaml` | The host's own netplan file. Where it exists, cloud-init's network configuration is taken away, and with systemd-resolved its interfaces get the nameservers. `""` leaves netplan alone. See [Netplan](#netplan) |
| `server_baseline_sysctl_file` | `90-server-baseline.conf` | Name of the sysctl file in `/etc/sysctl.d` |
| `server_baseline_sysctl` | No ICMP redirects | Sysctl settings |
| `server_baseline_journald_storage` | `""` | Where journald keeps the journal: `volatile`, `persistent`, `auto` or `none`. See [Logging](#logging) |
| `server_baseline_journald` | `{}` | Other journald settings, such as `ForwardToSyslog: false` |
| `server_baseline_rsyslog` | `true` | Keep rsyslog. False purges it and deletes its log files |
| `server_baseline_timezone` | `""` | Time zone, such as `Europe/Berlin` |
| `server_baseline_sudo_timestamp_timeout` | Not set | Minutes sudo remembers a password. Installs sudo |
| `server_baseline_vim_disable_mouse` | `false` | Turn off the mouse in vim, so that the terminal selects and pastes text |
| `server_baseline_tmp_tmpfs` | `false` | Mount `/tmp` as tmpfs from the next boot. Debian only |
| `server_baseline_motd_news` | `true` | Show Ubuntu's news in the message of the day |
| `server_baseline_masked_units` | `[]` | Systemd units to mask, such as `ctrl-alt-del.target` |
| `server_baseline_login_defs` | `{}` | Settings for `/etc/login.defs`, such as `UMASK: "027"` |
| `server_baseline_coredump` | `{}` | Coredump settings, such as `Storage: none` |
| `server_baseline_file_modes` | `[]` | Modes and owners of files, as a list of `path`, `mode`, `owner` and `group` |
| `server_baseline_motd` | Not set | Contents of `/etc/motd` |
| `server_baseline_issue` | Not set | Contents of `/etc/issue`, shown before console logins |
| `server_baseline_issue_net` | Not set | Contents of `/etc/issue.net`, which sshd can show as its banner |
| `server_baseline_keyboard_layout` | `""` | Console keyboard layout, such as `se`, in `/etc/default/keyboard`. Not managed when empty. See [Keyboard](#keyboard) |
| `server_baseline_keyboard_variant` | `""` | Variant of the layout, such as `nodeadkeys`. Empty for the layout's default |
| `server_baseline_kernel_consoles` | `[]` | Kernel consoles. The last one gets systemd's status |
| `server_baseline_grub_timeout` | Not set | Seconds GRUB shows its menu for |
| `server_baseline_grub_terminals` | `[]` | GRUB terminals, such as `[console, serial]` |
| `server_baseline_grub_serial_command` | `serial --unit=0 --speed=115200` | GRUB serial port settings |
| `server_baseline_initramfs_resume` | `none` | `RESUME` in `/etc/initramfs-tools/conf.d/resume`. `none` turns hibernation off. See [Resume device](#resume-device) |

Variables that are empty or not set aren't managed: the role leaves those files
and settings as they are.

## Example playbook

```yaml
- name: Configure servers
  hosts: servers
  become: true
  roles:
    - role: pypb.homelab.server_baseline
      vars:
        server_baseline_packages: [curl, jq, tmux, vim]
        server_baseline_purged_packages: [nano]
        server_baseline_domain: example.com
        server_baseline_nameservers: [192.0.2.53, 192.0.2.54]
        server_baseline_timezone: Europe/Berlin
        server_baseline_journald_storage: volatile
        server_baseline_journald:
          ForwardToSyslog: false
          ForwardToWall: false
        server_baseline_rsyslog: false
        server_baseline_motd_news: false
        server_baseline_masked_units: [ctrl-alt-del.target, debug-shell.service]
        server_baseline_login_defs:
          UMASK: "027"
          ENCRYPT_METHOD: YESCRYPT
        server_baseline_coredump:
          Storage: none
          ProcessSizeMax: 0
        server_baseline_file_modes:
          - path: /root
            mode: "0700"
        server_baseline_issue_net: |
          Authorised use only.
        server_baseline_kernel_consoles: [ttyS0, tty1]
        server_baseline_grub_timeout: 5
        server_baseline_grub_terminals: [console, serial]
```

## Packages

The packages in `server_baseline_packages` are installed, and the ones in
`server_baseline_purged_packages` are purged. Installing a package wins over
purging it. By default the role purges nothing else, apart from the docs
(`server_baseline_docs`) and rsyslog (`server_baseline_rsyslog`) when those are
turned off.

### Minimize

With `server_baseline_minimize: true`, the role also purges
`server_baseline_minimize_packages`, on Ubuntu
`server_baseline_minimize_ubuntu_packages`, on Debian
`server_baseline_minimize_debian_packages`, and on virtual machines and containers
`server_baseline_minimize_vm_packages`. It's off by default, because it purges
packages that a host may rely on: try it with `--check --diff` first. Minimize
takes `nano`, and `ed` on Ubuntu, but keeps `vim-tiny`, the editor of a minimal
install, on both.

**Close to a minimal Ubuntu install:** the Ubuntu list comes from comparing the
package manifests of Ubuntu's standard and minimal cloud images for 24.04 and
26.04 with a minimal install from the server ISO. It holds what the server and
cloud images add that a server doesn't need: crash reporting, Landscape, the LXD
stubs, Ubuntu Pro, multipathing and iSCSI, modem and USB handling, the
cloud images' initramfs extras and overlayroot, the kernel tracing tools, telnet,
small tools such as `ed` and `time`, and the metapackages `ubuntu-server`,
`ubuntu-server-minimal` and `ubuntu-standard`, which, despite its name, pulls in
snapd, apport, multipath-tools, open-iscsi and cloud-init.
What a server needs to boot and run stays: `init`, `locales`, the initramfs
tools, LVM, mdadm, cryptsetup, the file system tools and so on. Packages that only
exist on one of the releases are skipped on the other.

**ubuntu-minimal:** the metapackage of a minimal install stays, and with
`server_baseline_ubuntu_minimal` it's installed, without its recommended packages.
What it depends on is never purged: `vim-tiny`, `eject`, `debconf-i18n` and
`ubuntu-pro-client` stay on Ubuntu, and `vim-tiny` and `debconf-i18n` on Debian
too, where they're part of a minimal install as well. Release upgrades go by it, so they keep
bringing in Ubuntu's base packages. Install `ubuntu-release-upgrader-core` again
before a release upgrade.

**Metapackages:** before a metapackage is purged, the installed packages it
depends on or recommends are marked as manually installed, apart from the ones
being purged, so that autoremove keeps them.

**Wanted packages:** a package that another role or a person installs stays,
unless it's on one of the lists. Add the ones you want on a list to `server_baseline_keep_packages`, in
the host's or group's variables: the role never purges them, and marks them as
manually installed, like the ones in `server_baseline_packages`, so that
autoremove keeps them even when what pulled them in is purged. `open-iscsi` is
kept on hosts that use iSCSI, such as ones that the iscsi_initiator role sets up:
hosts with targets in `/etc/iscsi/nodes` or discovery records in
`/etc/iscsi/send_targets`, which stay on disk while iSCSI is down, or with sessions
in `/sys/class/iscsi_session`. Whether open-iscsi is enabled says nothing, since
Ubuntu enables it wherever it's installed.

**snapd:** Canonical's package manager for snaps has its own setting,
`server_baseline_snapd`, separate from minimize. By default it's installed. Set it
to false to purge it, and with it every snap on the host.

**Guest agents:** with `server_baseline_guest_agent`, a virtual machine gets its
hypervisor's agent installed, `qemu-guest-agent` on KVM and `open-vm-tools` on
VMware. With minimize, the other one is purged, and physical hosts get both
purged.

### Ubuntu Pro client

`ubuntu-pro-client` stays, since `ubuntu-minimal` depends on it. With
`server_baseline_ubuntu_pro: false`, the default, the role turns off everything it
runs by itself, on hosts that aren't attached to Ubuntu Pro (no machine token in
`/var/lib/ubuntu-advantage/private`):

- masks and stops its units: `ubuntu-advantage.service`, `ua-timer.timer`,
  `ua-timer.service`, `ua-reboot-cmds.service`, `esm-cache.service` and
  `apt-news.service`
- diverts its apt hooks, `/etc/apt/apt.conf.d/20apt-esm-hook.conf`, which show
  apt news and the ESM messages, and its message of the day scripts, to
  `.disabled` names that apt and run-parts skip. A diversion holds through
  package upgrades.

The `pro` command still works, so a host can still be attached. Once it is, or
with `server_baseline_ubuntu_pro: true`, the role unmasks the units and removes
the diversions again.

### Safe purging

Only installed packages are purged. The role first simulates the
purge with `apt-get --simulate`, and fails without purging anything if any other
package would go with them, apart from the `linux-firmware-*` packages and the
kernels' tools, such as `linux-tools-*` and `linux-raspi-tools-*`, that depend on
them, and `server_baseline_purge_dependents`. Add those packages to
`server_baseline_keep_packages` to keep them.

`server_baseline_purge_dependents` holds `bsd-mailx` by default. Debian's standard
system utilities install it with exim4, and it needs an MTA, so it goes when
minimize purges exim4. On a host where another MTA, such as `msmtp-mta`, is
installed, it stays. To have a `mail` command on a minimized host, install it with
the MTA afterwards, such as with `smtp_client_extra_packages` of the smtp_client
role.

## Virtual kernel

On Ubuntu, `linux-image-virtual` depends on the same `-generic` kernel image and
modules as `linux-image-generic`, which adds `linux-firmware` and the microcode;
`linux-generic` and `linux-virtual` add the headers. A virtual machine needs none
of those. On Ubuntu 26.04 the modules package also has zram, which 24.04's
virtual kernel lacks, so the switch is limited to 26.04 and later.

With `server_baseline_virtual_kernel: true`, the role installs
`linux-image-virtual` and purges `linux-generic`, `linux-image-generic`,
`linux-headers-generic`, `linux-virtual`, `linux-headers-virtual` and
`linux-image-extra-virtual`, with the packages in
`server_baseline_virtual_kernel_purged_packages`, by default `linux-firmware`.
That is also purged on hosts that run `linux-image-virtual` already, such as ones
upgraded from an earlier release, where autoremove leaves it since it's installed
by hand or by a metapackage. With `server_baseline_autoremove`, apt then purges the
split firmware packages, the microcode and the old headers. The headers of the running and
newest kernels are protected from autoremove: purge them by hand once.

The kernel itself doesn't change, so no reboot is needed. Nothing is done:

- in containers, or on hosts that aren't virtual machines
- on Debian, or Ubuntu before 26.04
- when the running kernel isn't a `-generic` one, such as `-azure` or `-aws`
- on hosts with an HWE kernel metapackage, with DKMS, which needs the headers, or
  with Ubuntu's prebuilt NVIDIA modules for the generic kernel
- when neither the generic metapackages nor `linux-image-virtual` is installed

Before purging, the role simulates the purge with `apt-get --simulate`, and fails
without purging anything if any other package would go with them, apart from the
`linux-firmware-*` packages and the kernels' tools that depend on them.

## DNS

`server_baseline_dns_resolver` picks one of two ways to resolve names.

### systemd-resolved

With `systemd-resolved`, the role installs systemd-resolved, writes
`/etc/systemd/resolved.conf.d/90-server-baseline.conf` and links
`/etc/resolv.conf` to `../run/systemd/resolve/stub-resolv.conf`, the stub
resolver on 127.0.0.53. That is how Ubuntu comes, and how netplan, cloud-init
and NetworkManager expect it.

With `server_baseline_nameservers` set, they become the global `DNS`, and the
search domains with `~.` the global `Domains`. `~.` sends every domain to these
nameservers, but systemd-resolved still asks those that netplan, DHCP or
NetworkManager give an interface as well, so stale ones there still get queries.
The role sets those in the host's own netplan file too; see [Netplan](#netplan).
Without nameservers, systemd-resolved uses those of the network
configuration. `server_baseline_resolved` adds other `[Resolve]` settings, such
as `Cache: no-negative`, which stops it caching names that don't exist, so that
a new DNS record works at once. Booleans become `yes` and `no`. The file is
removed when there are no settings. systemd-resolved restarts when it changes.

It also undoes the static mode: it removes the immutable flag and the role's
NetworkManager and dhclient files, and purges resolvconf and openresolv.

Programs that read `/etc/resolv.conf` for their own use, such as Docker and k3s,
see the loopback stub and take `/run/systemd/resolve/resolv.conf`, which lists
the nameservers themselves, instead.

### Static

With `static`, the default, and `server_baseline_nameservers` set,
`/etc/resolv.conf` becomes a static file with those nameservers, the search
domains and the options. On Ubuntu that replaces the link to systemd-resolved's
stub resolver. systemd-resolved keeps running, but nothing uses it. Use it on
hosts that manage the file in their own way, such as Proxmox VE.

So that the file stays as written, the role:

- tells NetworkManager not to manage it, with `dns=none`, which takes effect when
  NetworkManager next starts
- turns off dhclient's update of it with an enter hook
- purges resolvconf and openresolv
- makes it immutable, unless `server_baseline_resolv_conf_immutable` is false.
  The flag only comes off while the role changes the file.

Containers, which get their resolv.conf and hosts file from their host, are
skipped.

### Netplan

Where `server_baseline_netplan_file`, by default
`/etc/netplan/00-static-ethernet.yaml`, exists, the host's network configuration
is that file, and the role:

- writes `network: {config: disabled}` to
  `/etc/cloud/cloud.cfg.d/99-disable-network-config.cfg`, where `/etc/cloud/cloud.cfg.d`
  exists, and deletes `/etc/netplan/50-cloud-init.yaml`. cloud-init can write that
  file again at boot, even after it was deleted, and netplan merges every file in
  `/etc/netplan`: an interface could get a DHCP lease beside its static addresses,
  and nameservers from both files.
- with `systemd-resolved` and `server_baseline_nameservers`, sets
  `nameservers.addresses` and `nameservers.search` of every interface in the file
  that has `nameservers` to the nameservers and the search domains. Interfaces
  without them are left alone. netplan lists IPv4 addresses before IPv6.

It writes the file with `netplan set`, which checks the values first, but drops
the file's comments. It then fails if another file in `/etc/netplan` still adds
nameservers or search domains. When it changed anything, it runs `netplan generate`
and restarts systemd-networkd, which also drops addresses that only
cloud-init's file configured.

Hosts without the file, and so a host whose only configuration is cloud-init's, are
left alone. Set the variable to another file, or to `""` to leave netplan alone
everywhere.

## Logging

`server_baseline_journald_storage`, as `Storage`, and `server_baseline_journald`
go in `/etc/systemd/journald.conf.d/90-server-baseline.conf`, which overrides
`/etc/systemd/journald.conf`, and journald restarts when it changes. Booleans
become `yes` and `no`. The file is removed when both settings are empty.

The storage is a setting of its own so that one host can keep its journal on disk,
with `server_baseline_journald_storage: persistent` in its host variables, while
its group keeps it in memory.

With `volatile` or `none`, the journal is kept in memory only, and the role deletes
the persistent journal in `/var/log/journal`. journald doesn't do that itself, and
journalctl would keep showing the old entries.

A file in `/etc/systemd/journald.conf.d` that sorts after the role's file can still
override it.

With `server_baseline_rsyslog: false`, the role purges rsyslog and deletes the
files it wrote in `/var/log`, such as `syslog`, `auth.log` and `kern.log`, with
their rotations. Purging rsyslog leaves them, and removes the logrotate settings
that rotated them. Ubuntu's `ubuntu-minimal` only recommends rsyslog, so nothing
else goes with it. Set `ForwardToSyslog: false` too.

## Hardening

These settings close off a few easy ways in, and none of them is on by default.

- `server_baseline_masked_units` masks units, so that nothing can start them.
  `ctrl-alt-del.target` stops Ctrl-Alt-Del on the console, or sent through a
  virtual machine's screen, from rebooting the host, and `debug-shell.service`
  stops a root shell on tty9 from being turned on from the kernel command line.
  Units taken off the list stay masked. Unmask them with `systemctl unmask`.
- `server_baseline_login_defs` replaces the line for each setting in
  `/etc/login.defs`, or adds it at the end. `UMASK` is the default umask for
  logins through PAM, and `ENCRYPT_METHOD` is how `chpasswd` and `newusers` hash
  passwords. `passwd` itself uses PAM's settings. Quote `UMASK`, as `"027"`, or
  YAML reads it as a number.
- `server_baseline_coredump` goes in
  `/etc/systemd/coredump.conf.d/90-server-baseline.conf`. `Storage: none` and
  `ProcessSizeMax: 0` stop systemd-coredump from keeping core dumps, which can
  hold passwords and keys. It only applies when systemd-coredump is installed.
- `server_baseline_file_modes` sets the mode, owner and group of each path that
  exists, such as `0700` for `/root` and the cron directories. Paths that don't
  exist are skipped, so one list fits hosts with and without cron.

## Keyboard

With `server_baseline_keyboard_layout: se`, the role installs
keyboard-configuration and console-setup, and sets `XKBLAYOUT` and `XKBVARIANT` in
`/etc/default/keyboard`, leaving its other settings alone. That file is where
Debian and Ubuntu keep the console keymap: keyboard-configuration keeps it
across upgrades, and setupcon and `localectl` read it. The role then restarts
`keyboard-setup.service`, from console-setup, to load the keymap on the consoles
right away. Ubuntu's minimal install has console-setup already; Debian's cloud
images don't.

LXC containers are skipped. Other containers get the file, but not console-setup,
since they have no console to load it into.

## Consoles and boot menu

The kernel writes its messages to every console on its command line, but
`/dev/console`, and with it systemd's start and stop messages, is only the last
one. Ubuntu's cloud images boot with `console=tty1 console=ttyS0`, so a virtual
machine's screen shows kernel messages and nothing from systemd. Set
`server_baseline_kernel_consoles: [ttyS0, tty1]` to put the screen last.

**GRUB:** the role writes `/etc/default/grub.d/99-server-baseline.cfg` and runs
`update-grub`. update-grub reads it after the cloud images'
`50-cloudimg-settings.cfg`. The file:

- removes the `console=` options set before, in both `GRUB_CMDLINE_LINUX` and
  `GRUB_CMDLINE_LINUX_DEFAULT`, and adds the role's, keeping the other options
- sets `GRUB_TIMEOUT`, with the menu shown rather than hidden, for
  `server_baseline_grub_timeout`. The cloud images hide the menu with a timeout
  of 0, so there's no chance to edit a boot entry
- sets `GRUB_TERMINAL` and `GRUB_SERIAL_COMMAND` for `server_baseline_grub_terminals`,
  so the menu also shows on the serial console.

The file is removed when none of these is set. A file in `/etc/default/grub.d`
that sorts after it can still override it, and only files ending in `.cfg` are
read at all.

**Raspberry Pi:** without `/etc/default/grub`, but with
`/boot/firmware/cmdline.txt`, the role replaces the `console=` options in that
file, keeping a backup. The GRUB settings don't apply.

Hosts with neither are reported and skipped. All console changes take effect at
the next boot.

### Resume device

Without a `RESUME` setting, initramfs-tools picks a swap device to resume from
after hibernation. With encrypted swap opened with a random key, as the
[swap](../swap/README.md) role sets up, `update-initramfs` then warns that it
can't resolve the device or that the device uses a key file. An initramfs that
has a resume device can also wait for it at boot.

The role writes `RESUME=none` to `/etc/initramfs-tools/conf.d/resume`, replacing
the file the installer writes for a swap partition, and updates the initramfs.
Servers don't hibernate. Set `server_baseline_initramfs_resume` to a device, such
as `UUID=...`, for a host that does. Hosts without initramfs-tools are skipped.

## Behaviour

- **Idempotent:** yes.
- **Atomic:** no.
- **Check mode:** yes. Settings that need a package the run would install, such as
  the time zone and sudo, are skipped.
- **Applied right away:** packages, sysctl settings, journald settings, the time
  zone, the console keyboard layout, resolv.conf, systemd-resolved settings and the other files.
- **Applied at the next boot:** `/tmp` as tmpfs, the kernel consoles, the GRUB
  settings and the resume device, for which the initramfs is updated.
- **Replaced files:** resolv.conf, `/etc/mailname`, the sysctl file, the systemd-resolved, journald and coredump files, the GRUB file,
  `/etc/initramfs-tools/conf.d/resume`, `/etc/sudoers.d/timeout`, `/etc/vim/vimrc.local`, and the motd and banner files
  that are set are replaced in full. Only the `127.0.1.1` line of `/etc/hosts` changes, and it's never added, since
  hosts such as Proxmox VE need their name to resolve to their real address.
- **Rollback:** none. Purged packages have to be installed again by hand, deleted
  logs are gone, and masked units stay masked.

## License

Apache-2.0

## Author

pypb
