# Security considerations

This repository provisions a personal developer workstation. It favors
convenience that is safe for a trusted machine and documents the tradeoffs.

## Docker group (`docker_add_user_to_group: true`)

Adding your user to the `docker` group is convenient (`docker ...` without
`sudo`) but gives the equivalent of root on the host: a container can mount any
path, read secrets, or call APIs. Only enable it on machines you own and trust,
and treat any untrusted container as untrusted code. Disable by setting
`docker_add_user_to_group: false`.

## Secrets and credentials

- No API tokens or passwords are stored in this repository.
- Compose `.env` files are gitignored and must be copied from `.env.example`.
- Database passwords default to obviously fake development values
  (`devonly`) and bind to `127.0.0.1` only.
- Claude Code, Codex CLI, Gemini CLI and OpenCode authenticate through their own
  user-level configuration once you log in (see `docs/post-install.md`); the
  playbook never touches their credentials or auth state.

## Installation provenance

External installers (uv, mise) are fetched over HTTPS with `get_url` from pinned
official GitHub releases into a user-owned cache, with optional SHA-256
verification. Software is not piped from the internet into a shell, and nothing
is downloaded from unofficial mirrors.

## Post-install hygiene

After provisioning, log out and log back in so the new groups and shell hooks
take effect, then authenticate your CLIs. Until then the environment behaves as
though some tools are missing.