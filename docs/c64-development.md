# Commodore 64 cross-development

`c64-dev` uses Ubuntu archive packages for cc65 (`cc65`, `ca65`, `ld65`, `cl65`), 64tass, and ACME on Ubuntu 24.04 and 26.04 amd64. cc65 is primary. The examples generate PRGs plus the map/label/listing formats each tool supports.

D64 is optional. The canonical path is VICE's `c1541` utility, already supplied with the runtime profile; basic builds never require a disk image. `retro-prg-info` validates a PRG and prints its little-endian load address. `scripts/c64_assets.py` provides deterministic screen-code and 24x21 sprite conversion using only the Python standard library.

`make c64-run` discovers `x64sc` then `x64`, creates an isolated temporary VICE config, and is bounded by a timeout. `make c64-monitor` adds a project monitor script. Neither command changes the user's VICE configuration. Build-only CI does not launch a GUI.

VICE monitor workflows support registers, memory, disassembly, break/watchpoints, stepping, and scripted commands. ld65 `-Ln`, 64tass `--labels`, and ACME `--symbollist` create loadable/correlatable symbols. Monitor behavior is classified monitor-level and symbolic, not source-level.
