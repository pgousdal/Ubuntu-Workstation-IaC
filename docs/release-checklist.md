# M1 source release checklist

- [ ] Git worktree contains only reviewed source changes; `git diff --check` passes.
- [ ] `make check`, `make check-compose`, `make preflight`, and both-release `make integration-test` pass.
- [ ] Every implemented profile/module plan passes; no plan mutates the host.
- [ ] `make release-readiness` reports each readiness dimension independently.
- [ ] `make m110-audit-strict` has no required checksum blocker; do not weaken policy.
- [ ] Acceptance, support, runtime evidence, reproducibility and changelog docs are current.
- [ ] Secret, proprietary payload, ROM, VM-data, generated-junk, and hidden-publication scans pass.
- [ ] Hardware/GUI/manual checks are recorded as manual or skipped, never passed by implication.
- [ ] No tag, GitHub Release, Aminet upload, or itch.io push occurs during this checklist.

Workstation source readiness and project publication readiness are separate.
For projects: plan, stage, validate, review, authenticate manually, explicitly
approve one target, then inspect its local record.

M1.8 readiness covers virtualization, LaTeX, workstation backup, and documentation separately. Disabled Extension Pack is normal.

M1.7 gates cover plans, fixtures, pins, capability metadata, and explicit
checksum/manual blockers. Public BBS connectivity is never required.

- Validate Amiga source revision/version/license metadata, disabled restricted artifacts, C64 fixtures, monitor helpers, ROM-name/URL scans, and bounded emulator policy.

- Validate all five M1.5 plans, scoped inventory, 24.04/26.04 audit, fixtures, environment separation, strict checksum blockers, and disabled proprietary/offensive defaults.
- Do not require unrestricted perf, vulnerability databases, process attachment, binary execution, or GUI launch.

- Confirm all M1.3 plans and tool owners match the canonical registry.
- Confirm license-sensitive and mutation-capable options remain off by default.
- Treat absent artifact hashes as strict-release blockers; never invent them.

Use this checklist before tagging a release. Each item is automated where
possible (`make check`, `make preflight`, and `make release-readiness` cover the
static gates).

## Static validation

- [ ] `make check` passes (pytest, all playbook syntax, `bash -n`, Compose
      config, `git diff --check`).
- [ ] `make check-compose` passes with Docker present.
- [ ] `make preflight` passes (platform inspection, shell syntax, playbook
      syntax, pytest, profile-plan samples, Compose config, external
      URL/checksum policy — no host changes).
- [ ] `make integration-test` passes (Ubuntu 24.04 and 26.04 containers,
      all managed package availability, identity, all plans, and playbook
      syntax).
- [ ] `make release-readiness` reports development, strict-source, runtime and
      project-publication readiness independently. Its checksum section lists
      which required external checksums are still missing — add official `sha256:hex`
      values before a strict release.
- [ ] `make verify` and `make verify-profile PROFILE=<sample>` scope correctly:
      components from unapplied profiles are reported `not_in_scope`, not failed.
- [ ] No trailing blank lines / newline issues in text files
      (`test_all_text_files_end_with_single_newline`).
- [ ] No secrets committed (`test_no_secrets_committed`, `.env.example` scan).

## Provisioning correctness

- [ ] Every profile still starts with `identity` and resolves the correct
      non-root user/home (`make profile-plan PROFILE=<x>` for a sample).
- [ ] Platform policy is strict: only Ubuntu 24.04 and 26.04 (amd64) by default;
      `allow_unsupported_release` / `allow_unsupported_arch` overrides fail
      closed with a prominent warning (`docs/architecture.md`).
- [ ] All `apt` packages are required-or-optional via `roles/apt_mgmt`; no
      silent skips. Raw `apt` only in the shared role and the two documented
      exceptions (Docker repo, local-DEB Pinokio).
- [ ] All Flatpaks use the enriched typed model (`id`, `name`, `profile`,
      `enabled`, `required`, `license_sensitive`, `fallback`); LDtk (not on
      Flathub) stays optional with a fallback; Aseprite is disabled by default
      (commercial, license-sensitive).
- [ ] External tools are pinned with an official URL and `get_url`;
      `external_tool_version_mode` defaults to `present`; opt-in tools default
      off.
- [ ] Checksum policy is satisfied: before releasing set `checksum_policy:
      strict-fail` (or `external_checksums_required: true`) and real
      `sha256:hex` checksums for uv/mise/arduino-cli — never invented values.
- [ ] Embedded/arduino-cli/udev toggles default to off.
- [ ] Docker compose projects: project name, restart policy, healthchecks,
      named volumes, `.env.example`, `127.0.0.1` binding.

## Doctor / verify

- [ ] `scripts/tool_inventory.yml` matches what roles install
      (`test_doctor_tools_match_inventory`, `test_versioned_routes_are_pinned_and_match`).
- [ ] `scripts/tool_inventory.yml` `flatpaks:` section matches the typed lists
      in `group_vars/all.yml` (`test_tool_inventory_flatpaks_match_group_vars`).
- [ ] `scripts/doctor.sh --json` output is valid, deterministic JSON and exits
      non-zero when required tools are missing.

## Docs / release artifacts

- [ ] `CHANGELOG.md` updated with the new version entry.
- [ ] `README.md` target list, supported-platforms matrix, external-tools
      table, and CI badge match the current Makefile and `group_vars/all.yml`.
- [ ] `docs/*` reflect current behavior (architecture, packages, flatpak,
      external-tools, embedded, testing, docker, profiles, post-install).
- [ ] `AGENTS.md` still matches the conventions used by the repository.
- [ ] `git status --short` shows only intended changes; `git diff --check` clean.

## Deployment smoke test

- [ ] On real Ubuntu 24.04 and 26.04 (amd64) machines: `make profile PROFILE=base` then
      `make verify` both succeed.
- [ ] Re-run the same profile; no unnecessary changes (idempotence).
- [ ] All four `language_runtimes` entries have pins, provenance, platform
      support, inventory ownership, and a smoke fixture.
- [ ] No SDKMAN, `@latest`, root Cargo/Go install, or remote installer pipe.
- [ ] Rustup checksum is populated before enabling strict checksum policy.
      Obtain it only from authoritative Rust distribution metadata for the
      exact configured target URL and record it as `sha256:<64 hex>`.
      Preview this gate without editing configuration with
      `CHECKSUM_POLICY_OVERRIDE=strict-fail make release-readiness`.
- [ ] `mise-runtime` is the sole mise installer/activation owner; Go and Java
      plans do not include the legacy `toolchains` payload.
- Confirm all four M1.4 module plans, fixtures, Ubuntu package audit, isolated
  scikit-rf environment metadata, and the no-SDR/no-programming guards.
