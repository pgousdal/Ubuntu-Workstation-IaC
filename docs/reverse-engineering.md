# Reverse engineering

`reverse-engineering` composes debugging and Java, then provides archive-owned ELF, hex, tracing, Android-package, firmware, and QEMU user-mode tools. radare2 and Rizin intentionally coexist as optional distinct ecosystems. Cutter is disabled and, when enabled in a future audited channel, must use its bundled compatible Rizin. Ghidra is disabled until its official NSA release checksum is configured; it reuses the existing Java module rather than installing another JDK. ImHex is likewise opt-in and never downloads patterns automatically.

Capstone, Keystone, and Unicorn use the dedicated uv environment at `~/.local/share/ubuntu-workstation-iac/reverse-engineering`. It is separate from RF and security environments. Frida and angr are disabled by default. Binary Ninja and IDA Free are local-artifact-only and never downloaded. No provisioning or verification action executes/disassembles binaries, attaches to processes/devices, configures binfmt, or launches a GUI.
