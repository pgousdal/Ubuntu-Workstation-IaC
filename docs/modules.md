# Modules

A profile is a user workflow; a module is a reusable capability. Canonical
metadata is in `config/architecture.yml`; entries have an `implemented`,
`planned`, or `disabled` status, ordered dependencies, and implementation roles.
`scripts/workstation_arch.py` is the shared deterministic resolver.

M1.1 exposes only existing M0 capabilities: `core` (base) and `toolchains`
(uv/mise/Node/Python, depending on core). `rust` is a planned-only registry
example for tests; it has no payload and cannot be applied.

```bash
make module-plan MODULE=core
make module MODULE=core
make verify-module MODULE=core
```

Unknown names, cycles, invalid references, and unavailable dependencies fail
before mutation. State is recorded only after every resolved role succeeds.
Tool ownership uses `profiles:` and/or `modules:` in
`scripts/tool_inventory.yml`; later milestones add ownership with payloads.
