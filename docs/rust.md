# Rust

Apply with `make module MODULE=rust`; plan and verify with `module-plan` and
`verify-module`. Rust uses rustup because it owns the compiler, Cargo, standard
components, targets, and channel selection coherently. The official
`rustup-init` executable is staged with `get_url`, checked under the repository
checksum policy, and executed as the workstation user with `--no-modify-path`.
No remote script is piped to a shell.

The stable toolchain supplies rustc, Cargo, rustfmt, Clippy, and rust-analyzer.
Cargo Audit/Edit/Watch/Nextest are enabled optional pinned utilities;
Expand/Bloat/ASM are disabled optional entries. Missing optional utilities warn
but do not fail verification. `present` preserves an existing rustup and does
not switch its toolchain; reconciliation requires `pinned`/`upgrade`.

The implementation is ready for development installs under the default warning
policy, but is not strict-release-ready while `installer_checksum` is empty.
Strict policy still fails before download. Release maintainers must obtain the
SHA-256 only from Rust's authoritative distribution metadata for the exact
`rustup-init` target URL (for example its official companion checksum when
published), validate that it is 64 hexadecimal characters, and set
`language_runtimes.rust.installer_checksum` as `sha256:<hex>`. Never use a
mirror, forum post, or calculated checksum of an untrusted download.

Both supported Ubuntu releases use the release-independent
`x86_64-unknown-linux-gnu` rustup channel. Recommended VSCodium integration is
the Open VSX rust-analyzer extension. The smoke fixture is
`examples/languages/rust-hello` (`cargo build`).
