# AGENTS.md

- Read `docs/milestones/M1-universal-workstation.md` completely before changing
  M1 behavior. M1 is scope-frozen: do not begin M2 or add new product areas.
- Use official channels and never commit secrets, credentials, proprietary
  payloads, ROMs, SDKs, VM data, copied scene art, or private user state.
- Report static, container, host, GUI, hardware, authentication and publication
  validation separately. A skipped/manual runtime check is never a pass.

- M1.9 provisioning, doctor, verify, preflight, ordinary CI, and tests never
  publish. GitHub, Aminet, and itch.io publication is staged, validated,
  explicitly approved, target-specific, non-secret, and recorded locally.

- M1.8 virtualization never inventories or mutates VMs and never weakens Secure Boot or accepts Extension Pack licensing. Backup is allowlist-only, local, conflict-safe, and excludes secrets, VM data, and proprietary artifacts.

- M1.7 BBS provisioning never connects to BBS hosts, accesses serial devices,
  imports phonebooks, launches GUIs, or installs a BBS server. Unverifiable
  Linux releases remain disabled manual/local-artifact contracts.

- M1.6 retro builds remain ROM/NDK-free by default. Emulator automation is isolated and bounded; restricted Amiga material uses disabled local-artifact contracts.

- M1.5 analysis modules never attach to processes/devices, weaken perf policy, scan arbitrary inputs, refresh vulnerability databases, sign, or install proprietary/offensive tooling. Their Python environments remain isolated.

- Keep provisioning idempotent; re-running a profile must be a no-op.
- Never modify Ubuntu's system Python.
- Never use root-level global npm installs; all Node tooling goes to the
  workstation user.
- Never use unguarded `curl | sh`; external installers use `get_url` from pinned
  official releases with an optional SHA-256 check.
- Pin external tool versions in `group_vars/all.yml`; provide an explicit
  `*_update` toggle rather than always installing latest. Respect
  `external_tool_version_mode` (present/pinned/upgrade): the default `present`
  mode must never downgrade/upgrade/reconcile — drift is reported only.
- Never invent a checksum. External checksums are `sha256:hex` (or bare hex);
  under `checksum_policy: strict-fail` / `external_checksums_required: true` an
  empty checksum must fail BEFORE download.
- Platform policy is strict: only Ubuntu 24.04 and 26.04 (amd64) by default. New
  release/arch handling must fail unless `allow_unsupported_release` /
  `allow_unsupported_arch` is explicitly set, and print a prominent warning when
  overridden.
- Never add SDR software to this repository.
- Never install PostgreSQL, MariaDB, or Redis as native services; provide only
  containerized Compose profiles bound to 127.0.0.1.
- Every Compose project needs a project name, a restart policy, healthchecks
  where the image supports them, named volumes, and a `.env.example` (never
  commit secrets).
- Prefer official repositories and versioned artifacts; never guess an unofficial
  download URL.
- Never guess a Flatpak app ID: keep the enriched `*_flatpak_apps` lists in
  `group_vars/all.yml` (id, name, profile, enabled, required,
  license_sensitive, fallback) and let `flatpak remote-info` determine
  availability. Disabled apps are never queried/installed/verified as failing.
  LDtk (`io.ldtk.LDtk`) is not on Flathub, so it stays optional with a fallback.
  Aseprite is commercial/license-sensitive: it stays disabled and opt-in.
- Dialogic must be installed inside a selected Godot project.
- Add verification coverage for every installed tool: keep
  `scripts/tool_inventory.yml` in sync with what the roles install and with
  `group_vars/all.yml` (its `flatpaks:` and `platform:` sections and the
  `expected_version` pins). Keep `scripts/doctor.sh` and the `verify` role
  consuming that single inventory with the same classification strings.
- Every profile must start with the `identity` role (resolves the workstation
  user/home from the account database and refuses provisioning as root without
  an override). Never assume the home directory is `/home/<user>`; resolve it
  from `getent passwd`.
- Verification is profile/module-scoped: `roles/profile_state` writes atomic,
  additive, user-owned schema-v2 `state.yml`. Components are required only
  when a profile/module owner is in scope; otherwise they are `not_in_scope`.
  Keep inventory ownership synchronized with the canonical registry.
- Packages/Flatpaks use a required-fail / optional-warn availability model via
  `roles/apt_mgmt` and `roles/flatpak_mgmt`; no silent installs. Raw
  `ansible.builtin.apt` is only allowed in `apt_mgmt` plus the documented
  exceptions (Docker official repo in `docker`, local-DEB Pinokio in `ai`).
- Every playbook loads `group_vars/all.yml` explicitly via `vars_files`.
- Profiles/modules resolve through `config/architecture.yml`; keep the M0
  `profile_roles` view equivalent and every resolved plan identity-first.
- Profiles are workflows and modules reusable capabilities. Keep
  `config/architecture.yml` canonical and `profile_roles` resolver-equivalent.
  Planned/disabled modules are never installable. Schema-v2 state migration
  preserves legacy profiles without inferring modules.
- Run `make check` (or at least `make check` + `make check-compose`) before
  committing; run `make integration-test` after structural changes to roles or
  playbooks. `make preflight` is the recommended no-change gate before any real
  provisioning, and `make release-readiness` reports the release gates.
- Language runtime metadata is canonical in `language_runtimes`; Rust uses
  rustup, Go/Java/Maven/Gradle use mise, .NET uses the supported Canonical
  Ubuntu channel, and SDKMAN remains forbidden.
- `mise-runtime` is the sole owner of mise installation and activation;
  `toolchains` depends on it and retains the legacy uv/Python/Node payload.
- M1.3 roles remain client/tooling only: no Android license acceptance by
  default, kubeconfig mutation, cluster creation, IaC execution, credential
  configuration, or automatic Dev Container builds.
- M1.4 engineering modules must remain SDR-free; FPGA provisioning and checks
  install tools only and never enumerate or program hardware.
