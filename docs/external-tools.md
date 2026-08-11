# External tools and version policy

Butler uses official Broth's pinned `15.30.0` version archive; the detected
version is recorded and updates are explicit.

M1.8 adds no external download by default. Oracle Extension Pack stays disabled/manual and no URL, checksum, or license acceptance is guessed.

SyncTERM uses official versioned source; NetRunner/Moebius use disabled typed
local artifacts where checksums are unpublished; PabloDraw remains manual.

Amiga GCC is pinned by immutable authoritative Git revision. VBCC/VASM/VLINK are restricted local-artifact channels and are disabled by default.

M1.10.1 closes required direct-artifact integrity through official manifests,
sidecars, signed manifests, and one exact immutable source revision. The
canonical evidence and URLs are in `config/external_artifacts.yml`; ordinary CI
runs `python3 scripts/external_integrity.py validate` without contacting upstream.

| Artifact | Integrity method | Strict |
|---|---|---|
| actionlint, gitleaks, hadolint, k9s, kubectl, terraform-docs, uv, rustup-init | official SHA-256 | yes |
| cosign, grype, mise, OpenTofu, Syft, TFLint, Trivy | signed upstream checksum metadata | yes |
| kubectx / kubens | immutable upstream commit | yes |

The install path always enforces the configured SHA-256 before extraction or
copy. kubectx/kubens are checked out from the exact commit behind v0.9.5 with
submodules disabled; they are shell programs and require no dependency fetch or
build step.

M1.3 pins upstream artifacts in `platform_cloud_tools` in
`group_vars/all.yml`. Every required Kubernetes and IaC direct artifact now has
strict integrity metadata. Optional tools may remain explicit optional blockers.

Tools installed from vendors who do not ship a stable Ubuntu package are
managed by **pinned** versions with an explicit update toggle. Every external
installer is downloaded with `get_url` from an official release — never by
piping a remote script into a shell, and never from an unofficial URL.

## Version modes

`external_tool_version_mode` in `group_vars/all.yml` controls when external
channel binaries are reconciled on each run:

| Mode | Behavior |
| --- | --- |
| `present` (default) | Install only if the binary is missing. Version drift is reported by doctor/verify but never actioned — **no downgrade, upgrade, or reconcile by default**. |
| `pinned` | Additionally reinstall when the on-disk version does not match the pinned variable (reconciles to the pinned version). `make verify` fails on drift in this mode. |
| `upgrade` | Resolve to the pinned version whenever it differs and honor the `*_update` toggles that force a refresh. |

Adding a tool name to its `*_update` list (or flipping the boolean toggle)
forces a reinstall at the pinned version regardless of mode.

## Policy

For each external channel you must have:

- a **pinned version variable** (explicit, bumped intentionally),
- an **`*_update` toggle** (default off),
- an optional **SHA-256 checksum** for the download,
- an **official source URL** (GitHub/upstream release channel).

## Checksum policy

Checksum values may be a bare
`sha256` hex digest or already prefixed as `sha256:hex`; both are accepted and
normalized to `sha256:hex` before `get_url` runs.

`checksum_policy` (or `external_checksums_required: true`) controls what happens
when a checksum is missing:

| Mode | Behavior |
| --- | --- |
| `dev-warn` (default) | Warn that integrity is not verified; never fatal. Intended for local/dev runs. |
| `release-warn` | Same warning, for non-strict release gates. |
| `strict-fail` | **Fail before download/extract** when a required checksum is empty. Set this (or `external_checksums_required: true`) before releasing. |

Never invent a checksum: add the real `sha256:hex` from the official release
page for the pinned version. `make preflight` validates the checksum policy and
that every external URL is an official `github.com` release.

**Release policy:** `make release-readiness` and `make m110-audit-strict`
validate evidence semantics, not only non-empty strings. Required blockers are
zero. Optional disabled/manual artifacts remain honestly non-strict.

## Channels

| Tool | Channel | Version variable | Update variable | Status |
| --- | --- | --- | --- | --- |
| uv | GitHub release (`get_url`) | `uv_version` | `uv_update` | always |
| mise | GitHub release (`get_url`) | `mise_version` | `mise_update` | always |
| Node.js | via mise | `mise_node_version` | `mise_node_update` | always |
| uv CLI tools | `uv tool install` | `uv_tools` | `uv_tools_update` | always |
| AI/Node CLIs | npm (as user) | `node_cli_packages` | `node_cli_force_update` | always |
| Claude Code | npm (as user) | `claude_code_version` | `claude_code_force_update` | opt-in toggle |
| arduino-cli | GitHub release (`get_url`) | `arduino_cli_version` | `arduino_cli_update` | opt-in |

Installs are performed as the workstation user, never with root-level
`npm install -g`, and never by touching Ubuntu's system Python.

## Drift reporting

`make doctor` and `make verify` report external-version state for uv, mise,
Node.js and arduino-cli:

- `matching` — installed version equals the pin
- `older` — installed is older than the pin (an update is available; this is
  only known because the version was checked)
- `newer` — installed is newer than the pin
- `unknown` — installed but the version could not be parsed
- missing — reported as `missing_required` / `missing_optional` like any tool

## Node tooling

Node.js is managed by `mise` (pinned LTS) and Node CLIs are installed through
that managed Node. `pnpm` is enabled via Corepack. This is how the `#node_cli#`
policy avoids any system-global Node install.

## Adding a new external tool

1. Pin a version and an official URL in `group_vars/all.yml`.
2. Provide a `get_url` + extract + copy install path in the relevant role.
3. Add a `*_update` toggle (default off).
4. Add the binary to `scripts/tool_inventory.yml` (with `expected_version` and
   `version_match` for versioned channels) so doctor/verify cover it.
M1.2 adds the staged official rustup-init executable to this policy. Mise owns
Go/Java/Maven/Gradle downloads and delegates integrity verification to its
upstream-aware backends. .NET is an Ubuntu archive package, not a direct
artifact or Microsoft APT repository.
# M1.4

M1.4 adds no external archive. The FPGA stack deliberately uses Ubuntu packages
instead of OSS CAD Suite until a pinned official artifact and checksum can pass
strict readiness without creating duplicate ownership.
