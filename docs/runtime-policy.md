# Runtime policy

The dependency-light release helpers use only Python's standard library and do
not install into or modify Ubuntu's system Python.

Ubuntu owns TeX Live; M1.8 never uses `tlmgr` against the distro tree. The backup helper adds no Python environment.

Durdraw uses an isolated uv tool directory. Any future PabloDraw build reuses
the canonical `dotnet` owner and must not install another SDK.

Non-APT retro toolchains install beneath the workstation user's `.local/share/ubuntu-workstation-iac/toolchains`; they never replace system GCC.

Debugging, security development, reverse engineering, and RF design use distinct uv environments under `~/.local/share/ubuntu-workstation-iac/`. No M1.5 role uses system pip; markdownlint uses the mise-managed Node runtime with a user prefix.

Dev Container CLI uses npm under a mise-managed Node runtime as the workstation
user. Android reuses the Java module's Temurin 21 environment. Neither adds a
runtime manager or modifies Ubuntu's system Python.

`group_vars/all.yml:language_runtimes` is the canonical typed registry for M1.2
language managers, recommended versions, provenance, tools, and supported
platforms. It reuses `external_tool_version_mode`:

- `present` installs a missing runtime and preserves a working installation;
  doctor reports matching/newer/older/unknown drift.
- `pinned` reconciles the configured runtime line/version. A future downgrade
  requiring destructive removal must have a separate explicit opt-in.
- `upgrade` explicitly asks the authoritative manager/channel to update to the
  configured target.

Python remains owned by uv; mise owns Node, Go, Temurin Java, Maven, and Gradle;
rustup owns Rust. .NET 10 is supplied by Canonical's Ubuntu archive, the
Microsoft-documented supported channel for Ubuntu 24.04 and 26.04. Downloads
performed by mise delegate artifact integrity to mise and its authoritative
backend. The staged rustup installer participates in `checksum_policy`; strict
mode fails before download while its checksum is empty.

Interactive shells use managed PATH blocks and mise activation. Projects can
override mise versions in their own `mise.toml`; provisioning never reads or
executes user projects. No global `JAVA_HOME` is hardcoded.

`mise-runtime` is the reusable manager boundary: it owns the pinned mise binary,
checksum/version policy, user directories, and one managed activation block.
It owns no runtime payload. `toolchains` supplies the legacy uv/Python/Node
layer; Go and Java can therefore reuse mise without installing that layer.
# RF Python isolation

The RF module uses a dedicated uv virtual environment. It never invokes system
pip or modifies Ubuntu's Python installation.
