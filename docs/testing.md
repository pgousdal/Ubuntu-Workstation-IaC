# Testing

Two test tiers are provided. The **static** tier runs anywhere; the
**integration** tier requires Docker and never touches the host machine.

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
- identity/platform variables,
- Flatpak typed model and the LDtk ID fix,
- shared `apt_mgmt` / `flatpak_mgmt` usage,
- pinned-version policy and opt-in defaults,
- OBS plugin contract completeness,
- Compose project hygiene and `127.0.0.1` binding,
- Makefile target presence and compose-profile guard,
- doctor/verify shared inventory correspondence and deterministic `--json`,
- policy guards (no SDR, no native DB servers, no `curl | sh`, no secrets).

## Integration tier (`make integration-test`)

```bash
make integration-test
```

This is a **safe** containerized check:

1. validates every Compose project with `docker compose config` (nothing is
   started),
2. starts a throwaway `ubuntu:24.04` container,
3. installs `ansible-core` + `pyyaml` inside it,
4. creates a non-root test user and runs the `identity` role, asserting the
   home directory resolves from the account database,
5. runs `profile_plan` for every selectable profile,
6. syntax-checks every playbook.

No host package is installed, no group membership is changed, and the container
is removed afterwards. This is the recommended way to validate the playbooks on
a real Ubuntu 24.04 baseline before provisioning a physical machine.

## Not covered here

Full end-to-end provisioning (apt/Flatpak installs, become escalation) requires
an interactive sudo session on the target machine and is intentionally not run
in CI. After provisioning a machine, confirm with `make verify` and
`make doctor`.

## CI

`.github/workflows/ci.yml` runs the static tier only (shell syntax, Ansible
syntax for all four playbooks, pytest, Compose `config`, whitespace). It never
provisions a desktop.