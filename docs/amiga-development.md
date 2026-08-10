# Amiga cross-development

`amiga-dev` defaults to Bebbo's authoritative amiga-gcc source at Codeberg, revision `86f8ba62f7a5035e309600c86962681e1cbacccb`. The metadata identifies GCC 16.1.0 with matching binutils 2.46, built into `~/.local/share/ubuntu-workstation-iac/toolchains/amiga`; it never mutates host GCC. The immutable Git revision is the integrity identity for this pinned source build. `present` installs only when the compiler is absent; `pinned`/`upgrade` changes remain explicit configuration decisions.

The default ABI target is plain 68000 for broad classic compatibility. `68020` permits later instructions; `68020-68881` additionally requires an FPU and is unsuitable for baseline machines. Examples assume neither AGA, RTG, nor FPU.

VBCC 0.9h, VASM 2.0, and VLINK 0.18a are disabled local-artifact options. Their official distributions are source-available/free under restricted non-commercial or redistribution terms, not generally redistributable open-source payloads. This repository therefore neither mirrors nor automatically downloads them.

NDK, Kickstart, and Workbench contracts are disabled by default and accept only user-supplied legally obtained paths plus optional SHA-256. No content or path is written to state. The freestanding C and assembly examples require no NDK. Normal AmigaOS API programs generally do.

`make amiga-build` builds only. `AMIGA_KICKSTART_PATH=/legal/path make amiga-run` creates a temporary directory-backed FS-UAE volume and bounded configuration; it does not edit user configuration. FS-UAE remains owned by `retro`. A missing runtime is reported separately from build readiness. ADF/HDF creation is not claimed: directory-backed volumes are the maintained path; LHA is available for releases.

Debugging is monitor-level/manual with map and listing correlation. Hunk inspection uses `file`, `xxd`, strings, GNU tools where supported, and the existing reverse-engineering stack. No GDB/source-level claim is made.
