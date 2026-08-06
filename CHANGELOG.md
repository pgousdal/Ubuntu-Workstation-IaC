# Changelog

## 0.2.0 - unreleased (M0.2)

Release-quality hardening: identity resolution, platform guards, availability
policy, shared tool inventory, safe integration testing, and expanded docs.

### Defects fixed

- Fixed `io.ldtk.LDtktk` → `io.ldtk.LDtk`; LDtk is not on Flathub yet
  (deepnight/ldtk#625), so it is typed optional with a documented fallback.
- Fixed `flatpak_optional_install` vs `flatpak_install_optional` mismatch: the
  Flathub remote-add task referenced an undefined variable.
- Fixed `verify_flatpak_apps` being undefined (would break `make verify`); it is
  now derived from the typed Flatpak lists.
- Fixed `group_vars/all.yml` not being discovered by `ansible-playbook` (only by
  `ansible-inventory`): every playbook now loads it explicitly via `vars_files`.
- Removed stale `roles/verify/vars/main.yml` (duplicated the shared inventory).

### Identity and platform

- New `identity` role (first role of every profile) resolves the workstation
  user/home from `getent passwd`, supports `workstation_user_override`, and
  refuses to provision as root without an explicit target.
- `supported_architectures` + `allow_unsupported_arch`; base/docker roles
  hard-fail on unsupported architecture unless overridden.

### Availability policy

- New shared `roles/apt_mgmt` (required fail / optional warn) used by base and
  every package role.
- New shared `roles/flatpak_mgmt` with a typed `*_flatpak_apps` model
  (`id`, `required`, `fallback`).

### Embedded, OBS, Docker

- Embedded: opt-in Arduino CLI (pinned `get_url`, `1.5.1`), opt-in dialout group
  + serial udev rules, ESP32 note.
- OBS plugins tracked as full contracts (version/checksum/destination/uninstall)
  with opt-in local-artifact install.
- Docker: `/etc/docker/daemon.json` log limits, amd64 repo gate.

### Tooling and testing

- `scripts/tool_inventory.yml` is the single source of truth for doctor and
  verify; `doctor.sh --json` produces deterministic machine-readable output.
- New Make targets: `profile-plan`, `doctor-json`, `compose-logs`,
  `compose-config`, `compose-reset`, `integration-test`; compose targets
  validate `PROFILE`.
- New `playbooks/profile_plan.yml` (print resolved roles, no changes).
- `scripts/integration-test.sh`: safe containerized Ubuntu 24.04 checks.
- Expanded suite to 55 tests; CI covers all four playbooks.

### Documentation

- New docs: architecture, packages, flatpak, external-tools, embedded, testing,
  release-checklist. Updated README, profiles, docker, security, content-creator,
  troubleshooting, post-install.

## 0.1.1 - 2026-08-06 (M0.1)

Hardening, reproducibility, and validation release built on top of the M0
scaffold. No new general software scope was added.

### Audit and fixes

- Replaced all unguarded remote-script piping for uv, mise, and Claude Code with
  pinned `get_url` downloads from official GitHub/npm channels, run only as the
  workstation user.
- Fixed `ai` role: Node CLIs now install as the workstation user via
  mise-managed Node instead of `become: true` global npm (no root-level global
  installs).
- Added package-availability guards for apt (base) and Flatpak (gamedev,
  pixelart) so unavailable applications warn instead of failing or silently
  disappearing; Flatpak installs no longer use `failed_when: false` blindly.
- Made `make profile` dependency-aware: every profile resolves an explicit role
  list from `group_vars/all.yml` (`profile_roles`) and includes prerequisites.
- Corrected bootstrap semantics: verifies Ubuntu, installs minimal deps,
  supports `--prepare-only`, `--skip-deps`, and `--check`, and avoids
  double-provisioning instructions.
- Fixed verification commands to match installed applications (Flatpak apps
  verified via `flatpak list`, binary names corrected).
- Added `content_creator` profile and role (Kdenlive, yt-dlp, ImageMagick,
  ExifTool) on top of the video stack; OBS WebSocket/Browser Source/Virtual
  Camera documented as bundled since OBS 28; third-party OBS plugins tracked as
  opt-in, never auto-installed from unofficial sources.
- Hardened all Docker Compose projects: project names, pinned image tags via
  `.env`, `127.0.0.1`-only port binding, named volumes, healthchecks, and
  `.env.example` files.
- Expanded the test suite (29 tests) and added GitHub Actions CI with static
  validation only.

### Known limitations

- Ansible `--check` mode was not executed in the development sandbox (no
  privilege escalation available); syntax checks and static validation pass.
- Only Ubuntu amd64 is validated; arm64 is best-effort for uv/mise.
- OBS third-party plugins and LosslessCut remain opt-in local artifacts.