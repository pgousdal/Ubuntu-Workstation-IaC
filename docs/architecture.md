# Architecture

Provisioning is driven by Ansible and organized around reusable roles wired
through a dependency model in `group_vars/all.yml` (`profile_roles`).

## Layout

| Path | Purpose |
| --- | --- |
| `playbooks/` | Entry points: `workstation.yml` (union of all roles), `profile.yml` (one profile), `profile_plan.yml` (resolution only), `verify.yml` (health check) |
| `roles/identity/` | Resolves the workstation user + home from the account database |
| `roles/base/` | Platform guards, apt foundation, git-lfs, Flathub remote |
| `roles/apt_mgmt/` | Shared package-availability mechanism (required fail / optional warn) |
| `roles/flatpak_mgmt/` | Shared typed-Flatpak availability mechanism |
| `roles/*/` | Feature roles (developer, ai, gamedev, embedded, ...) |
| `group_vars/all.yml` | Single source of truth for variables, profiles, pinned versions |
| `scripts/` | `bootstrap.sh`, `doctor.sh`, `integration-test.sh`, and `tool_inventory.yml` |
| `compose/` | Disposable development services (containers only) |
| `docs/` | Ownership and operational documentation |

## Playbooks

- **workstation.yml** — applies the union of every profile's role list. Use with
  `make apply`.
- **profile.yml** — validates `selected_profile` then applies that profile's
  explicit role list (prerequisites first). Use with `make profile PROFILE=x`.
- **profile_plan.yml** — validates `selected_profile` and prints the resolved
  role plan without applying anything. Use with `make profile-plan PROFILE=x`.
- **verify.yml** — runs the shared tool inventory from `scripts/tool_inventory.yml`
  as the workstation user; non-zero when any required component is missing.

All playbooks load `group_vars/all.yml` explicitly via `vars_files` so variables
resolve independently of working-directory discovery.

## Identity resolution

`roles/identity` (the first role of every profile) resolves the target user:

1. `workstation_user_override` wins when set (e.g. CI).
2. Otherwise the invoking user (`SUDO_USER`, then `USER`) is used.
3. Provisioning refuses to run as `root` without an override.
4. The home directory comes from `getent passwd`, not an assumption of `/home/<user>`.

Every profile starts with `identity` by construction (see `profile_roles`).

## Package / Flatpak policy

`roles/apt_mgmt` and `roles/flatpak_mgmt` centralise the "available on release /
remote" check:

- **required** items fail loudly when unavailable (no silent skip),
- **optional** items warn and are skipped.

Flatpak entries are enriched (`id`, `name`, `profile`, `enabled`, `required`,
`license_sensitive`, `fallback`). Disabled apps are never queried or installed;
commercial/license-sensitive apps (Aseprite) default to disabled.

Raw `ansible.builtin.apt` package installs are limited to `roles/apt_mgmt` plus
two documented exceptions: the Docker official repository (`roles/docker`, whose
packages are not in the Ubuntu archive) and the local-DEB Pinokio install
(`roles/ai`). Everything else routes through `apt_mgmt`.

External installers use `get_url` from pinned official GitHub releases, never
pipelines. `roles/checksum_policy` enforces `sha256:hex` verification
(`dev-warn` default; `strict-fail` / `external_checksums_required` before
release) and `external_tool_version_mode` controls whether versions are
reconciled (`present` default: report drift, never action it).

## Platform policy

Only Ubuntu 24.04 (amd64) is supported by default. `roles/base` hard-fails when
the detected distribution/release/architecture is outside `supported_*` unless
`allow_unsupported_release` / `allow_unsupported_arch` is explicitly set, in
which case a prominent warning is printed. doctor/verify report platform status
best-effort (never fatal there).

## Compose

Compose projects are disposable dev services, always bound to `127.0.0.1`.
They never install database servers natively. See `docs/docker.md`.

## Validation gates

`scripts/preflight.sh` (`make preflight`) is the recommended no-change gate
(platform, syntax, pytest, profile-plan samples, Compose, external
URL/checksum policy). `scripts/release-readiness.sh` (`make release-readiness`)
reports the 12 release gates. `scripts/tool_inventory.yml` is the single shared
data source for doctor, verify, preflight, release-readiness, and the tests.
