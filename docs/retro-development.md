# Retro development

The lightweight `retro` profile owns emulator/runtime installation. The `retro-developer` profile adds the `amiga-dev`, `c64-dev`, and `retro-debugging` cross-development capabilities plus the developer, profiling, and reverse-engineering workflows. It resolves identity first and does not make `retro` depend on compilers.

Projects use `build/{bin,images,maps,symbols,listings,logs}`. Builds are ROM-free and GUI-independent. Emulator helpers create temporary configuration under `TMPDIR`, enforce `RETRO_EMULATOR_TIMEOUT` (15 seconds by default), and never touch existing FS-UAE or VICE configuration. Atari ST, MSX, and Spectrum may follow the same module boundary in a future milestone; they are not implemented here.
