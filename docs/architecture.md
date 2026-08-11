# Architecture

M1.9 models `release-engineering -> core`; publishing targets are project data,
not dependencies. Amiga, Docker, Syft, and Cosign ownership remains separate.

M1.8 modules `virtualization`, `latex`, and `workstation-backup` each depend only on `core`. The `documentation` profile adds `latex` and remains identity-first.

M1.7 assigns terminal clients to `bbs-terminal`, art editors/helpers to
`bbs-art`, and keeps `bbs-developer` as composition only.

M1.6 adds `retro-debugging -> debugging + reverse-engineering`; both `amiga-dev` and `c64-dev` depend on `core + retro-debugging`. `retro-developer` composes the developer and lightweight retro profiles with profiling, reverse engineering, and both target modules.

M1.5 graph: `debugging -> toolchains`, `profiling -> debugging`, `quality -> toolchains`, `security-dev -> toolchains`, and `reverse-engineering -> debugging + java`. Plans remain deterministic and identity-first; reverse engineering does not depend on security development.

M1.3 implements `android -> java`, `kubernetes -> core`, `iac -> core`, and
`devcontainers -> docker-runtime + mise-runtime`. `docker-runtime -> core` owns
the existing Docker role; the `docker` profile composes it, preserving its M0
resolved role sequence and schema-v2 compatibility.

## Profile/module registry and state

`config/architecture.yml` is canonical. Its ordered profile, module, and role
dependencies use explicit `implemented`, `planned`, or `disabled` status.
`scripts/workstation_arch.py` provides cycle detection, duplicate collapse, and
stable plans independently of Ansible. The M0 `profile_roles` map is retained
and tested for equivalence.

Successful runs atomically write the resolved user's
`~/.local/state/ubuntu-workstation-iac/state.yml`:

```yaml
schema_version: 2
profiles: [base, developer]
modules: [core, toolchains]
```

Lists are additive and sorted, and writing occurs only after roles succeed. M0
`profiles.yml` is read as v1 and its profiles migrate on the next successful
run; modules start empty and are never inferred. The legacy file stays intact
as recovery material. Repeated migration is a no-op.

Provisioning is driven by Ansible and organized around reusable roles. The
canonical registry resolves them; `group_vars/all.yml` retains M0 variables and
the compatibility `profile_roles` view.

M1.2 adds implemented language modules without changing this model. The narrow
`mise-runtime` capability resolves `identity, core, mise_runtime`; Go and Java
depend on it directly, while Rust and .NET depend only on core. Legacy
`toolchains` also depends on `mise-runtime` and retains uv/Python/Node behavior.
State is still written only after the complete role plan succeeds.

Existing schema-v2 state containing `toolchains` is intentionally not rewritten.
When doctor/verify resolve that module, its current dependency closure includes
`mise-runtime`, so mise is expected without falsely claiming a historical state
migration. A fresh toolchains/Go/Java apply records the resolved prerequisite.

## Layout

| Path | Purpose |
| --- | --- |
| `playbooks/` | Entry points for workstation, profile/module apply and planning, and verification |
| `roles/identity/` | Resolves the workstation user + home from the account database |
| `roles/base/` | Platform guards, apt foundation, git-lfs, Flathub remote |
| `roles/apt_mgmt/` | Shared package-availability mechanism (required fail / optional warn) |
| `roles/flatpak_mgmt/` | Shared typed-Flatpak availability mechanism |
| `roles/profile_state/` | Records applied profiles/modules for scoped verification |
| `roles/mise_runtime/` | Shared mise installation, policy, directories, and shell activation |
| `roles/toolchains/` | Legacy uv/Python/Node/npm/pnpm payload using mise-runtime |
| `roles/*/` | Other feature roles (developer, ai, gamedev, embedded, office, ...) |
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
- **profile_state** (role, invoked at the end of `profile.yml`, `module.yml`, and
  `workstation.yml`) — writes user-owned atomic schema-v2 `state.yml`, recording
  profiles and modules additively. Doctor and verify fall back to legacy
  `profiles.yml` when v2 is absent.

All playbooks load `group_vars/all.yml` explicitly via `vars_files` so variables
resolve independently of working-directory discovery.

## Profile/module-scoped verification

`verify` and `doctor` classify a required component as:

- a hard requirement only when one of its owning profiles/modules is in scope
  (explicit profile/module scope, else the manifest, else
  `base`), and
- `not_in_scope` (never fatal) when its owning profiles have not been applied.

The scope resolution lives in `roles/verify/tasks/main.yml` and
`scripts/doctor.sh` (`resolve_profiles`, `profile_in_scope`); both consume the
same `scripts/tool_inventory.yml` `profiles:` tags.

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

Ubuntu 24.04 and 26.04 (amd64) are supported. `roles/base` hard-fails when
the detected distribution/release/architecture is outside `supported_*` unless
`allow_unsupported_release` / `allow_unsupported_arch` is explicitly set, in
which case a prominent warning is printed. doctor/verify report platform status
with deterministic classifications. See `docs/platforms.md`.

## Compose

Compose projects are disposable dev services, always bound to `127.0.0.1`.
They never install database servers natively. See `docs/docker.md`.

## Validation gates

`scripts/preflight.sh` (`make preflight`) is the recommended no-change gate
(platform, syntax, pytest, profile-plan samples, Compose, external
URL/checksum policy). `scripts/release-readiness.sh` (`make release-readiness`)
reports the 12 release gates. `scripts/tool_inventory.yml` is the single shared
data source for doctor, verify, preflight, release-readiness, and the tests.
M1.4 adds independent `cad`, `electronics`, and `fpga` capabilities. `rf-design`
reuses `electronics` and `toolchains`; dependency resolution remains stable and
identity-first.
