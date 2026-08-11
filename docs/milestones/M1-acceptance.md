# M1 acceptance and evidence

Status date: 2026-08-11. The canonical intent remains
`docs/milestones/M1-universal-workstation.md`; this document classifies it
without rewriting that intent.

## Source acceptance

- [x] Profiles/modules, deterministic identity-first plans, cycle rejection and duplicate collapse — implemented (`pytest -q`, `make preflight`).
- [x] M0 and early-M1 state migration, including legacy `toolchains` without inferred `mise-runtime` — implemented (`tests/test_architecture.py`).
- [x] Rust, Go, Java and .NET modules with canonical runtime ownership — implemented (`tests/test_languages.py`).
- [x] Android CLI with user ownership and no default license/emulator/AVD action — implemented (`tests/test_m13.py`).
- [x] Kubernetes client and IaC provisioning without external mutation — implemented (`tests/test_m13.py`).
- [x] Dev Containers depend on Docker and do not build automatically — implemented (`tests/test_m13.py`).
- [x] CAD/electronics/FPGA/RF-design with no SDR payload — implemented (`tests/test_m14.py`, `make preflight`).
- [x] Debugging/profiling/quality/security-development/reverse-engineering boundaries — implemented (`tests/test_m15.py`).
- [x] Amiga/C64/retro-debugging legal build contracts — implemented with documented limitation: C64 is container validated; Amiga GCC runtime is manual (`tests/test_m16.py`, `make integration-test`).
- [x] BBS terminal/art fixtures and first-class `bbs-developer` profile — implemented with GUI/manual limitation (`tests/test_m17.py`).
- [x] VirtualBox, LaTeX, documentation and allowlist backup — implemented with VirtualBox manual limitation (`tests/test_m18.py`).
- [x] Explicit staged GitHub/Aminet/itch.io release flows — implemented; real publication intentionally not applicable to CI validation (`tests/test_m19.py`).
- [x] Ubuntu 24.04 and 26.04 amd64 policy/package audit — implemented (`config/platform.yml`, `make integration-test`).
- [x] Canonical tool ownership and doctor/verify scope — implemented (`scripts/tool_inventory.yml`, `tests/test_architecture.py`, `tests/test_m110.py`).
- [x] External provenance ledger and checksum classification — implemented (`make m110-audit`).
- [x] CI, preflight, examples, legal/proprietary and security invariants — implemented (`make check`, `make preflight`).
- [x] Recovery, support, reproducibility, security and runtime evidence documentation — implemented (focused M1 docs).

## Readiness distinctions

- [x] `development_ready` — source/configuration/platform gates can pass on an unprovisioned host.
- [x] `strict_source_release_ready` — all required external artifacts have authenticated official checksum or immutable-source provenance; `make m110-audit-strict` reports zero blockers.
- [ ] `runtime_validation_complete` — GUI, hardware, VirtualBox boot, legal emulator runtimes and real-host idempotence remain manual.
- [ ] `project_publication_ready` — intentionally project-, authentication-, staging- and approval-specific; never a workstation source claim.

## Required release commands

Run and retain results for `make check`, `make preflight`, `make
integration-test`, `make check-compose`, `make release-readiness`,
`CHECKSUM_POLICY_OVERRIDE=strict-fail make release-readiness`, all profile/module
plans, safe fixtures, and `git diff --check`. A skipped runtime check must remain
unchecked and state why.

M1 completion classification is `COMPLETE_WITH_MANUAL_RUNTIME_VALIDATION`.
Source/configuration acceptance is complete; runtime and publication checks
listed above remain explicitly incomplete and are not implied passes.
