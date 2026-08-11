# Changelog

## Unreleased — M1.10.1

- Closed all 16 required external-artifact integrity blockers with official
  checksums, signed checksum metadata, or exact immutable source provenance.
- Corrected the actionlint amd64 asset name and moved Trivy from the unavailable
  v0.65.0 endpoint to the official signed v0.70.0 release.
- Added semantic offline ledger validation, optional read-only live metadata
  verification, strict CI coverage, and the honest
  `COMPLETE_WITH_MANUAL_RUNTIME_VALIDATION` M1 classification.

## Unreleased — M1.10

- Added repository-wide architecture/ownership/provenance consistency evidence,
  an external artifact checksum classification ledger, and strict blocker report.
- Separated development, strict-source, runtime-validation, and project
  publication readiness so an unprovisioned host cannot falsify source status.
- Expanded all-module plan coverage, bounded integration phases, CI timeout
  protection, recovery guidance, acceptance and support/runtime/reproducibility
  matrices while preserving every M1 safety boundary.

## Unreleased — M1.9

- Add canonical versions, contained staging, manifests/checksums, explicit
  GitHub/Aminet/itch.io publication, and non-secret local records.

## Unreleased — M1.8

- Add safe Ubuntu-archive VirtualBox, curated TeX Live and documentation composition, plus allowlist-only state export, archive verification, and restore planning.

- M1.7: add BBS clients, ANSI/CP437/SAUCE tooling, original fixtures, and the
  `bbs-developer` profile with safe manual/local-artifact fallbacks.

## M1.6

- Added `amiga-dev`, `c64-dev`, and `retro-debugging` modules and the `retro-developer` profile.
- Added ROM-free sample builds, templates, bounded FS-UAE/VICE helpers, provenance and legal-artifact policy.

## Unreleased

- Add M1.5 debugging, profiling, quality, defensive security-development, and reverse-engineering modules with scoped verification, isolated environments, and safe fixtures.

- Implement M1.3 Android command-line, Kubernetes client, OpenTofu-first IaC,
  and Dev Container modules with module-scoped verification and safety gates.
- Expose the existing Docker role as reusable `docker-runtime` while preserving
  the legacy Docker profile.

## Unreleased (M1.2)

- Isolated mise installation and activation in the narrow `mise-runtime`
  capability. Go and Java no longer pull the legacy Python/Node `toolchains`
  payload; existing M0 profiles and legacy `toolchains` state remain compatible.
- Release readiness now separates Rust implementation/development readiness
  from strict checksum completeness without weakening strict-fail behavior.
- Implemented identity-first `rust`, `go`, `java`, and `dotnet` modules with
  centralized runtime/version/provenance metadata and module-scoped inventory.
- Added staged rustup, mise-managed Go/Temurin/Maven/Gradle, and .NET 10 from
  the Microsoft-documented Canonical Ubuntu channel for 24.04 and 26.04.
- Added static policy tests, deterministic module plans, documentation, and
  tiny MIT-licensed build smoke fixtures. No runtime was installed on the host.

### M1.1 foundation

- Validated Ubuntu 26.04 amd64 alongside 24.04, including all managed archive
  packages, official components, Docker CE suites, Flatpak host behavior, and
  the existing user-scoped runtime layer; no M1.2 payloads were added.
- Added deterministic platform classifications, per-release package override
  metadata, dual-release integration fixtures, and platform support docs.
- Corrected M1.1 state documentation to include module application callers and
  profile/module-scoped verification.

- Added canonical profile/module metadata, deterministic planning, and module
  plan/apply/verify interfaces without adding M1 application payloads.
- Added atomic applied-state schema v2 and non-destructive M0 state migration.
- Extended doctor, verify, preflight, CI, tests, and documentation for modules.

## 0.2.2 - unreleased (M0.2.2)

Final M0.2 cleanup: LibreOffice (office profile), profile-scoped verification,
identity fallback model, and doc/CI polish.

### New profile: office (LibreOffice)

- Added `office` to `profile_roles` (`identity, base, office`) and to the
  selectable profiles / documentation.
- New `roles/office` installs LibreOffice from the **official Ubuntu archive**
  only (no PPA, no external installer), through the shared `apt_mgmt`
  required-fail / optional-warn mechanism.
- `office_packages` (required): `libreoffice` metapackage (Writer/Calc/Impress/
  Draw/Math/Base + python3-uno), `libreoffice-gtk3`, `libreoffice-gnome`,
  `libreoffice-help-en-us`, `libreoffice-l10n-en-gb`, `libreoffice-l10n-nb`.
- `office_packages_optional` (optional): `libreoffice-l10n-nn`, `myspell-nb`,
  `myspell-nn`. `libreoffice-help-nb` is not in the 24.04 archive and is
  intentionally excluded (English help is used).
