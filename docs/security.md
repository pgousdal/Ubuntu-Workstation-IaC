# Security considerations

This is an M1 engineering threat/safety summary, not a formal security
certification. Supply-chain trust is bounded to Ubuntu archives, official
upstream channels, exact source commits, typed local artifacts, and the strict
checksum blockers in `config/external_artifacts.yml`. Privileged package work is
separated from user-owned runtimes/configuration; Ubuntu's system Python and
root npm/Cargo/Go environments are not modified.

Doctor/verify/state/publication records exclude credentials and proprietary
paths. Backup is allowlist-only, rejects unsafe/tampered archives and conflicts,
and never recurses through the home directory. Release publication is separated
into stage/validate/plan/explicit approval/publish/record, and ordinary CI has no
publisher. Platform guards fail closed outside Ubuntu 24.04/26.04 amd64 unless
an explicit warning-producing override is used.

M1.9 adds explicit target approval, contained staging, traversal/symlink and
secret filters, checksum verification, and non-secret atomic records.

M1.8 never weakens Secure Boot, accepts Oracle licensing, inventories VMs, recursively archives a home, follows backup symlinks, overwrites exports, or restores over conflicts.

M1.7 checks never contact BBS hosts, import phonebooks, access serial devices,
transfer files, launch GUIs, or deploy servers.

M1.6 never downloads ROMs, Workbench, NDK, commercial compilers, or game assets. Emulator automation uses a fresh temporary configuration and a mandatory timeout.

M1.5 is defensive engineering only. Provisioning and health checks do presence/version/import checks: no scans, DB refresh, key creation/signing, process/device attachment, sysctl weakening, or offensive frameworks.

M1.3 never stores or prints kubeconfig, cloud credentials, Terraform state, or
Android device data. It performs no cluster calls, IaC init/apply, container
builds, AVD creation, or default Android license acceptance.

This repository provisions a personal developer workstation. It favors
convenience that is safe for a trusted machine and documents the tradeoffs.

## Docker group (`docker_add_user_to_group: true`)

Adding your user to the `docker` group is convenient (`docker ...` without
`sudo`) but gives the equivalent of root on the host: a container can mount any
path, read secrets, or call APIs. Only enable it on machines you own and trust,
and treat any untrusted container as untrusted code. Disable by setting
`docker_add_user_to_group: false`.

## Secrets and credentials

- No API tokens or passwords are stored in this repository.
- Compose `.env` files are gitignored and must be copied from `.env.example`.
- Database passwords default to obviously fake development values
  (`devonly`) and bind to `127.0.0.1` only.
- Claude Code, Codex CLI, Gemini CLI and OpenCode authenticate through their own
  user-level configuration once you log in (see `docs/post-install.md`); the
  playbook never touches their credentials or auth state.

## Docker

- `docker_add_user_to_group: true` (default) gives the equivalent of root on the
  host; only enable on machines you trust.
- `docker_log_limit: true` (default) caps per-container logs at 20 MiB / 3 files
  via `/etc/docker/daemon.json` so runaway logs cannot fill a disk.
- The Docker repository is pinned to `download.docker.com` amd64 and refuses to
  add on non-amd64 unless `allow_unsupported_arch: true`.

## Installation provenance

Required external binaries are fetched over HTTPS from pinned official releases
into a user-owned cache with mandatory configured SHA-256 verification before
install. Signed upstream manifests are recorded where available. kubectx and
kubens use an exact official commit with submodules disabled. No remote install
script, `apt-key`, new APT repository, mirror, or fallback URL was introduced.

## Package and Flatpak availability

`roles/apt_mgmt` and `roles/flatpak_mgmt` fail loudly for unavailable
**required** packages/apps and warn-and-skip for **optional** ones. Nothing is
installed silently or guessed from a mirror. See `docs/packages.md` and
`docs/flatpak.md`.

## Post-install hygiene

After provisioning, log out and log back in so the new groups and shell hooks
take effect, then authenticate your CLIs. Until then the environment behaves as
though some tools are missing.
# Engineering safety

M1.4 performs no FPGA programming, USB enumeration, GUI launch, user CAD/KiCad
configuration mutation, or SDR installation. RF Python dependencies are isolated.
