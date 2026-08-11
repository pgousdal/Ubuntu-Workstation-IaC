# M1 runtime-validation matrix

This matrix separates source/configuration evidence from execution evidence. A
static or container result is never described as a host, GUI, hardware, remote,
or publication result.

| Capability | Highest validation level | Evidence / limitation |
|---|---|---|
| Architecture, state migration, doctor scope | static validated | `pytest -q`, `make preflight`, all profile/module plans |
| Ubuntu package maps, C64 builds, LaTeX build, backup fake-home | container validated | `make integration-test` on 24.04 and 26.04 |
| ngspice and FPGA repository fixtures | static validated; container when tools are available | Fixture/source checks are automatic; no hardware is touched |
| Amiga GCC examples | static validated | Source and pinned-toolchain contracts validated; real toolchain build is not claimed |
| VirtualBox installation/kernel/Secure Boot | manual validation required | No VM inventory, boot, mutation, Extension Pack, MOK enrollment, or Secure Boot change is automated |
| Android SDK/emulator/USB | manual validation required | CLI provisioning is static validated; licenses, emulator, AVD and broad USB setup remain off |
| Kubernetes clients | static validated | No kubeconfig mutation, cluster query, or live cluster is required |
| FPGA programmers and embedded hardware | manual validation required | Tool installation only; no enumeration or programming |
| FS-UAE/VICE interactive use | manual validation required | Helpers are bounded and isolated; legal ROM/runtime material is user supplied |
| SyncTERM, NetRunner and BBS art GUIs | manual validation required | Fixtures validate locally; no public BBS, serial device, phonebook or GUI launch in CI |
| GitHub/Aminet/itch.io publication | intentionally not runtime validated | Plan/stage/validate and mocked safety paths only; real publication is explicit and forbidden in ordinary CI |
| Backup restore | container validated as conflict-safe plan | Archive creation/verification and restore planning run against a fake home; restoration never overwrites automatically |

`runtime_validation_complete` therefore remains false for M1 source releases.
This is an honest manual-validation limitation, not a source acceptance blocker.
With strict external provenance closed, the M1 classification is
`COMPLETE_WITH_MANUAL_RUNTIME_VALIDATION`; this does not change any row above.
