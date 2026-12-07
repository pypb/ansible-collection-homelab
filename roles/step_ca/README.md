# pypb.homelab.step_ca

Sets up [Smallstep step-ca](https://smallstep.com/docs/step-ca/) as a private
certificate authority, as in Smallstep's
[production guide](https://smallstep.com/docs/step-ca/certificate-authority-server-production/):

- Installs `step-ca` and `step-cli` from Smallstep's apt repository.
- Creates the `step` system account, and runs step-ca as a hardened systemd
  service under it, with its files in `/etc/step-ca`.
- Writes `config/ca.json` from a few settings, its DNS names, address and
  provisioners, with any more of it merged over them, up to a whole `ca.json`
  from `step ca init`. Writes `config/defaults.json` with the CA's URL and the
  root's fingerprint.
- Optionally creates a new CA, a root and an intermediate, as `step ca init`
  does.
- Writes the root and intermediate certificates, checking each one and that
  the intermediate chains to the root, and optionally the intermediate key and
  any other files, such as templates.
- Reads the password of the intermediate key from `password.txt`, or from a
  systemd credential encrypted with the host's TPM, so that the password never
  lies on the disk or in backups next to the key.
- Restarts step-ca after a change, and checks that it answers.

The database in `/etc/step-ca/db` is left to step-ca. Back it up: it holds the
ACME accounts and the certificates issued and revoked.

## Requirements

- ansible-core 2.21 or newer
- With `step_ca_password_credential`, systemd 250 or newer and a TPM 2.0, such
  as a Proxmox vTPM

## Supported platforms

- Debian 13
- Ubuntu 24.04 and 26.04

## Role variables

| Variable | Default | Description |
|---|---|---|
| `step_ca_packages` | `[step-cli, step-ca]` | Packages to install |
| `step_ca_repo` | `true` | Add Smallstep's apt repository |
| `step_ca_repo_url` | `https://packages.smallstep.com/stable/debian` | The repository |
| `step_ca_repo_key_url` | `https://packages.smallstep.com/keys/apt/repo-signing-key.gpg` | The key that signs it |
| `step_ca_user` / `step_ca_group` | `step` | The account step-ca runs as |
| `step_ca_path` | `/etc/step-ca` | step-ca's directory, its `STEPPATH` |
| `step_ca_dns_names` | `[inventory_hostname]` | The names in the CA's own TLS certificate. The first is in its URL |
| `step_ca_address` | `:443` | Where it listens |
| `step_ca_provisioners` | one ACME provisioner, `acme` | Its provisioners, as in `ca.json` |
| `step_ca_db_type` | `badgerv2` | Its database |
| `step_ca_config` | `{}` | More of `ca.json`, as a dict, merged over the settings above: dicts are merged, lists replaced. The role sets `root`, `crt`, `key` and `db.dataSource` |
| `step_ca_defaults` | `{}` | `defaults.json`, as a dict. The role sets `ca-url` and `fingerprint` unless given, and always `ca-config` and `root` |
| `step_ca_init` | `false` | Create a new CA when there's none, see below |
| `step_ca_init_name` | `inventory_hostname` | The new CA's name: its certificates are `<name> Root CA` and `<name> Intermediate CA` |
| `step_ca_root_cert` | `""` | The root certificate, in PEM. Empty leaves the file as it is, which then has to exist |
| `step_ca_intermediate_cert` | `""` | The intermediate certificate, in PEM. Empty leaves the file as it is, which then has to exist |
| `step_ca_intermediate_key` | `""` | The intermediate key, in PEM, encrypted with the password. Empty leaves the file as it is, which then has to exist |
| `step_ca_password` | `""` | The password, for `password.txt`. Empty leaves the file as it is, which then has to exist. Required by `step_ca_init` |
| `step_ca_password_credential` | `false` | Read the password from an encrypted systemd credential instead, and remove `password.txt` |
| `step_ca_password_credential_path` | `/etc/credstore.encrypted/step-ca-password.cred` | The credential |
| `step_ca_password_credential_tpm` | `true` | Check for a TPM and install the libraries systemd-creds needs for it |
| `step_ca_tpm_packages` | `[libtss2-esys-3.0.2-0t64, libtss2-rc0t64]` | Those libraries, which systemd loads but doesn't depend on |
| `step_ca_files` | `{}` | More files under `step_ca_path`, as a dict of relative path and content, written `0600` |

The settings make a working `ca.json` on their own. `step_ca_config` adds to
them or overrides them, so it can also be a whole `ca.json` from `step ca init`,
used as it is. Other paths in it, such as `ssh.hostKey`, `ssh.userKey` or
templates, have to point into `step_ca_path`: put those files in
`step_ca_files`. The root key isn't needed to run the CA. Keep it offline.

The password and the intermediate key are secrets. Both can stay out of the
inventory: leave them empty and copy the files to the host once, or use
`step_ca_password_credential` for the password.

### The password in a TPM

With `step_ca_password_credential`, systemd decrypts the password into memory
that only the service can read, and passes it to step-ca with
`--password-file`. The role writes the credential only for a CA it creates with
`step_ca_init`, and removes `password.txt` once it has checked that the
credential can be decrypted. For any other CA, create it on the host, as root,
while `password.txt` is still there:

```shell
systemd-creds encrypt --with-key=host+tpm2 --tpm2-pcrs= \
  --name=step-ca-password /etc/step-ca/password.txt \
  /etc/credstore.encrypted/step-ca-password.cred
```

`step_ca_init` makes the credential the same way.

`--tpm2-pcrs=` binds it to the TPM only, not to the boot state, so that kernel
and firmware updates don't stop the CA from starting. The credential is no use
on another machine, so backups of the host's files are safe. A backup of a
whole VM with its TPM state isn't. Keep the password elsewhere too: the
credential is lost with the TPM.

## Example playbook

```yaml
- name: Set up the CA
  hosts: ca
  become: true
  roles:
    - role: pypb.homelab.step_ca
      vars:
        step_ca_root_cert: "{{ lookup('ansible.builtin.file', 'pki/root_ca.crt') }}"
        step_ca_intermediate_cert: "{{ lookup('ansible.builtin.file', 'pki/intermediate_ca.crt') }}"
        step_ca_password_credential: true
        step_ca_defaults:
          ca-url: https://ca.example.org:8443
          fingerprint: 0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
        step_ca_config:
          address: ":8443"
          dnsNames: [ca.example.org]
          logger: {format: text}
          db: {type: badgerv2, badgerFileLoadingMode: ""}
          authority:
            provisioners:
              - type: ACME
                name: acme
                claims:
                  defaultTLSCertDuration: 2160h
                  maxTLSCertDuration: 2160h
          tls:
            cipherSuites:
              - TLS_ECDHE_ECDSA_WITH_CHACHA20_POLY1305_SHA256
              - TLS_ECDHE_ECDSA_WITH_AES_128_GCM_SHA256
            minVersion: 1.2
            maxVersion: 1.3
```

## Starting a new CA

With `step_ca_init`, the role creates the CA itself on a host that has none:
a root and an intermediate, as `step ca init` does, both keys encrypted with
`step_ca_password`. It does so only when `step_ca_root_cert` and
`step_ca_intermediate_cert` are empty and the host has no intermediate
certificate yet, so later runs keep the CA it made.

```yaml
step_ca_init: true
step_ca_init_name: Example
step_ca_password: "{{ vault_step_ca_password }}"
step_ca_password_credential: true
step_ca_dns_names: [ca.example.com]
```

- The password comes from the inventory, from a secret store. Keep it there:
  with the TPM or the host lost, it's what opens the keys in a backup.
- With `step_ca_password_credential`, the role encrypts the password into the
  credential itself, then removes `password.txt` as usual. After that, the role
  doesn't use `step_ca_password` again.
- The root key is left in `secrets/root_ca_key`. The CA doesn't need it. Move it
  off the host, and the role leaves it gone.
- The role prints the root's fingerprint. Clients trust the CA with
  `step ca bootstrap --ca-url <url> --fingerprint <fingerprint>`, or with the
  root from `<url>/roots.pem`. Putting the certificates in the inventory
  afterwards is optional.

## Taking over a CA from `step ca init`

A CA that `step ca init` made in a home directory, run by hand or as a user
service, moves like this:

1. Put `ca.json`, `defaults.json` and the certificates in the inventory, and
   leave the key and the password out of it.
2. Stop the old CA, and keep it from starting again.
3. As root, copy the key, the password and the database into place, owned by
   the account the role creates:

   ```shell
   useradd --system --user-group --home-dir /etc/step-ca --shell /usr/sbin/nologin step
   install -d -o step -g step -m 0750 /etc/step-ca
   install -d -o step -g step -m 0700 /etc/step-ca/secrets
   install -o step -g step -m 0600 ~user/.step/secrets/intermediate_ca_key /etc/step-ca/secrets/
   install -o step -g step -m 0600 ~user/.step/secrets/password /etc/step-ca/password.txt
   cp -a ~user/.step/db /etc/step-ca/db && chown -R step:step /etc/step-ca/db
   ```

4. Optionally, encrypt the password with the TPM, as above, and set
   `step_ca_password_credential`.
5. Run the role. Then move the root key off the host, and remove the old
   directory.

## Behaviour

- **Idempotent:** yes.
- **Atomic:** mostly. Each certificate is checked before it's written, and the
  intermediate against the root, but there is no check of `ca.json` that
  step-ca doesn't run itself when it starts. The role fails when step-ca
  doesn't answer after a restart.
- **Check mode:** yes. On a host without step-ca, or one where `step_ca_init`
  would create a CA, only the repository and the account are shown.
- **Applied right away:** step-ca restarts after any change, since it reads its
  certificates, keys and password only when it starts.
- **Created files:** with `step_ca_init`, the certificates, the keys,
  `secrets/root_ca_key` and the credential, never replaced.
- **Replaced files:** `ca.json`, `defaults.json`, and `certs/root_ca.crt`,
  `certs/intermediate_ca.crt`, `secrets/intermediate_ca_key`, `password.txt`
  and the files in `step_ca_files` when they're given, all in `step_ca_path`,
  `/etc/systemd/system/step-ca.service`, and Smallstep's key and `.sources` file. The `smallstep.list` and
  `trusted.gpg.d/smallstep.asc` of Smallstep's earlier instructions are removed.
- **Rollback:** none. A broken `ca.json` stops step-ca until it's fixed.

## License

Apache-2.0

## Author

pypb
