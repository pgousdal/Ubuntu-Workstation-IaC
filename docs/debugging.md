# Debugging

`debugging` owns GDB, LLDB, GDB multiarch, Valgrind, binutils, and an isolated uv environment for debugpy. The developer profile now composes this module; Rust (`rust-gdb`, `rust-lldb`), Go (Delve), Java (`jdb`), embedded OpenOCD, and their toolchains retain their existing owners. `pdb` is in Python; ipdb is opt-in. netcoredbg remains manual because no authoritative immutable channel is automated. Node uses `node --inspect`.

GCC and Clang provide AddressSanitizer, UndefinedBehaviorSanitizer, ThreadSanitizer, and LeakSanitizer. See `examples/debugging`; no separate sanitizer package is needed. Verification only checks commands/imports and never uses ptrace or launches user programs.
