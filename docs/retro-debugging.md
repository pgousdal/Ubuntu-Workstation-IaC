# Retro debugging

`retro-debugging` depends on and reuses `debugging` and `reverse-engineering`; it does not reinstall GDB, hex tools, or disassemblers. It adds `retro-prg-info` and `retro-map-symbol` and standardizes `build/bin`, `images`, `maps`, `symbols`, `listings`, and `logs`.

Amiga support is manual/monitor-level with symbolic map correlation. C64 support is VICE monitor-level and symbolic through generated labels. Logs should be captured into `build/logs` with stable filenames. Doctor and verify inspect commands and configured paths only: they never launch, attach to, or probe a running emulator.
