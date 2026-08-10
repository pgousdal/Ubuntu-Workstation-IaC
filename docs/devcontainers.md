# Dev Containers

The `devcontainers` module depends on `docker-runtime` and `mise-runtime`. It
installs pinned `@devcontainers/cli` 0.88.0 as the workstation user using a
mise-managed Node runtime and npm registry integrity metadata. There is no
root-level npm install and no automatic image build or container start.

The CLI is the canonical capability and works independently of Microsoft VS
Code. VSCodium can use the CLI and configuration files, but Open VSX extension
compatibility varies and is not a module requirement. Non-mutating examples
are under `examples/devcontainers`; use `devcontainer read-configuration` to
validate them and invoke `up` explicitly to build/start one.

Docker Engine packages come from the existing official Docker role. Ubuntu
24.04 and 26.04 require the explicitly declared vendor repository codenames;
the module does not substitute an older release channel.
