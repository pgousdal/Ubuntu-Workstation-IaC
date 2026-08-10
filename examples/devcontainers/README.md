# Dev Container examples

These fixtures are intentionally small and contain no secrets, host paths, or
user names. Validate without building:

```bash
devcontainer read-configuration --workspace-folder examples/devcontainers/python
```

To create a container explicitly, run `devcontainer up --workspace-folder`
with the desired example path. Provisioning and CI do not build these images.
