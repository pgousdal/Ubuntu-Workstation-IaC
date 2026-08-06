# External tools and version policy

Tools installed from vendors who do not ship a stable Ubuntu package are
managed by **pinned** versions with an explicit update toggle. Every external
installer is downloaded with `get_url` from an official release — never by
piping a remote script into a shell, and never from an unofficial URL.

## Policy

For each external channel you must have:

- a **pinned version variable** (explicit, bumped intentionally),
- an optional **`*_update` toggle** (reinstall at the pinned version),
- an optional **SHA-256 checksum** to verify the download,
- an **official source URL** (GitHub/upstream release channel).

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

## Present / pinned / upgrade semantics

- **present**: the binary already exists at the expected location → skipped.
- **pinned**: reinstalled at the configured version when the binary is missing
  or the version string does not match.
- **upgrade**: adding the tool to the `*_update` list (or the boolean update
  toggle) forces a reinstall at the pinned version.

Installs are performed as the workstation user, never with root-level
`npm install -g`, and never by touching Ubuntu's system Python.

## Checksums

Each `*_checksum` variable is empty by default (verification disabled). Set it
to a `sha256:hex` to enforce integrity:

```yaml
uv_checksum: "sha256:0123abcd..."  # full sha256 hex
```

## Node tooling

Node.js is managed by `mise` (pinned LTS) and Node CLIs are installed through
that managed Node. `pnpm` is enabled via Corepack. This is how the `#node_cli#`
policy avoids any system-global Node install.

## Adding a new external tool

1. Pin a version and an official URL in `group_vars/all.yml`.
2. Provide a `get_url` + extract + copy install path in the relevant role.
3. Add a `*_update` toggle (default off).
4. Add the binary to `scripts/tool_inventory.yml` so doctor/verify cover it.