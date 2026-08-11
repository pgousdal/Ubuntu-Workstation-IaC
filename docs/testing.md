# Testing

M1.9 builds an original local LhA fixture and mocks GitHub, FTP, and Butler
boundaries. Tests never contact or mutate publishing services.

M1.8 uses fake homes for security tests, builds only the repository LaTeX fixture, and never boots a VM or loads host kernel modules.

`make bbs-art-check` validates original ANSI/CP437/SAUCE fixtures without GUI,
network, transfer, or serial access; visual correctness remains manual.

M1.6 CI builds open C64 and legal freestanding Amiga fixtures where toolchains are available. Emulator checks are opt-in, isolated, and timeout-bounded; absent runtime material is `SKIPPED`, never passed.

M1.5 fixtures are source-only, bounded, and redistributable. CI may compile them and scan only explicit fixtures; it must not attach/profile processes, scan arbitrary repositories/images, refresh databases, execute foreign binaries, or open GUIs.

M1.3 coverage validates plans, closure, official URLs, safe defaults, inventory
ownership, and Dev Container JSON fixtures. It never accepts Android licenses,
launches an emulator, contacts a cluster, executes IaC, or builds a container.

Architecture-only checks are non-destructive:

```bash
python3 scripts/workstation_arch.py validate --json
make profile-plan PROFILE=developer
make module-plan MODULE=core
make module-plan MODULE=mise-runtime
make module-plan MODULE=rust
make module-plan MODULE=go
make module-plan MODULE=java
make module-plan MODULE=dotnet
make preflight
```

Preflight covers schemas, references, cycles, statuses, plans, migration, and
playbook mappings. Planning never writes state.

Four test/validation tiers are provided. The **static** tier runs anywhere; the
**preflight** tier adds no-change runtime checks; the **integration** tier
requires Docker and never touches the host machine; the **release-readiness**
tier reports the 12 release gates.

## Static tier (`make check`)

Runs the pytest suite, all playbook syntax checks, shell `bash -n`, Compose
`config` for every project, and `git diff --check`.

```bash
make check
```

The pytest suite covers:

- YAML/playbook/shell syntax,
- profile dependency model (roles exist, terminal role matches, no duplicates,
  every profile starts with `identity`),
- identity/platform variables (including `allow_unsupported_release`),
- enriched Flatpak model (name/enabled/license_sensitive), the LDtk ID fix, and
  the Aseprite opt-in/disabled policy,
- the shared `tool_inventory.yml` data source: its `flatpaks:` and `platform:`
  sections stay in sync with `group_vars/all.yml`, and its versioned-tool pins
  match the version variables,
- version-mode (`present`/`pinned`/`upgrade`) and checksum policy
  (`dev-warn`/`release-warn`/`strict-fail`) configuration and guards,
- the 24.04/26.04 package audit, release overrides, required components, and
  external repository declarations,
- shared `apt_mgmt` / `flatpak_mgmt` usage,
- OBS plugin contract completeness,
- Compose project hygiene and `127.0.0.1` binding,
- Makefile target presence (including `preflight` and `release-readiness`),
- doctor/verify shared inventory correspondence, the 8-class Flatpak
  classification, deterministic `--json`, and version drift classification,
- profile/module-scoped verification: the `office` profile, typed office package
  lists, `doctor.sh --profile=`, the `verify` role's `verify_scope_profiles` /
  `verify_not_in_scope` plumbing, the `profile_state` manifest role, and the
  identity fallback model (no hardcoded `/home/<user>`),
- CI coverage (named job, all profile/module playbooks, newline-at-EOF check, preflight),
- newline-at-EOF for every text file,
- policy guards (no SDR, no native DB servers, no `curl | sh`, no secrets).

## Preflight tier (`make preflight`)

```bash
make preflight
```

A no-change gate to run before provisioning a machine. It checks platform
support (Ubuntu release/arch vs policy), shell syntax, all profile/module playbook
syntax checks, the pytest suite, `profile-plan` for base/developer/ai/office,
Compose `config` (when Docker is present), and the external installer URL +
checksum policy. It never provisions or modifies the host.

## Integration tier (`make integration-test`)

```bash
make integration-test
```

This is a **safe** containerized check:

1. validates every Compose project with `docker compose config` (nothing is
   started),
2. starts throwaway `ubuntu:24.04` and `ubuntu:26.04` containers,
3. installs `ansible-core` + `pyyaml` inside it,
4. creates a non-root test user and runs the `identity` role, asserting the
   home directory resolves from the account database,
5. checks that every managed package resolves in each Ubuntu archive,
6. runs `profile_plan` for every selectable profile,
7. syntax-checks every playbook.

No host package is installed, no group membership is changed, and the container
is removed afterwards. This is the recommended way to validate the playbooks on
both supported baselines before provisioning a physical machine.

## Release-readiness tier (`make release-readiness`)

```bash
make release-readiness           # human-readable 12-item report
make release-readiness --json    # machine-readable report
```

Reports platform, required/optional components, disabled commercial apps,
checksum policy, external-version drift, CI workflow, Compose validation, git
state, missing local artifacts, login/logout requirements, and pending
authentication. Exits non-zero when not release-ready. Disabled Aseprite and
optional LDtk are intentionally **not** gates.

## Recommended phased sequence

```bash
make preflight               # no-change static + runtime gates
make integration-test        # containerized Ubuntu 24.04 + 26.04 checks
make profile-plan PROFILE=base     # (also developer, ai, office, ...) resolve roles
make dry-run                 # check-mode, no changes (needs sudo)
make profile PROFILE=base    # then developer, ai, embedded, ... on the machine
make verify                  # confirm required components are present
make verify-profile PROFILE=office  # scope verification to one profile
```

`make apply` (the full union playbook) is only recommended after the profiles
above have each been validated.

## Not covered here

Full end-to-end provisioning (apt/Flatpak installs, become escalation) requires
an interactive sudo session on the target machine and is intentionally not run
in CI. After provisioning a machine, confirm with `make verify` and
`make doctor`.

## CI

`.github/workflows/ci.yml` runs static validation and isolated integration in a
24.04/26.04 target matrix. It never provisions a desktop.
Language smoke fixtures live in `examples/languages`. Static tests validate all
four; build commands run only when the corresponding runtime is already
available or in a disposable runtime test. Normal CI does not download all four
SDKs.

Architecture tests also preserve legacy `toolchains` state without rewriting
it, verify fresh Go/Java closures include `mise-runtime`, and enforce one mise
installer/activation owner. Rust readiness tests keep development warning mode
separate from strict checksum completeness.
# M1.4 fixtures

Small ngspice, Verilog, VHDL, and scikit-rf fixtures are repository-owned and
hardware-independent. Tests run only when their tools are already available;
no GUI or programmer is launched.
