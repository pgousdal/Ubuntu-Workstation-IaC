# AGENTS.md

- Keep provisioning idempotent.
- Never modify Ubuntu's system Python.
- Never use root-level global npm installs.
- Never add SDR software to this repository.
- Never install PostgreSQL, MariaDB or Redis as native services.
- Prefer official repositories and versioned artifacts.
- Dialogic must be installed inside a selected Godot project.
- Add verification coverage for every installed tool.
- Run `make check` before committing.
