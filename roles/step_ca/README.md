# pypb.homelab.step_ca

Sets up [Smallstep step-ca](https://smallstep.com/docs/step-ca/) as a private
certificate authority, as in Smallstep's
[production guide](https://smallstep.com/docs/step-ca/certificate-authority-server-production/):

- Installs `step-ca` and `step-cli` from Smallstep's apt repository.
- Creates the `step` system account, and runs step-ca as a hardened systemd
  service under it, with its files in `/etc/step-ca`.
- Writes `config/ca.json` and `config/defaults.json` from dicts, with the paths
  of the files the role writes filled in.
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
| `step_ca_config` | required | `ca.json`, as a dict. The role sets `root`, `crt`, `key` and `db.dataSource` |
| `step_ca_defaults` | `{}` | `defaults.json`, as a dict, such as `ca-url` and `fingerprint`. The role sets `ca-config` and `root` |
| `step_ca_root_cert` | required | The root certificate, in PEM |
| `step_ca_intermediate_cert` | required | The intermediate certificate, in PEM |
| `step_ca_intermediate_key` | `""` | The intermediate key, in PEM, encrypted with the password. Empty leaves the file as it is, which then has to exist |
| `step_ca_password` | `""` | The password, for `password.txt`. Empty leaves the file as it is, which then has to exist |
| `step_ca_password_credential` | `false` | Read the password from an encrypted systemd credential instead, and remove `password.txt` |
| `step_ca_password_credential_path` | `/etc/credstore.encrypted/step-ca-password.cred` | The credential |
| `step_ca_password_credential_tpm` | `true` | Check for a TPM and install the libraries systemd-creds needs for it |
| `step_ca_tpm_packages` | `[libtss2-esys-3.0.2-0t64, libtss2-rc0t64]` | Those libraries, which systemd loads but doesn't depend on |
| `step_ca_files` | `{}` | More files under `step_ca_path`, as a dict of relative path and content, written `0600` |

`step_ca_config` is the whole of `ca.json`, so a file from `step ca init` can
be used as it is. Other paths in it, such as `ssh.hostKey`, `ssh.userKey` or
templates, have to point into `step_ca_path`: put those files in
`step_ca_files`. The root key isn't needed to run the CA. Keep it offline.

The password and the intermediate key are secrets. Both can stay out of the
inventory: leave them empty and copy the files to the host once, or use
`step_ca_password_credential` for the password.

### The password in a TPM

With `step_ca_password_credential`, systemd decrypts the password into memory
that only the service can read, and passes it to step-ca with
`--password-file`. The role never writes the credential, and removes
`password.txt` once it has checked that the credential can be decrypted.
Create it on the host, as root, while `password.txt` is still there:

```shell
systemd-creds encrypt --with-key=host+tpm2 --tpm2-pcrs= \
  --name=step-ca-password /etc/step-ca/password.txt \
  /etc/credstore.encrypted/step-ca-password.cred
```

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
- **Check mode:** yes. On a host without step-ca, only the repository and the
  account are shown.
- **Applied right away:** step-ca restarts after any change, since it reads its
  certificates, keys and password only when it starts.
- **Replaced files:** `ca.json`, `defaults.json`, `certs/root_ca.crt`,
  `certs/intermediate_ca.crt`, and `secrets/intermediate_ca_key`, `password.txt`
  and the files in `step_ca_files` when they're given, all in `step_ca_path`,
  `/etc/systemd/system/step-ca.service`, and Smallstep's key and `.sources` file. The `smallstep.list` and
  `trusted.gpg.d/smallstep.asc` of Smallstep's earlier instructions are removed.
- **Rollback:** none. A broken `ca.json` stops step-ca until it's fixed.

## License

Apache-2.0

## Author

pypb
