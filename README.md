# Ubuntu Workstation IaC

Reproducible Ubuntu workstation provisioning for software development, AI-assisted
coding, game development, visual novels, retro emulation, graphics, audio, video,
and embedded systems — driven by Ansible.

SDR tooling is intentionally excluded. Permanent database servers are never
installed natively; temporary local development databases may run through Docker
Compose and are stopped when not needed.

## Supported platforms

- Ubuntu 24.04 LTS (amd64) — primary, validated target
- The current Ubuntu LTS line is accepted with a warning but not formally covered
- arm64 installers are provided by uv/mise where the vendor ships them, but amd64
  is the only architecture that is validated here

Limitations are documented in [`docs/profiles.md`](docs/profiles.md).

## Profiles

Each profile automatically includes its prerequisites. Running
`make profile PROFILE=<name>` works on a fresh machine without a prior full
install, and is idempotent.

```bash
make profile PROFILE=base
make profile PROFILE=developer
make profile PROFILE=ai
make profile PROFILE=gamedev
make profile PROFILE=graphics
make profile PROFILE=pixelart
make profile PROFILE=audio
make profile PROFILE=video
make profile PROFILE=content_creator
make profile PROFILE=retro
make profile PROFILE=embedded
make profile PROFILE=documentation
make profile PROFILE=networking
make profile PROFILE=docker
```

The `workstation.yml` playbook installs the union of all profiles.

## Full installation

Single command (bootstraps host dependencies, then provisions the machine):

```bash
./scripts/bootstrap.sh
```

Or split the steps (prepare host dependencies, then provision):

```bash
./scripts/bootstrap.sh --prepare-only
make apply
```

`make apply` is idempotent: re-running it makes no unnecessary changes.

## Bootstrap modes

```bash
./scripts/bootstrap.sh                 # deps + full provisioning (one step)
./scripts/bootstrap.sh --prepare-only  # deps only, prints next steps, exits 0
./scripts/bootstrap.sh --skip-deps     # provisioning only (assumes deps ready)
./scripts/bootstrap.sh --check         # syntax-check playbooks, make no changes
```

The bootstrap script verifies Ubuntu, installs only the minimum host dependencies,
fails with actionable messages on unsupported systems, and is safe to re-run.

## Validate before shipping

```bash
make check            # syntax + pytest + compose (if docker present) + diff
make check-compose    # docker compose config for every Compose project
make verify           # verify required components are installed (non-zero on failure)
make doctor           # scripted health check (non-zero on required missing)
```

Dry-run without touching the machine:

```bash
make dry-run
```

Run tests only:

```bash
make test
```

## Docker development services

Compose projects are disposable local development services bound to `127.0.0.1`.
They are **not production** configurations. See [`docs/docker.md`](docs/docker.md).

```bash
make compose PROFILE=databases
make compose PROFILE=ai
make compose-down PROFILE=databases
```

**Docker group security:** the `docker` group grants effective root privileges.
Adding your user, `docker_add_user_to_group: true`, is a convenience only and is
disabled in CI. See [`docs/security.md`](docs/security.md).

## Post-install

After provisioning, log out and back in so shell hooks (`mise`, `direnv`,
`zoxide`) and the `docker` group membership take effect. See
[`docs/post-install.md`](docs/post-install.md) for the exact steps, including
`gh` and AI-CLI authentication.

## Design rules

- Ubuntu system Python is never modified.
- `uv` manages Python runtimes and isolated CLI tools (system Python untouched).
- `mise` manages Node.js; `pnpm` is enabled through Corepack.
- No `sudo npm install -g`; all Node tooling installs as the workstation user.
- External installers (uv, mise) are downloaded with `get_url` from pinned
  official GitHub releases, never via `curl | sh`.
- Provider versions are pinned via variables (see `group_vars/all.yml`) and have
  a documented update policy.
- Permanent databases are not installed natively.
- SDR software is excluded.
- Dialogic is project-scoped (see below).
- Optional niche applications use explicit, opt-in local artifacts.

## External installers and update policy

Pinned binaries:

| Tool | Source channel | Version variable | Update variable |
| --- | --- | --- | --- |
| uv | GitHub release (get_url) | `uv_version` | `uv_update` |
| mise | GitHub release (get_url) | `mise_version` | `mise_update` |
| Node.js | mise | `mise_node_version` | `mise_node_update` |
| uv CLI tools | uv tool | `uv_tools` | `uv_tools_update` |
| AI/Node CLIs | npm (as user) | `node_cli_packages` | `node_cli_force_update` |
| Claude Code | npm (as user) | `claude_code_version` | `claude_code_force_update` |

Add names to `*_update` lists (or bump the version) to upgrade on the next run.

## License

See [`LICENSE`](LICENSE).