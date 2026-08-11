# M1 module support matrix

`config/architecture.yml`, `config/platform.yml`,
`config/external_artifacts.yml`, and `scripts/tool_inventory.yml` are canonical;
this is a concise release view rather than a second package registry.

| Modules | Ubuntu 24.04 | Ubuntu 26.04 | Install status | Strict checksum | Runtime status |
|---|---|---|---|---|---|
| core, docker-runtime, virtualization, latex, workstation-backup | supported | supported | implemented | Ubuntu/archive or not applicable | static/container; VirtualBox manual |
| mise-runtime, toolchains, rust | supported | supported | implemented | strict-ready official checksums | static |
| go, java, dotnet | supported | supported | implemented | delegated manager/archive provenance | static fixtures |
| android | supported | supported | implemented, safe defaults | complete for command-line archive | manual SDK/emulator |
| kubernetes | supported | supported | implemented, clients only | strict-ready checksums / immutable kubectx source | static only |
| iac, devcontainers | supported | supported | implemented, no project execution | strict-ready IaC artifacts; npm delegated | static examples |
| cad, electronics, fpga, rf-design | supported | supported | implemented; optional archive gaps warn | archive/delegated provenance | static fixtures; hardware manual |
| debugging, profiling, quality, security-dev, reverse-engineering | supported | supported with documented optional gaps | implemented | required upstream artifacts strict-ready | static fixtures |
| amiga-dev, c64-dev, retro-debugging | supported | supported | implemented, ROM/NDK-free | pinned source/archive | C64 container; Amiga runtime manual |
| bbs-terminal, bbs-art | supported | supported | implemented; optional GUI contracts | pinned SyncTERM source; optional artifacts manual | fixture/static; GUI manual |
| release-engineering | supported | supported | implemented | Butler version pinned; authoritative checksum unavailable | mocked/local validation only |

The deterministic detailed reports are `python3 scripts/platform_policy.py
report` and `make m110-audit`. `make m110-audit-strict` prints and fails on the
exact required strict-source blockers.
