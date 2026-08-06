# Post-install

Provisioning writes shell hooks and user group memberships that only apply to
new login sessions. Do the following once after a full install or a profile run.

## 1. Log out and log back in

A new login session picks up:

- `~/.local/bin` on `PATH` (uv, mise, uv tools)
- `mise activate` hook (Node.js shims)
- `direnv` and `zoxide` hooks
- new group memberships such as `docker`

Until you re-login, `make verify` / `make doctor` may report tools as missing
even though they are installed. They are reported as `requires new login` by the
doctor script rather than as missing.

## 2. Verify the install

```bash
make verify       # required components must pass
make doctor       # human-friendly health check
make doctor-json  # deterministic machine-readable JSON
```

`make verify` exits non-zero only when required components are missing or broken.
Optional tools (AI CLIs, gamedev Flatpaks) are reported but never fatal. Both
`verify` and `doctor` consume the same `scripts/tool_inventory.yml`.

## 3. Authenticate your CLIs

- GitHub CLI: `gh auth login`
- Codex CLI: `codex login` (or set an API key in its user config)
- Claude Code: `claude` → first-run sign-in, or `claude login`
- Gemini CLI: `gemini login`
- OpenCode: `opencode auth login`

These steps are interactive and intentionally not automated; the playbook never
stores credentials.

## 4. Optional applications

- **Pinokio**: place an official DEB at `files/local-apps/<file>.deb`, set
  `pinokio_deb_filename` in `group_vars/all.yml`, and re-run the profile.
- **LosslessCut**: opt-in via `install_losslesscut` and an official artifact
  (see `docs/content-creator.md`).
- **Dialogic** (Godot add-on): per-project, see `docs/godot-dialogic.md`.

## 5. Keep tooling updated

Pinned versions and update toggles are documented in the README ("External
installers and update policy"). To upgrade, bump the version variable (or add the
tool name to the matching `*_update` list) and re-run the profile.