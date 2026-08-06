# Troubleshooting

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

## A package is not available on this Ubuntu release

The shared `roles/apt_mgmt` mechanism checks `apt-cache` first. **Required**
packages fail provisioning with the package name and release; **optional**
packages warn and are skipped. If a package is genuinely absent on your release,
add a documented opt-in path (local artifact or pinned official `get_url`)
instead of guessing a mirror URL. See `docs/packages.md`.

## A Flatpak app is skipped or provisioning fails

Roles query `flatpak remote-info` before installing. **Required** apps fail
provisioning if they are not on the remote; **optional** apps warn with a
fallback hint and are skipped. Recheck the ID on Flathub and that the remote is
added (`flatpak remote-add --if-not-exists flathub ...`). LDtk is intentionally
optional because it is not on Flathub yet — use its official Linux build. See
`docs/flatpak.md`.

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