# Reproducibility and provenance

M1 aims for reproducible intent and auditable inputs. It does not claim that
every upstream package manager produces byte-identical installations forever.

- Ubuntu packages come from official 24.04/26.04 archive components. The
  machine-readable release/package audit is `config/platform.yml`.
- Direct external artifacts are versioned in `group_vars/all.yml` and recorded
  with owner, source, architecture, immutable locator, integrity state, and
  license/provenance notes in `config/external_artifacts.yml`.
- Amiga GCC and SyncTERM use exact source commits. Their Git identities are the
  integrity anchors; restricted SDK/ROM material is neither fetched nor copied.
- mise, uv, npm, Cargo, Go modules and isolated PyPI environments delegate part
  of dependency resolution to their package ecosystems. Pins improve repeatable
  intent but are not a byte-for-byte guarantee without lock/vendor metadata.
- Typed local-artifact contracts cover proprietary or redistribution-sensitive
  inputs. They are disabled by default and absent from source control.
- Butler is pinned to the exact official Broth version archive resolved during
  M1.10. Broth publishes no adjacent authoritative SHA-256, so the ledger keeps
  that limitation explicit instead of substituting a locally derived hash.
- `checksum_policy: strict-fail` fails before download when a required direct
  artifact lacks configured integrity. `make m110-audit-strict` reports every
  required blocker; hashes are never inferred or invented. M1.10.1 has zero
  required blockers. `scripts/external_integrity.py` validates the ledger
  offline and can optionally compare configured values with official upstream
  metadata without downloading the binaries.

Runtime reproducibility is also bounded by kernel modules, Secure Boot, GUI,
hardware, legal emulator media, authentication, and remote services. See
`docs/runtime-validation.md` for the evidence level actually achieved.