- `scripts/tool_inventory.yml` gained the `libreoffice` required check tagged
  `profiles: [office]`; preflight/integration-test now cover office.

### Profile-scoped verification

- New `roles/profile_state` writes an atomic, user-owned manifest
  (`~/.local/state/ubuntu-workstation-iac/profiles.yml`) at the end of every
  successful `profile`/`workstation` run. It is additive across runs.
- `roles/verify` now scopes required components to the applied profiles
  (`verify_scope_profiles` override > manifest > `base`). Components from
  unapplied profiles are reported `not_in_scope` and never fatal.
- `scripts/doctor.sh` gained `--profile=X`, `resolve_profiles`,
  `profile_in_scope`, and the `not_in_scope` classification.
- New `make verify-profile PROFILE=<name>` target.

### Identity / cleanup

- Replaced the provisional `/home/<user>` fallback with an explicit
  four-variable identity model (`workstation_user_override`,
  `workstation_provisional_user`, `workstation_user`, `workstation_home`);
  home is only ever resolved from `getent passwd`.
- README design-rules section deduplicated; troubleshooting section re-ordered;
  release-readiness now parses the CI job name and clearly reports missing
  external checksums (release policy documented in `docs/external-tools.md`).

## 0.2.1 - unreleased (M0.2.1)

Optionality, verification, and release-readiness cleanup: stricter platform and
version policy, enriched Flatpak model with an opt-in Aseprite, shared
doctor/verify classifications, and new preflight/release-readiness gates.

### Optionality / commercial apps

- Flatpak entries are now enriched (`id`, `name`, `profile`, `enabled`,
  `required`, `license_sensitive`, `fallback`). Disabled apps are never queried,
  installed, or verified as failing.
- Aseprite (`org.aseprite.Aseprite`) is commercial and license-sensitive: it is
  **disabled by default** (`enabled: false`) and only installed after explicit
  opt-in. Free alternatives LibreSprite and Pixelorama remain installed by the
  pixelart profile.
- Godot Mono (`GodotSharp`) stays optional and is documented as a
  community-maintained, experimental build; a future `dotnet` role is noted but
  not shipped.

### Verification / doctor classifications

- `verify_flatpak_apps` now carries the full enriched structure (not just ids),
  and `scripts/tool_inventory.yml` gained `flatpaks:` and `platform:` sections —
  the single shared data source for doctor, verify, preflight, release-readiness
  and the tests.
- doctor/verify classify Flatpaks with eight statuses: installed_required,
  installed_optional, missing_required, missing_optional, disabled,
  unavailable_on_remote, unsupported_on_platform, license_sensitive_opt_in.
- Versioned external channels (uv, mise, node, arduino-cli) are classified as
  matching / older / newer / unknown with update availability reported only when
  checked.

### Version + checksum policy

- `external_tool_version_mode` (present | pinned | upgrade). Default `present`:
  no downgrade/upgrade/reconcile, drift is reported only. `pinned` reconciles and
  `make verify` fails on drift.
- `checksum_policy` (dev-warn | release-warn | strict-fail) +
  `external_checksums_required`. strict mode fails **before** download when a
  checksum is empty. Checksums accept bare hex or `sha256:hex`. New shared
  `roles/checksum_policy`.

### Platform policy

- `allow_unsupported_release: false` added; the `base` role now **fails** on any
  release outside 24.04 (and any architecture outside amd64) unless explicitly
  overridden, with a prominent warning when overridden.

### Package availability audit

- Audited: raw `ansible.builtin.apt` is now limited to `apt_mgmt` plus the two
  documented exceptions (Docker official repo, local-DEB Pinokio). Enforced by
  tests.

### Preflight + release-readiness

- New `make preflight` (`scripts/preflight.sh`): no-change gate covering
  platform, shell + playbook syntax, pytest, profile-plan samples, Compose, and
  external URL/checksum policy.
- New `make release-readiness` (`scripts/release-readiness.sh`): 12-point
  report, machine-readable with `--json`, non-zero when not release-ready.
  Disabled Aseprite and optional LDtk are not gates.

### CI / status

- CI job renamed (`Static validation`), covers all four playbooks, and adds a
  newline-at-EOF check plus the preflight external-policy step. README gained the
  CI badge. Every text file now ends with exactly one newline.

### Testing

- Suite expanded from 55 to 87 tests covering the enriched Flatpak model,
  Aseprite opt-in, shared-inventory consistency, version/checksum policy,
  platform overrides, the package audit, preflight/release-readiness, CI
  coverage, and newline-at-EOF.

### Documentation

- Updated README, AGENTS.md, and docs: architecture, flatpak, external-tools,
  release-checklist, testing, profiles, post-install, troubleshooting,
  godot-dialogic.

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
## M1.4

- Added CAD, electronics, FPGA, and RF-design modules with scoped verification,
  package audits, safe examples, and explicit SDR/programming exclusions.
