# Changelog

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