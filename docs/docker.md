# Docker development services

Compose profiles are disposable local development environments.

- `databases`: PostgreSQL, MariaDB and Redis bound to localhost
- `ai`: Open WebUI configured for an external or host Ollama endpoint
- `documentation`: MkDocs Material preview
- `testing`: Ubuntu and Debian containers
- `web`: Nginx test server

These are not production configurations. Passwords are intentionally obvious
development defaults and services bind to localhost.
