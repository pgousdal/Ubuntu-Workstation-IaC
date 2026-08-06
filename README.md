# DevStation IaC — M0 Complete

Reproducible Ubuntu workstation provisioning for software development,
AI-assisted coding, game development, visual novels, retro development,
graphics, audio, video and embedded systems.

SDR tooling is intentionally excluded. Permanent databases and server services
belong on dedicated Debian MiniPC servers. Optional local development services
run through Docker Compose and are stopped when not needed.

## Profiles

- `base`
- `developer`
- `ai`
- `gamedev`
- `graphics`
- `pixelart`
- `audio`
- `video`
- `retro`
- `embedded`
- `documentation`
- `networking`
- `docker`

The default workstation playbook installs all profiles.

## Quick start

```bash
unzip DevStation-IaC-M0-Complete.zip
cd DevStation-IaC-M0-Complete
./scripts/bootstrap.sh
make apply
make verify
```

Run one profile only:

```bash
make profile PROFILE=embedded
make profile PROFILE=video
```

Start temporary Docker services:

```bash
make compose PROFILE=databases
make compose PROFILE=ai
make compose-down PROFILE=databases
```

## Design rules

- Ubuntu system Python is never modified.
- `uv` manages Python runtimes and isolated CLI tools.
- `mise` manages Node.js.
- `pnpm` is enabled through Corepack.
- No `sudo npm install -g`.
- Permanent databases are not installed natively.
- SDR software is excluded.
- Dialogic is project-scoped.
- Optional niche applications use explicit local artifacts.
