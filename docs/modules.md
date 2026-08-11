# Modules

`release-engineering` installs staging/validation helpers, LhA support, and
Butler. Applying or verifying it never publishes.

M1.8 implements `virtualization`, `latex`, and `workstation-backup`; these do not orchestrate VMs, mutate TeX user trees, or perform whole-home backup.

M1.7 adds `bbs-terminal` and `bbs-art`. See [BBS development](bbs-development.md).

M1.6 implements `amiga-dev`, `c64-dev`, and `retro-debugging`; see the focused retro documents for toolchain and readiness contracts.

M1.5 implements `debugging`, `profiling`, `quality`, `security-dev`, and `reverse-engineering`. Required in-scope tools fail verification; optional archive/GUI/proprietary gaps warn or remain disabled.

Implemented M1.3 modules are `android`, `kubernetes`, `iac`, and
`devcontainers`; `docker-runtime` is their narrow reusable Docker prerequisite.
Use `make module-plan MODULE=<name>`, `make module MODULE=<name>`, and
`make verify-module MODULE=<name>`.

A profile is a user workflow; a module is a reusable capability. Canonical
metadata is in `config/architecture.yml`; entries have an `implemented`,
`planned`, or `disabled` status, ordered dependencies, and implementation roles.
`scripts/workstation_arch.py` is the shared deterministic resolver.

M1.2 implements `rust`, `go`, `java`, and `dotnet`. Rust and .NET depend on
`core`. Go and Java depend on `mise-runtime`, a minimal module owning only mise
installation, shared directories/policy, and shell activation. Legacy
`toolchains` depends on the same module but continues to own uv, Python
runtimes/tools, Node.js, npm, and pnpm. Language modules remain explicit
selections and are not forced into existing profiles.

```bash
make module-plan MODULE=core
make module-plan MODULE=mise-runtime
make module MODULE=core
make verify-module MODULE=core
make module-plan MODULE=rust
make module MODULE=rust
make doctor-module MODULE=rust
```

Unknown names, cycles, invalid references, and unavailable dependencies fail
before mutation. State is recorded only after every resolved role succeeds.
Tool ownership uses `profiles:` and/or `modules:` in
`scripts/tool_inventory.yml`; later milestones add ownership with payloads.

Fresh state records the resolved closure (`core,mise-runtime,go`, for example).
Old state containing `toolchains` remains valid: verification resolves its new
prerequisite without modifying the state file or changing schema v2.
# M1.4 engineering modules

`cad -> core`, `electronics -> core`, and `fpga -> core` are independent.
`rf-design -> electronics, toolchains` reuses circuit simulation and the
canonical uv owner. See [CAD](cad.md), [electronics](electronics.md),
[FPGA](fpga.md), and [RF design](rf-design.md).
