# Ubuntu Workstation IaC

M1.9 adds the reusable `release-engineering` module for safe GitHub Releases,
Aminet, and itch.io workflows. See [release engineering](docs/release-engineering.md).

M1.8 adds reusable `virtualization`, `latex`, and `workstation-backup` modules. See [virtualization](docs/virtualization.md), [LaTeX](docs/latex.md), and [workstation backup](docs/workstation-backup.md). The backup feature exports repository-managed state only.

M1.7 provides `bbs-terminal`, `bbs-art`, and `bbs-developer` workflows for BBS
clients, ANSI/CP437 art, and SAUCE inspection. See
[`docs/bbs-development.md`](docs/bbs-development.md).

M1.6 adds a first-class `retro-developer` profile with real Amiga and C64 cross-build workflows. See [retro development](docs/retro-development.md).

M1.5 adds reusable `debugging`, `profiling`, `quality`, `security-dev`, and `reverse-engineering` modules. Plan one with `make module-plan MODULE=<name>`; see the five focused M1.5 documents under `docs/`.

M1.3 adds first-class `android`, `kubernetes`, `iac`, and `devcontainers`
modules. Plan with `make module-plan MODULE=<name>` and apply explicitly with
`make module MODULE=<name>`; see the focused documents under `docs/`.

