# Release checklist

Use this checklist before tagging a release. Each item is automated where
possible (`make check` covers the static gates).

## Static validation

- [ ] `make check` passes (pytest, all playbook syntax, `bash -n`, Compose
      config, `git diff --check`).
- [ ] `make check-compose` passes with Docker present.
- [ ] `make integration-test` passes (Ubuntu 24.04 container, identity role,
      profile-plan for all profiles, playbook syntax).
- [ ] No trailing blank lines / newline issues in YAML (`test_all_yaml_files_end_with_newline`).
- [ ] No secrets committed (`test_no_secrets_committed`, `.env.example` scan).

## Provisioning correctness

- [ ] Every profile still starts with `identity` and resolves the correct
      non-root user/home (`make profile-plan PROFILE=<x>` for a sample).
- [ ] `workstation_user_override` is documented in `inventory/localhost.yml`.
- [ ] All `apt` packages are required-or-optional via `roles/apt_mgmt`; no
      silent skips.
- [ ] All Flatpaks use the typed model with a valid Flathub ID and correct
      `required` flag; LDtk (not on Flathub) stays optional with a fallback.
- [ ] External tools are pinned with an official URL and `get_url`; opt-in
      tools default off.
- [ ] Embedded/arduino-cli/udev toggles default to off.
- [ ] Docker compose projects: project name, restart policy, healthchecks,
      named volumes, `.env.example`, `127.0.0.1` binding.

## Doctor / verify

- [ ] `scripts/tool_inventory.yml` matches what roles install
      (`test_doctor_tools_match_inventory`).
- [ ] `scripts/doctor.sh --json` output is valid, deterministic JSON and exits
      non-zero when required tools are missing.

## Docs / release artifacts

- [ ] `CHANGELOG.md` updated with the new version entry.
- [ ] `README.md` target list, supported-platforms matrix, and external-tools
      table match the current Makefile and `group_vars/all.yml`.
- [ ] `docs/*` reflect current behavior (architecture, packages, flatpak,
      external-tools, embedded, testing, docker, profiles).
- [ ] `AGENTS.md` still matches the conventions used by the repository.
- [ ] `git status --short` shows only intended changes; `git diff --check` clean.

## Deployment smoke test

- [ ] On a real Ubuntu 24.04 (amd64) machine: `make profile PROFILE=base` then
      `make verify` both succeed.
- [ ] Re-run the same profile; no unnecessary changes (idempotence).