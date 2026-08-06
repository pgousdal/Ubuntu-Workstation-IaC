# AGENTS.md

- Keep provisioning idempotent; re-running a profile must be a no-op.
- Never modify Ubuntu's system Python.
- Never use root-level global npm installs; all Node tooling goes to the
  workstation user.
- Never use unguarded `curl | sh`; external installers use `get_url` from pinned
  official releases with an optional SHA-256 check.
- Pin external tool versions in `group_vars/all.yml`; provide an explicit
  `*_update` toggle rather than always installing latest.
- Never add SDR software to this repository.
- Never install PostgreSQL, MariaDB, or Redis as native services; provide only
  containerized Compose profiles bound to 127.0.0.1.
- Every Compose project needs a project name, a restart policy, healthchecks
  where the image supports them, named volumes, and a `.env.example` (never
  commit secrets).
- Prefer official repositories and versioned artifacts; never guess an unofficial
  download URL.
- Dialogic must be installed inside a selected Godot project.
- Add verification coverage for every installed tool and keep the doctor script
  aligned with the roles.
- Profiles resolve dependencies via `profile_roles` in
  `group_vars/all.yml`; keep the map in sync with role names.
- Run `make check` (or at least `make check` + `make check-compose`) before
  committing.