[![CI](https://github.com/pgousdal/Ubuntu-Workstation-IaC/actions/workflows/ci.yml/badge.svg)](https://github.com/pgousdal/Ubuntu-Workstation-IaC/actions/workflows/ci.yml)

Reproducible Ubuntu workstation provisioning for software development, AI-assisted
coding, game development, visual novels, retro emulation, graphics, audio, video,
and embedded systems — driven by Ansible.

SDR tooling is intentionally excluded. Permanent database servers are never
installed natively; temporary local development databases may run through Docker
Compose and are stopped when not needed.

## Supported platforms

- Ubuntu 24.04 LTS and Ubuntu 26.04 LTS (amd64) — validated targets
- Other Ubuntu releases **fail** unless `allow_unsupported_release: true`
  (best-effort, unvalidated)
- Other architectures **fail** unless `allow_unsupported_arch: true`
  (best-effort)
- arm64 installers are provided by uv/mise where the vendor ships them, but amd64
  is the only architecture that is validated here

The canonical matrix and application-specific notes are in
[`docs/platforms.md`](docs/platforms.md).

## Profiles

M1.1–M1.9 capabilities are implemented. M1.10 hardening records source,
strict-checksum, runtime, and publication readiness separately. See the
[acceptance checklist](docs/milestones/M1-acceptance.md), [support
matrix](docs/support-matrix.md), and [runtime-validation matrix](docs/runtime-validation.md).
Required checksum blockers prevent a strict-source-ready claim; GUI, hardware,
VM boot, legal emulator runtime and real publication remain manual by design.

A **profile is a user workflow**; a **module is a reusable capability**.
Canonical metadata lives in `config/architecture.yml`, and plans are
deterministic and non-mutating.

Each profile automatically includes its prerequisites and always starts with the
`identity` role (user/home resolution). Running
`make profile PROFILE=<name>` works on a fresh machine without a prior full
install, and is idempotent. To preview a profile's resolved role list without
applying anything:

```bash
make profile-plan PROFILE=embedded
```

M1.2 provides four explicit language capability modules. `mise-runtime` is the
small shared manager prerequisite; legacy `toolchains` still supplies the full
M0 uv/Python/Node/npm/pnpm behavior:

```bash
make module-plan MODULE=core
make module-plan MODULE=mise-runtime
make module-plan MODULE=rust
make module MODULE=rust
make verify-module MODULE=rust
make module MODULE=core
make verify-module MODULE=core
```

See [`docs/modules.md`](docs/modules.md).

```bash
make profile PROFILE=base
make profile PROFILE=developer
make profile PROFILE=ai
make profile PROFILE=gamedev
make profile PROFILE=graphics
make profile PROFILE=pixelart
make profile PROFILE=audio
make profile PROFILE=video
make profile PROFILE=content_creator
make profile PROFILE=retro
make profile PROFILE=embedded
make profile PROFILE=documentation
make profile PROFILE=networking
make profile PROFILE=docker
make profile PROFILE=office
```

The `workstation.yml` playbook installs the union of all profiles.

## Full installation

Single command (bootstraps host dependencies, then provisions the machine):

```bash
./scripts/bootstrap.sh
```

Or split the steps (prepare host dependencies, then provision):

```bash
./scripts/bootstrap.sh --prepare-only
make apply
```

`make apply` is idempotent: re-running it makes no unnecessary changes.

## Bootstrap modes

```bash
./scripts/bootstrap.sh                 # deps + full provisioning (one step)
./scripts/bootstrap.sh --prepare-only  # deps only, prints next steps, exits 0
./scripts/bootstrap.sh --skip-deps     # provisioning only (assumes deps ready)
./scripts/bootstrap.sh --check         # syntax-check playbooks, make no changes
```

The bootstrap script verifies Ubuntu, installs only the minimum host dependencies,
fails with actionable messages on unsupported systems, and is safe to re-run.

## Validate before shipping

```bash
make preflight         # no-change gate: platform, syntax, pytest, profile-plan,
                       # compose, external URL/checksum policy (never modifies the host)
make check             # syntax + pytest + compose (if docker present) + diff
make check-compose     # docker compose config for every Compose project
make verify            # verify required components are installed (non-zero on failure)
make doctor            # scripted health check (non-zero on required missing)
make doctor-json       # deterministic machine-readable JSON health check
make verify-profile PROFILE=office   # scope verification to a single profile
make integration-test  # safe Ubuntu 24.04 + 26.04 container checks
make release-readiness # separated source/runtime/publication readiness (--json available)
make m110-audit        # deterministic architecture/platform/provenance evidence
```

Recommended phased sequence before applying anything to a real machine:

```bash
make preflight
make integration-test
make profile-plan PROFILE=base     # then developer, ai, ...
make dry-run
make profile PROFILE=base          # only after the gates above pass
make verify
```

`make apply` (the union of all profiles) is only recommended after each profile
has been validated individually.

Dry-run without touching the machine:

```bash
make dry-run
```

Run tests only:

```bash
make test
```

## Docker development services

Compose projects are disposable local development services bound to `127.0.0.1`.
They are **not production** configurations. See [`docs/docker.md`](docs/docker.md).

```bash
make compose PROFILE=databases
make compose PROFILE=ai
make compose-down PROFILE=databases
make compose-logs PROFILE=databases
make compose-config PROFILE=databases
make compose-reset PROFILE=databases   # also deletes named volumes (destructive)
```

**Docker group security:** the `docker` group grants effective root privileges.
Adding your user, `docker_add_user_to_group: true`, is a convenience only and is
disabled in CI. See [`docs/security.md`](docs/security.md).

## Post-install

After provisioning, log out and back in so shell hooks (`mise`, `direnv`,
`zoxide`) and the `docker` group membership take effect. See
[`docs/post-install.md`](docs/post-install.md) for the exact steps, including
`gh` and AI-CLI authentication.

## Design rules

- Ubuntu system Python is never modified.
- `uv` manages Python runtimes and isolated CLI tools (system Python untouched).
- Rust uses rustup; Go and Temurin Java/Maven/Gradle use mise; .NET 10 uses the
  Microsoft-documented Canonical Ubuntu channel. SDKMAN is not used. These four
  language modules are explicit opt-ins and do not change existing profiles.
- `mise` manages Node.js; `pnpm` is enabled through Corepack.
- `mise-runtime` owns only mise installation and shell activation. Go/Java use
  it directly; M0 profiles continue through `toolchains`, which depends on it.
- No `sudo npm install -g`; all Node tooling installs as the workstation user.
- External installers (uv, mise, arduino-cli) are downloaded with `get_url` from
  pinned official GitHub releases, never via `curl | sh`.
- External version policy: `present` by default (no downgrade/upgrade/reconcile);
  drift is reported, never actioned. `pinned`/`upgrade` modes reconcile. See
  `docs/external-tools.md`.
- External checksum policy: `sha256:hex` integrity checks, `dev-warn` default;
  `strict-fail` (or `external_checksums_required: true`) before releasing.
  Rust is implementation-ready in development warning mode, but its currently
  empty official rustup-init checksum makes it not strict-release-ready.
- Platform policy: Ubuntu 24.04 and 26.04 (amd64) are supported; other
  releases/architectures fail unless `allow_unsupported_*` is explicitly set.
- The workstation user/home are resolved from the account database, never
  assumed; provisioning refuses to run as root.
- Packages and Flatpaks use a **required-fail / optional-warn** availability
  model (no silent installs). Commercial/license-sensitive apps (e.g. Aseprite)
  are opt-in and disabled by default.
- Permanent databases are not installed natively.
- SDR software is excluded.
- Dialogic is project-scoped (see below).
- Optional niche applications use explicit, opt-in local artifacts.

See also [`docs/architecture.md`](docs/architecture.md).

## External installers and update policy

Pinned binaries:

| Tool | Source channel | Version variable | Update variable |
| --- | --- | --- | --- |
| uv | GitHub release (get_url) | `uv_version` | `uv_update` |
| mise | GitHub release (get_url) | `mise_version` | `mise_update` |
| Node.js | mise | `mise_node_version` | `mise_node_update` |
| uv CLI tools | uv tool | `uv_tools` | `uv_tools_update` |
| AI/Node CLIs | npm (as user) | `node_cli_packages` | `node_cli_force_update` |
| Claude Code | npm (as user) | `claude_code_version` | `claude_code_force_update` |
| arduino-cli | GitHub release (get_url) | `arduino_cli_version` | `arduino_cli_update` |

Add names to `*_update` lists (or bump the version) to upgrade on the next run.
The default `external_tool_version_mode: present` never upgrades/downgrades on
its own — drift is reported by `make doctor` / `make verify`. Use `pinned` or
`upgrade` to reconcile. Checksum policy: `sha256:hex` verification with
`dev-warn` by default; set `checksum_policy: strict-fail` (or
`external_checksums_required: true`) before releasing. See
[`docs/external-tools.md`](docs/external-tools.md).

## License

See [`LICENSE`](LICENSE).
M1.4 engineering capabilities are available as `cad`, `electronics`, `fpga`,
and `rf-design` modules. See `docs/modules.md`; SDR software is explicitly out
of scope.
