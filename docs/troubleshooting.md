# Troubleshooting

## Profile/module plan or state migration fails

Run `python3 scripts/workstation_arch.py validate` for registry errors. Unknown,
cyclic, planned, or disabled selections fail before mutation; `rust` is
planned-only in M1.1. Doctor/verify read v2 `state.yml`, then legacy
`profiles.yml`. The next successful run preserves legacy profiles without
inferring modules and leaves the legacy file intact.

## `make verify` / `make doctor` report a tool as missing after install

Probably no fresh login session. Log out and log back in so the new group
memberships and shell hooks apply, then re-run. The doctor script classifies this
as `requires new login`, not as missing. For machine-readable output:

```bash
make doctor-json      # deterministic JSON on stdout, non-zero exit when required missing
```

## `make profile-plan` / `make profile` says the profile is unknown

The name must match a key in `profile_roles` in `group_vars/all.yml`. The valid
list is printed by the error and documented in `docs/profiles.md`.

## A package is not available on this Ubuntu release

The shared `roles/apt_mgmt` mechanism checks `apt-cache` first. **Required**
packages fail provisioning with the package name and release; **optional**
packages warn and are skipped. If a package is genuinely absent on your release,
add a documented opt-in path (local artifact or pinned official `get_url`)
instead of guessing a mirror URL. See `docs/packages.md`.

## Ansible prompts for a sudo password

State management operations (apt, groups, system files) escalate privileges.
Run through the Make targets (they pass `-K`) and enter the sudo password once.

## Headless / CI cannot escalate privileges

Only the static gates run: `make check`, `make check-compose`, and Ansible
syntax checks. Full provisioning and `make dry-run` need interactive sudo or
reserved passwordless sudo.

## A Flatpak app is skipped or provisioning fails

Roles query `flatpak remote-info` before installing. **Required** apps fail
provisioning if they are not on the remote; **optional** apps warn with a
fallback hint and are skipped. Disabled apps (`enabled: false`) are never
queried or installed — including Aseprite (commercial, opt-in) — so verify/doctor
report them as `disabled`, not as missing. Recheck the ID on Flathub and that
the remote is added (`flatpak remote-add --if-not-exists flathub ...`). LDtk is
intentionally optional because it is not on Flathub yet — use its official Linux
build. See `docs/flatpak.md`.

## Provisioning fails on an unsupported Ubuntu release or architecture

Only Ubuntu 24.04 (amd64) is supported by default. If your release or
architecture is outside `supported_releases` / `supported_architectures`, the
`base` role fails with an actionable message. For an intentional best-effort
(unvalidated) run set `allow_unsupported_release: true` and/or
`allow_unsupported_arch: true` in `group_vars/all.yml`; a prominent warning is
printed. Never do this silently.

## A pinned external tool is not the version I expected

By default (`external_tool_version_mode: present`) provisioning never upgrades,
downgrades, or reconciles — drift is only reported by `make doctor` /
`make verify`. To reconcile, bump the version variable and set the mode to
`pinned` or `upgrade` (or add the tool to its `*_update` list). See
`docs/external-tools.md`.

## doctor / verify report a tool as `not_in_scope`

`not_in_scope` means no profile/module owner is selected, so the component is
not a hard requirement. Scope comes from schema-v2 `state.yml` (with legacy
`profiles.yml` fallback), or explicit profile/module scope flags. If it looks
wrong, re-run the selection or follow `docs/architecture.md` reset guidance.

## `make preflight` fails

`make preflight` is the no-change gate: platform, shell syntax, all profile/module
playbook syntax checks, pytest, profile-plan for base/developer/ai, Compose
`config` (when Docker is present), and the external installer URL/checksum
policy. Warnings (e.g. unsupported dev release) never fail it; `FAIL` lines do.

## Docker services will not start

- The project has no `.env`: `cp compose/<profile>/.env.example compose/<profile>/.env`.
- A port is already in use: change `<something>_PORT` in `.env`.
- Docker group not yet active: re-login (see `docs/post-install.md`).

## Check the playbook without touching the machine

```bash
make dry-run     # ansible-playbook --check --diff
```

## Does CI install a desktop?

No. `.github/workflows/ci.yml` is static validation only: shell syntax, Ansible
syntax, pytest, Compose `config`, and whitespace checks. It never provisions a
desktop.
