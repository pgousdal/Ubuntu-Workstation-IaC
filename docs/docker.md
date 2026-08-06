# Docker development services

Compose profiles under `compose/` are **disposable local development services**.
They are not production configurations: passwords are obvious development
defaults, and every published port is bound to `127.0.0.1`.

| Directory | Contents |
| --- | --- |
| `compose/ai` | Open WebUI, pinned to a stable release, optional Ollama endpoint |
| `compose/databases` | PostgreSQL, MariaDB, Redis (temporary, containerized) |
| `compose/documentation` | MkDocs Material preview |
| `compose/testing` | Ubuntu / Debian throwaway containers |
| `compose/web` | Nginx test server |

## Configuration

Every project has a `.env.example`. Copy it to `.env` and adjust. Image tags are
version-pinned through variables and may be overridden:

```bash
cd compose/databases
cp .env.example .env
docker compose up -d
```

Never commit real secrets. `.env` is gitignored.

## Database profile

The `databases` Compose project runs database *servers in containers only*. No
PostgreSQL, MariaDB, or Redis server packages are installed natively. Stop the
containers when done:

```bash
make compose-down PROFILE=databases
make compose-reset PROFILE=databases    # also delete named volumes
```

Data persists in named volumes (`postgres_data`, `redis_data`, `mariadb_data`).
Delete them explicitly when you want a truly clean slate:

```bash
docker volume rm devstation-databases_postgres_data
```

## Validation

All Compose files are validated with `docker compose config`:

```bash
make check-compose
```

## Controlling services

All Compose targets validate `PROFILE` against the known Compose projects and
refuse unknown values:

```bash
make compose PROFILE=databases            # start
make compose-down PROFILE=databases       # stop
make compose-logs PROFILE=databases       # follow logs
make compose-config PROFILE=databases     # print resolved config
```

Reset removes containers **and their named volumes** (destructive — data is
lost):

```bash
make compose-reset PROFILE=databases
```

## Docker daemon hardening

`docker_log_limit: true` (default) writes `/etc/docker/daemon.json` to cap
per-container log files at 20 MiB / 3 files so runaway logs cannot fill a disk.
Restart the docker service after changing it.

## Docker group security

Adding your user to the `docker` group (via `docker_add_user_to_group`) allows
running containers without `sudo`, but the `docker` group has the same effect as
root on the host. Only enable it on machines you trust. See
[`docs/security.md`](security.md).

## OBS/AI containers

- `open-webui` image is pinned (default `v0.10.2`) and talks to Ollama on the
  host via `host.docker.internal` (extra_hosts). Set `OLLAMA_BASE_URL` in `.env`
  to point at a remote endpoint.
- The AI compose profile is only a dev assistant UI; it does not install Ollama
  or any model runner on the host.
