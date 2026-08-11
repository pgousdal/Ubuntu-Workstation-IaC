# M1 — Universal Developer Workstation

**Project:** Ubuntu-Workstation-IaC  
**Status:** Draft specification  
**Target:** Ubuntu 24.04 LTS amd64 and Ubuntu 26.04 amd64
**Milestone:** M1  
**Purpose:** Canonical engineering specification for evolving the existing M0 workstation into a modular, reproducible universal developer, creator, electronics, retro-development, and release-engineering workstation.

---

## 1. Vision

Ubuntu-Workstation-IaC shall provide a reproducible, auditable, idempotent workstation configuration for a broad technical workflow without turning the host into an uncontrolled collection of installers.

M1 expands the existing workstation into a modular platform covering:

- general software development
- Python, Node.js, Rust, Go, Java and .NET
- AI-assisted development
- containers and Dev Containers
- infrastructure as code
- Kubernetes client development
- Android command-line development
- game development
- graphics, pixel art, audio and video
- office productivity
- CAD
- electronics, schematic and PCB design
- FPGA/HDL development
- RF design and simulation
- embedded development
- debugging and profiling
- reverse engineering
- retro emulation
- Amiga cross-development
- Commodore 64 cross-development
- BBS development and terminal testing
- documentation and LaTeX
- virtualization
- software quality and secure-development tooling
- packaging and release engineering
- controlled itch.io publishing

The repository remains Infrastructure as Code. Every feature must therefore have a clear ownership model, installation channel, version/update policy, verification contract, and uninstall/recovery story where practical.

---

## 2. Goals

M1 MUST:

1. Introduce a scalable distinction between **profiles** and **modules**.
2. Preserve the existing M0 behavior and migration path.
3. Keep provisioning idempotent and non-destructive.
4. Keep Ubuntu system Python untouched.
5. Prefer official Ubuntu repositories, official upstream repositories, verified release artifacts, Flatpak, or typed local artifacts.
6. Preserve existing working installations under the default `present` policy.
7. Support profile/module planning before mutation.
8. Make doctor and verify aware of applied profiles/modules.
9. Make external side effects explicit and opt-in.
10. Never silently accept commercial or third-party licenses.
11. Never commit secrets, credentials, proprietary ROMs, SDKs, VM images, or user configuration.
12. Provide deterministic machine-readable health and readiness output.
13. Keep CI non-destructive.
14. Support real-machine installation while allowing meaningful static/container validation in CI.
15. Remain understandable to contributors who have not read the project’s development history.

---

## 3. Non-goals

M1 MUST NOT:

- turn the workstation into a production server
- install native PostgreSQL, MariaDB, Redis/Valkey or similar database servers
- install SDR reception/demodulation software
- replace the dedicated SDR/DragonOS workflow
- disable Secure Boot
- auto-accept Android SDK licenses
- auto-accept Oracle VirtualBox Extension Pack licensing
- auto-create or modify public itch.io project pages
- auto-upload releases during provisioning or normal CI
- modify existing kubeconfig credentials
- modify or delete existing VirtualBox VMs
- modify existing emulator phonebooks/configuration
- download copyrighted Amiga/Commodore ROMs or operating-system files
- modify Ubuntu’s system Python environment
- use root-level global npm installs
- rely on unguarded `curl | sh`
- use mutable unofficial binary URLs
- treat optional software as a global verification failure
- add software merely because it exists; every component must support a defined capability

---

## 4. Design principles

### 4.1 Declarative ownership

Every managed component belongs to one or more modules/profiles and is represented in typed metadata.

### 4.2 Conservative mutation

Default behavior is `present`: install when absent, preserve a working installation when present, and report drift rather than silently replacing it.

### 4.3 Official channels first

Preferred order:

1. Ubuntu official archive
2. official upstream package repository
3. official Flatpak/Flathub package where appropriate
4. official versioned release artifact with checksum
5. pinned source build
6. typed local artifact supplied by the user

Unofficial PPAs and random mirrors are prohibited unless explicitly justified and approved in a future milestone.

### 4.4 No hidden license acceptance

License-sensitive software is disabled unless the user explicitly opts in.

### 4.5 Profile-scoped verification

A component is required only when its owning profile/module is in scope.

### 4.6 Separation of host and services

Development services should run in Docker/Compose when practical. Host packages are for workstation capabilities.

### 4.7 Reusable modules

Profiles describe user workflows. Modules describe capabilities.

---

## 5. Architecture

M1 introduces two top-level concepts.

### 5.1 Profiles

Profiles are user-facing workstation configurations.

Canonical profiles SHOULD include:

- `base`
- `developer`
- `ai`
- `office`
- `graphics`
- `pixelart`
- `audio`
- `video`
- `content_creator`
- `gamedev`
- `embedded`
- `electronics`
- `cad`
- `retro`
- `retro-developer`
- `bbs-developer`
- `documentation`
- `networking`
- `docker`

Profiles may compose modules and other profiles through a resolved dependency graph.

### 5.2 Modules

Modules provide independently selectable capabilities.

M1 modules SHOULD include:

- `rust`
- `go`
- `java`
- `dotnet`
- `android`
- `kubernetes`
- `iac`
- `devcontainers`
- `latex`
- `virtualization`
- `debugging`
- `profiling`
- `quality`
- `security-dev`
- `release-engineering`
- `vscodium`
- `workstation-backup`
- `shell`
- `electronics`
- `cad`
- `fpga`
- `rf-design`
- `reverse-engineering`
- `amiga-dev`
- `c64-dev`
- `retro-debugging`
- `bbs-terminal`

### 5.3 Commands

The repository SHOULD support interfaces equivalent to:

```bash
make profile-plan PROFILE=developer
make profile PROFILE=developer

make module-plan MODULE=rust
make module MODULE=rust

make verify
make verify-profile PROFILE=developer
make verify-module MODULE=rust

make doctor
make doctor-json
make preflight
make integration-test
make release-readiness
```

Exact implementation may differ if a cleaner backward-compatible interface already exists.

### 5.4 Dependency requirements

- `identity` MUST resolve before any user-owned installation.
- Dependency graphs MUST be cycle-free.
- Plans MUST be deterministic.
- Duplicate roles/modules MUST collapse to one execution.
- Unknown profile/module names MUST fail before mutation.
- Profile/module plans MUST be testable without host changes.

---

## 6. Applied state

M0 profile state MUST evolve to support both profiles and modules.

Suggested location:

```text
~/.local/state/ubuntu-workstation-iac/state.yml
```

Suggested schema:

```yaml
schema_version: 2
profiles:
  - base
  - developer
modules:
  - rust
  - go
```

Requirements:

- user-owned
- atomic writes
- additive on successful application
- deterministic ordering
- no secrets
- explicit schema version
- documented reset/rebuild behavior
- failed provisioning MUST NOT falsely record success

---

## 7. Runtime management policy

### 7.1 Python

`uv` remains the Python runtime/tool manager.

Requirements:

- Ubuntu system Python is untouched
- supported project runtimes include Python 3.12 and 3.13
- Python CLI tools use isolated `uv tool` environments where suitable
- project dependencies belong in project environments
- do not use system `pip install`

Core developer tools include:

- Ruff
- mypy
- pytest
- pre-commit
- basedpyright
- IPython

### 7.2 mise

`mise` is the default general runtime/version manager.

Use it where technically appropriate for:

- Node.js
- Java
- Go
- Maven
- Gradle
- other compatible developer runtimes

Do not install SDKMAN.

### 7.3 Node.js

Node.js is managed through mise.

pnpm is enabled through Corepack or another user-scoped official mechanism.

Never use:

```bash
sudo npm install -g ...
```

### 7.4 Rust

Rust uses rustup rather than mise unless implementation evidence shows mise provides a materially safer and equally complete Rust toolchain.

Rustup installation MUST be guarded and auditable; do not pipe a remote script directly into a shell.

---

## 8. Core developer environment

Preserve and verify the established core:

- git
- git-lfs
- gh
- ripgrep
- fd
- jq
- yq
- shellcheck
- shfmt
- tmux
- direnv
- build-essential
- tree
- htop
- btop
- uv
- mise
- npm
- pnpm
- Docker CE
- Docker CLI
- containerd
- Buildx
- Docker Compose plugin

AI/developer CLIs remain supported:

- Codex CLI
- Claude Code
- Gemini CLI
- OpenCode
- Aider
- Pinokio

VSCodium remains the primary general editor.

Thonny and Spyder remain available for Python workflows.

---

## 9. Rust module

Module: `rust`

Provide:

- rustup
- stable Rust
- cargo
- rustfmt
- clippy
- rust-analyzer
- cargo-audit
- cargo-edit
- cargo-watch
- cargo-nextest where support is reliable
- optional cargo-expand
- optional cargo-bloat
- optional cargo-asm

Verification SHOULD include:

```bash
rustc --version
cargo --version
rustfmt --version
cargo clippy --version
rust-analyzer --version
```

Optional cargo utilities MUST not make the core Rust module fail.

---

## 10. Go module

Module: `go`

Prefer mise for the Go runtime.

Provide:

- Go
- gopls
- Delve
- staticcheck
- gofumpt
- golangci-lint where an authoritative versioned channel is available

Verification:

```bash
go version
gopls version
dlv version
staticcheck -version
```

User-scoped Go tools MUST not pollute system directories.

---

## 11. Java module

Module: `java`

SDKMAN is explicitly excluded.

Default:

- Temurin/OpenJDK 21 LTS via mise, subject to authoritative availability
- Maven via mise
- Gradle via mise

Pin versions in release configurations rather than relying on `latest`.

Requirements:

- JAVA_HOME is resolved through the runtime manager
- multiple project-specific Java versions remain possible
- no conflicting system-wide JDK ownership
- Ubuntu OpenJDK may be used where required as a bootstrap/runtime dependency

Verification:

```bash
java --version
javac --version
mvn --version
gradle --version
```

---

## 12. .NET module

Module: `dotnet`

Provide a supported .NET SDK using Microsoft’s official Ubuntu-supported channel.

Requirements:

- no silent downgrade
- architecture/platform validation
- explicit version policy
- standard Godot remains independent
- document Godot .NET integration

Verification:

```bash
dotnet --info
dotnet --list-sdks
```

---

## 13. Android module

Module: `android`

Command-line development is the default. Android Studio is optional.

Provide:

- adb
- fastboot
- Android SDK command-line tools
- platform-tools
- build-tools
- sdkmanager
- avdmanager
- configurable platform API
- optional emulator

Suggested variables:

```yaml
android_accept_licenses: false
android_install_emulator: false
android_install_studio: false
android_platform_api: "<pinned>"
android_build_tools_version: "<pinned>"
```

Google’s official archive MUST be used for command-line SDK artifacts.

Licenses MUST NOT be accepted automatically unless the user explicitly enables that behavior.

---

## 14. Kubernetes module

Module: `kubernetes`

Client-side tooling only by default:

- kubectl
- Helm
- k9s
- kubectx
- kubens
- optional kind
- optional minikube
- optional stern

Requirements:

- no cluster creation by default
- no kubeconfig mutation
- no credential output
- no provisioning-time connection to a cluster

---

## 15. Infrastructure-as-Code module

Module: `iac`

Default:

- OpenTofu enabled
- Terraform disabled
- Packer optional
- tflint
- terraform-docs
- optional Terragrunt
- optional static analysis such as Checkov where packaging is appropriate

Suggested defaults:

```yaml
install_opentofu: true
install_terraform: false
install_packer: false
install_terragrunt: false
```

OpenTofu and Terraform MUST retain separate commands.

Document Terraform licensing/channel decisions.

---

## 16. Dev Containers module

Module: `devcontainers`

Depends on Docker.

Provide:

- Dev Container CLI
- VSCodium integration guidance
- portable examples for Python, Node, Rust and generic Ubuntu development

Do not require Microsoft VS Code.

Do not automatically build or open containers during provisioning.

---

## 17. Shell module

Module: `shell`

Bash remains the supported default.

Optional enhancements may include:

- fzf
- bat
- eza
- zoxide
- Starship
- shell completions
- tmux integration

Zsh/Fish may be optional.

Requirements:

- never replace the login shell without explicit opt-in
- never overwrite user dotfiles
- managed shell snippets use clearly delimited blocks
- shell initialization remains idempotent

---

## 18. VSCodium module

Module: `vscodium`

Manage extensions and templates declaratively by capability.

Support extension sets for:

- Python
- C/C++
- Rust
- Go
- Java
- .NET
- Docker
- Dev Containers where compatible
- Godot
- PlatformIO
- Make/CMake
- HDL
- Markdown/YAML
- Ansible

Requirements:

- respect Open VSX availability
- do not assume Microsoft Marketplace compatibility
- optional extension failures are warnings
- user settings are merged conservatively
- never overwrite an existing settings file wholesale

---

## 19. Debugging module

Module: `debugging`

Provide or integrate:

### Native
- GDB
- GDB multiarch
- LLDB
- Valgrind
- GCC/Clang sanitizers

### Python
- pdb
- debugpy
- optional ipdb

### Go
- Delve

### Java
- jdb

### .NET
- netcoredbg where a reliable supported channel exists

### Node
- Node Inspector support/documentation

### Embedded
- OpenOCD
- ARM GDB tooling
- AVR GDB tooling
- ESP debugging integration

The module SHOULD reuse tools owned by other modules rather than duplicate installation logic.

---

## 20. Profiling module

Module: `profiling`

Provide:

- perf
- Valgrind Callgrind
- Valgrind Massif
- heaptrack
- Hotspot
- FlameGraph
- hyperfine
- gprof where applicable

Document permission/kernel limitations for perf.

No unsafe kernel setting changes are allowed automatically.

---

## 21. Quality module

Module: `quality`

Provide a coherent quality toolset including:

- clang-tidy
- cppcheck
- include-what-you-use where practical
- ShellCheck
- shfmt
- Ruff
- mypy
- basedpyright
- pre-commit
- actionlint
- hadolint
- yamllint
- ansible-lint
- markdownlint
- Docker/Compose validation

Avoid installing duplicate language tools if already managed elsewhere.

---

## 22. Security development module

Module: `security-dev`

This is secure software development, not offensive security.

Candidate tools:

- Gitleaks
- Trivy
- Semgrep
- Syft
- Grype
- Cosign
- dependency scanners
- SBOM tooling
- container image scanning

Requirements:

- no exploit frameworks
- no credential harvesting
- no automatic signing-key generation without explicit user action
- scans are local/non-destructive by default

---

## 23. Creative and game-development environment

Preserve existing tools and profile ownership.

### Graphics
- GIMP
- Krita
- Inkscape
- Blender
- Material Maker

### Pixel art
- GrafX2
- LibreSprite
- Pixelorama
- Aseprite opt-in/license-sensitive

### Level design
- Tiled
- LDtk

### Game development
- Godot
- Dialogic project-scoped
- Ren'Py
- ink
- Inky

### Audio/music
- Audacity
- Furnace
- OpenMPT
- FamiStudio
- ChipTone
- other already approved audio tooling

### Video/content
- OBS Studio
- approved OBS plugins
- HandBrake
- FFmpeg
- Kdenlive
- MKVToolNix
- MediaInfo
- yt-dlp
- ImageMagick
- ExifTool

OBS plugins MUST be version/channel audited and must not introduce brittle user configuration overwrites.

---

## 24. Office profile

Preserve the M0.2.2 `office` profile.

LibreOffice remains installed through Ubuntu’s official archive.

Required practical coverage:

- Writer
- Calc
- Impress
- Draw
- Math
- Base support
- GTK/GNOME integration
- English help
- English GB and Norwegian Bokmål localization

Optional:

- Nynorsk localization
- Norwegian spell-check packages

Verification remains profile-scoped.

---

## 25. CAD module

Module: `cad`

Provide:

- FreeCAD
- OpenSCAD
- SolveSpace
- MeshLab
- optional PyCAM where packaging is healthy

Blender may be reused for mesh workflows.

The module SHOULD support mechanical design and 3D-print-oriented modeling without introducing a full slicer farm or printer-management stack unless explicitly added later.

---

## 26. Electronics module

Module: `electronics`

Provide a complete open electronics workflow:

- KiCad
- KiCad symbols
- KiCad footprints
- KiCad 3D models where packaging is practical
- ngspice
- Qucs-S
- sigrok
- PulseView

Reuse embedded tools such as:

- OpenOCD
- avrdude
- esptool
- PlatformIO

Requirements:

- official channels
- no proprietary component libraries committed
- project libraries remain project-owned
- verify GUI packages without launching them

---

## 27. FPGA module

Module: `fpga`

Prefer OSS CAD Suite as the coherent open FPGA distribution where its authoritative release policy is suitable.

Capability target:

- Yosys
- nextpnr
- openFPGALoader
- GTKWave
- Verilator
- Icarus Verilog
- GHDL
- SymbiYosys
- Project IceStorm
- Project Trellis
- Project Apicula
- optional Amaranth HDL

Requirements:

- pin official OSS CAD Suite release
- architecture mapping
- checksum verification
- user-controlled installation location
- no automatic vendor-license acceptance
- FPGA vendor suites such as Vivado/Quartus remain local-artifact/optional future integrations

Verification SHOULD cover representative binaries.

---

## 28. RF design module

Module: `rf-design`

RF design is allowed. SDR reception/demodulation remains excluded.

Provide or support:

- GNU Octave
- scikit-rf in an isolated Python environment
- NumPy
- SciPy
- matplotlib
- SymPy
- JupyterLab
- KiCad RF-oriented workflow
- Smith chart tooling
- transmission-line/impedance calculations
- optional OpenEMS
- optional antenna-design utilities with reliable channels

Explicitly excluded:

- GNU Radio
- GQRX
- SDRangel
- CubicSDR
- rtl_433
- SDR receiver drivers/stacks installed solely for radio reception

Tests MUST enforce this distinction.

---

## 29. Embedded profile

Preserve and expand the existing embedded workflow.

Target hardware families include:

- Arduino
- AVR
- ESP32
- ARM microcontrollers
- STK500-compatible programming workflows

Provide/integrate:

- Arduino CLI
- PlatformIO
- avrdude
- esptool
- OpenOCD
- dfu-util
- appropriate compilers/debuggers
- serial tooling
- udev guidance

USB/udev changes MUST be minimal, explicit and documented.

---

## 30. Reverse-engineering module

Module: `reverse-engineering`

Provide a broad binary-analysis environment:

- Ghidra
- Cutter
- Rizin
- radare2
- binwalk
- ImHex
- Bless or another lightweight hex editor
- hexedit
- xxd
- binutils
- elfutils
- patchelf
- strace
- ltrace
- apktool
- jadx
- dex2jar
- Capstone
- Keystone
- Unicorn
- QEMU user-mode where appropriate

Optional:

- Frida
- angr
- Binary Ninja local artifact
- IDA Free local artifact

Proprietary tools MUST be opt-in local artifacts and MUST NOT be downloaded or licensed automatically.

---

## 31. Retro profile

The existing `retro` profile remains lightweight and focused on running/testing historical platforms.

Preserve suitable emulator coverage such as:

- FS-UAE
- VICE
- Hatari
- DOSBox-X
- ScummVM
- MAME

Cross-development toolchains belong in separate modules.

---

## 32. Amiga cross-development module

Module: `amiga-dev`

Provide a practical classic Amiga cross-development environment.

### 32.1 Toolchains

Support individually configurable:

- m68k-amigaos GCC
- matching binutils
- VBCC
- VASM
- VLINK

Possible model:

```yaml
amiga_primary_toolchain: gcc
amiga_toolchains:
  gcc:
    enabled: true
  vbcc:
    enabled: true
  vasm_vlink:
    enabled: true
```

Use authoritative upstream sources, pinned versions/commits and checksums where available.

Build from pinned source when a trustworthy binary channel is unavailable.

### 32.2 SDK/NDK and proprietary files

Use typed local artifacts for:

- Amiga NDK
- Kickstart ROMs
- Workbench/system files
- commercial compiler components

Example:

```yaml
amiga_ndk_enabled: false
amiga_ndk_archive: ""
amiga_kickstart_path: ""
amiga_workbench_path: ""
```

No proprietary files or download links are committed.

### 32.3 Build integration

Provide:

- Make templates
- CMake toolchain file
- optional Meson cross file
- Amiga Hunk executable support
- raw binary support
- ADF creation/inspection where reliable
- HDF/directory-backed workflows where practical
- LHA tooling

### 32.4 FS-UAE integration

Provide helpers equivalent to:

```bash
make amiga-build
make amiga-run
make amiga-test
make amiga-clean
```

Build-only MUST work without proprietary runtime files when technically feasible.

Emulator execution MUST report missing legal ROM/system artifacts clearly.

Never modify the user’s existing FS-UAE configuration.

### 32.5 Examples

Provide redistributable examples:

```text
examples/amiga/
  c-hello/
  assembly-hello/
  library-or-screen-demo/
```

Each example includes source, license, build instructions, clean target and expected output.

CI MUST build examples that do not require proprietary files.

---

## 33. Commodore 64 cross-development module

Module: `c64-dev`

### 33.1 Toolchains

Required:

- cc65
- ca65
- ld65
- 64tass
- ACME

Optional where authoritative and maintainable:

- KickC
- Oscar64
- LLVM-MOS

Default:

```yaml
c64_primary_toolchain: cc65
```

### 33.2 VICE integration

Detect suitable VICE binaries rather than hardcoding one executable.

Support helpers equivalent to:

```bash
make c64-build
make c64-run
make c64-test
make c64-monitor
make c64-clean
```

Automated emulator invocations MUST be bounded by timeouts.

Never modify the user’s existing VICE configuration.

### 33.3 Formats and assets

Support audited tooling for:

- PRG
- D64
- optional CRT
- PETSCII/screen-code conversion
- charset conversion
- sprite/tile conversion
- symbol/map files

### 33.4 Examples

```text
examples/c64/
  cc65-hello/
  ca65-hello/
  64tass-hello/
  sprite-or-screen-demo/
```

At least one example MUST build and be runnable through VICE from a documented target.

---

## 34. Retro-debugging module

Module: `retro-debugging`

Reuse debugging and reverse-engineering modules.

Standardize build output:

```text
build/
  bin/
  images/
  maps/
  symbols/
  listings/
  logs/
```

Support/document:

### Amiga
- emulator monitor/debugger
- symbol maps
- disassembly
- Hunk inspection
- crash-address correlation
- source-level debugging only where genuinely supported

### C64
- VICE monitor
- breakpoints
- watchpoints
- registers
- memory
- disassembly
- labels/symbol loading
- scripted monitor commands

Debug capability MUST be classified honestly as automated, monitor-level, symbolic, source-level, or manual.

---

## 35. BBS terminal module

Module: `bbs-terminal`

Required clients:

- SyncTERM
- NetRunner

Purpose:

- BBS development
- ANSI/CP437 testing
- PETSCII/ATASCII testing
- Telnet/RLogin/SSH/RAW testing where supported
- ZModem/file-transfer testing
- door testing
- terminal-resize testing

### 35.1 SyncTERM

Use an authoritative SyncTERM/Synchronet source or official release.

Requirements:

- preserve phonebooks/configuration
- no public BBS connection during CI
- support representative ANSI/CP437/PETSCII/ATASCII workflows
- verify executable/version non-destructively

### 35.2 NetRunner

Use the official Mystic/NetRunner distribution channel.

Requirements:

- preserve configuration/phonebooks
- audit SDL/runtime dependencies
- checksum official artifacts where possible
- no unofficial mirror when an authoritative source is available

### 35.3 BBS developer profile

Add first-class profile:

```text
bbs-developer
```

Suggested composition:

- developer
- debugging
- networking
- bbs-terminal
- retro-debugging

Amiga/C64 cross-development remains optional rather than mandatory for this profile.

---

## 36. Retro-developer profile

Add:

```text
retro-developer
```

Suggested composition:

- developer
- debugging
- profiling
- reverse-engineering
- retro
- retro-debugging
- amiga-dev
- c64-dev

This is distinct from lightweight `retro`.

---

## 37. LaTeX module

Module: `latex`

Provide a practical TeX environment without installing the full multi-gigabyte distribution by default.

Include:

- TeX Live base/recommended set
- pdfLaTeX
- XeLaTeX
- LuaLaTeX
- latexmk
- biber
- common fonts

Optional:

```yaml
latex_install_full: false
```

Document Pandoc and Quarto integration.

---

## 38. Documentation tooling

Preserve/integrate:

- Quarto
- Pandoc
- Graphviz
- PlantUML
- MkDocs
- MkDocs Material where appropriate
- Doxygen
- Sphinx
- Mermaid CLI
- optional Kroki via Docker
- optional draw.io Desktop
- Vale
- link checking

Documentation tools MUST use appropriate package/runtime ownership rather than ad hoc global installs.

---

## 39. Virtualization module

Module: `virtualization`

VirtualBox is the required M1 desktop virtualization implementation.

Default:

```yaml
install_virtualbox: true
virtualbox_channel: ubuntu
virtualbox_add_user_to_group: true
virtualbox_extension_pack: false
```

Requirements:

- evaluate Ubuntu archive versus Oracle official repository
- choose the safest supportable channel
- detect CPU virtualization support
- report Secure Boot state where practical
- report kernel module state
- never disable Secure Boot
- never alter existing VMs
- never auto-install/accept Extension Pack licensing
- preserve existing VirtualBox configuration
- document logout/login requirements for group membership

Verification:

```bash
VBoxManage --version
```

and non-fatal kernel/module diagnostics.

Document KVM/libvirt as a possible future optional module, not a required M1 implementation.

---

## 40. Workstation backup module

Module: `workstation-backup`

This is configuration/state export, not full personal-data backup.

Support exporting:

- applied profile/module state
- package/report inventory
- Flatpak inventory
- mise runtime versions
- uv tool inventory
- VSCodium extension manifest
- selected non-secret configuration
- local-artifact references without copying restricted artifacts
- release-engineering configuration without credentials

Never automatically back up:

- tokens
- passwords
- SSH private keys
- Butler authentication
- kubeconfig credentials
- browser state
- proprietary ROMs/SDKs

Provide restore documentation and a deterministic inventory format.

---

## 41. Release-engineering module

Module: `release-engineering`

Provide reusable packaging/release support.

Capability targets include:

- Python wheel/sdist
- npm/pnpm package workflows
- Cargo crates
- Go binaries
- Debian packaging
- AppImage
- Flatpak manifests
- Docker/OCI images
- checksums
- SBOM
- signing hooks
- GitHub Releases
- itch.io

Not every project must use every target.

Publishing MUST be separated from build/validation.

Canonical flow:

```text
build -> stage -> validate -> plan -> approve -> publish -> record
```

External publication is never triggered by workstation provisioning.

---

## 42. itch.io support

itch.io is a first-class release target.

Use the official `butler` CLI.

### 42.1 Butler

Requirements:

- authoritative official distribution
- user-scoped installation
- version-aware policy
- checksum verification where official metadata permits
- preserve existing authentication
- never auto-login
- never print credentials

Verification:

```bash
butler version
```

### 42.2 Authentication

Authentication remains manual:

```bash
butler login
```

CI uses secret storage, e.g. a configured Butler API key.

No credentials are committed.

### 42.3 Configuration

Use typed non-secret configuration, for example:

```yaml
itchio_projects:
  - id: example
    enabled: false
    target: "username/project-slug"
    source_dir: "dist/itchio"
    project_page_exists: false
```

Support channel mapping for:

- Linux
- Windows
- macOS
- Android
- HTML5/web

### 42.4 Commands

Provide equivalents of:

```bash
make itch-plan PROJECT=example
make itch-validate PROJECT=example
make itch-status PROJECT=example
make itch-push PROJECT=example CHANNEL=linux
make itch-push-all PROJECT=example
```

`itch-plan` and `itch-validate` MUST have no remote side effects.

Push commands MUST require explicit invocation.

### 42.5 Staging

Use deterministic staging such as:

```text
dist/itchio/<project>/<channel>/
```

Validate:

- path containment
- symlink escape
- executable permissions
- expected entry points
- HTML5 `index.html`
- secrets
- forbidden proprietary retro files
- size/report metadata

### 42.6 Project types

Support documented recipes for:

- Godot
- Ren'Py
- generic Linux tools/games
- HTML5
- Android
- redistributable Amiga/C64 outputs

Never upload ROMs, Workbench files or other proprietary runtime content.

### 42.7 CI/CD

Normal pushes/PRs build and validate only.

Uploads occur only through:

- explicit workflow dispatch
- approved release environment
- or an intentional release tag policy

Use concurrency protection.

Do not rebuild differently in the upload stage if a validated build artifact already exists.

### 42.8 Publication records

After successful publication, store a non-secret local record including:

- schema version
- project
- target
- channel
- user version
- source commit
- source path
- timestamp
- Butler version
- result

Records MUST be atomic and MUST NOT contain credentials.

---

## 43. Local artifact contracts

M1 MUST formalize local artifacts for redistribution-sensitive software/content.

Fields SHOULD include:

- name
- owning module
- enabled
- required
- version
- expected filename
- SHA-256
- legal/source note
- install destination
- extraction mode
- verification method
- uninstall behavior

Use for examples such as:

- Amiga NDK
- Kickstart ROM
- Workbench media
- proprietary reverse-engineering tools
- FPGA vendor suites
- other license-sensitive installers

No restricted artifact is committed.

---

## 44. Package metadata

APT packages, Flatpaks, external artifacts, runtime-managed tools and local artifacts MUST use typed metadata.

At minimum represent:

- name
- channel
- required/optional
- profiles/modules
- enabled
- version policy
- license sensitivity where relevant
- verification command
- platform/architecture constraints

Avoid duplicate package ownership.

---

## 45. Version policy

Support at least:

- `present` — preserve working installed version
- `pinned` — require configured version
- `upgrade` — explicit opt-in upgrade policy where safe

Default remains conservative.

Doctor/verify SHOULD report drift rather than silently mutating.

---

## 46. Checksum policy

External downloadable artifacts MUST support SHA-256 verification.

Development may retain a documented warning mode while checksums are being populated.

Tagged releases SHOULD require strict checksum completeness for all required external artifacts.

Never invent checksums.

Release-readiness MUST enumerate missing checksums.

---

## 47. Doctor

Doctor is a non-destructive local health check.

It MUST understand profiles and modules and classify states such as:

- installed
- missing required
- missing optional
- not in scope
- disabled
- license-sensitive disabled
- version drift
- unsupported platform
- authentication required
- configured but unauthenticated
- requires logout/login
- hardware unavailable
- Secure Boot warning
- local artifact missing
- build-only ready
- emulator-ready
- publish-ready/not publish-ready

JSON output MUST be deterministic and free of secrets.

---

## 48. Verify

Ansible verification MUST consume the same canonical inventory/metadata model as doctor wherever practical.

Requirements:

- profile/module scoping
- no GUI launch
- no network mutation
- no release publishing
- no cluster access
- no VM mutation
- deterministic reporting
- hard failure only for required in-scope components

---

## 49. Preflight

`make preflight` MUST remain non-destructive.

M1 preflight SHOULD validate:

- supported Ubuntu release
- architecture
- identity
- profile/module dependency graph
- duplicate ownership
- package metadata
- official channel policy
- external URL construction
- checksums
- local artifact schema
- license defaults
- runtime-manager configuration
- Android license policy
- kubeconfig safety
- VirtualBox safety
- retro ROM policy
- emulator command timeouts
- release-publishing disabled by default
- secret absence
- no SDR packages
- no native database servers
- no root-level npm
- no unguarded remote shell installers

---

## 50. Release readiness

Release readiness is stricter than development preflight.

It SHOULD report:

- tests
- Ansible syntax
- shell syntax
- integration tests
- profile/module plans
- package availability
- external checksum completeness
- documentation completeness
- CI workflow consistency
- sample builds
- local-artifact policy
- security checks
- release-engineering configuration
- optional itch.io readiness without requiring authentication when publishing is disabled

A source release MUST NOT be blocked because optional proprietary artifacts are absent.

---

## 51. Testing strategy

### 51.1 Static tests

Test:

- YAML parsing
- shell syntax
- Ansible syntax
- dependency graph
- duplicate packages
- typed metadata
- official-source rules
- checksum rules
- license defaults
- profile/module presence
- doctor/verify inventory consistency
- docs examples
- newline at EOF
- no secrets
- no forbidden files

### 51.2 Container integration tests

Use Ubuntu 24.04 and Ubuntu 26.04 environments for safe checks such as:

- APT package availability
- profile/module planning
- identity behavior where feasible
- playbook syntax
- package metadata
- non-GUI verification

### 51.3 Real-machine tests

Clearly distinguish tests requiring a real workstation:

- Flatpak GUI packages
- VirtualBox kernel modules
- Secure Boot behavior
- USB/udev hardware
- FPGA programmers
- Android emulator
- FS-UAE runtime with legal ROMs
- VICE interactive behavior
- SyncTERM/NetRunner GUI behavior

Never claim these passed unless actually executed.

---

## 52. Sample projects

M1 SHOULD add small redistributable examples for key development capabilities.

Required:

```text
examples/
  amiga/
  c64/
  devcontainers/
```

Optional useful examples:

```text
examples/
  rust/
  go/
  java/
  dotnet/
  fpga/
  kicad/
```

Examples MUST:

- have licenses
- avoid machine-specific absolute paths
- be small
- have deterministic build instructions
- avoid proprietary assets

---

## 53. Templates

Reusable templates MAY include:

```text
templates/
  amiga/
  c64/
  devcontainers/
  release/
  itchio/
```

Templates are examples, not user-project mutation.

---

## 54. CI

GitHub Actions MUST remain non-destructive.

CI MUST NOT:

- publish to itch.io during ordinary pushes/PRs
- connect to public BBS systems
- download ROMs
- accept commercial licenses
- mutate external infrastructure
- connect to Kubernetes clusters
- create VMs
- require GUI access for static validation

CI SHOULD:

- run tests
- run syntax checks
- validate all profile/module plans
- validate package metadata
- build redistributable Amiga/C64 examples
- validate release staging with fixtures
- mock/no-op publication paths
- enforce timeouts

---

## 55. Security

M1 MUST preserve these invariants:

- no committed credentials
- no secret output in doctor/CI
- no shell injection through user-selectable profile/module/project/channel variables
- no symlink escape from release staging
- no unvalidated archive extraction
- no automatic remote publishing
- no automatic license acceptance
- no Secure Boot disabling
- no arbitrary privileged installers
- no system Python pollution
- no root-level npm global installs
- no external configuration destruction
- no proprietary ROM redistribution

---

## 56. Documentation

M1 SHOULD add/update:

```text
README.md
CHANGELOG.md
AGENTS.md

docs/
  architecture.md
  profiles.md
  modules.md
  packages.md
  runtime-policy.md
  external-tools.md
  local-artifacts.md
  security.md
  testing.md
  release-checklist.md
  post-install.md
  troubleshooting.md

  rust.md
  go.md
  java.md
  dotnet.md
  android.md
  kubernetes.md
  iac.md
  devcontainers.md
  latex.md
  virtualbox.md

  cad.md
  electronics.md
  fpga.md
  rf-design.md
  reverse-engineering.md
  debugging.md
  profiling.md
  quality.md
  security-development.md

  retro-development.md
  amiga-development.md
  c64-development.md
  retro-debugging.md
  bbs-terminal.md

  release-engineering.md
  itchio.md
  godot-release.md
  renpy-release.md

  milestones/
    M1-universal-workstation.md
```

Avoid unnecessary duplication: this milestone document defines scope; detailed operational material belongs in focused docs.

---

## 57. Proposed M1 implementation slices

M1 is one milestone but SHOULD be implemented in reviewable increments.

### M1.1 — Architecture and state

- profiles/modules
- dependency resolution
- state schema v2
- module planning/application
- doctor/verify module scope
- migration tests

### M1.2 — Language platforms (implemented)

- Rust
- Go
- Java via mise
- .NET
- runtime/version policy

M1.2.1 isolates mise installation/activation in a minimal `mise-runtime`
prerequisite. Legacy `toolchains` retains its M0 uv/Python/Node payload, while
Go and Java reuse mise without pulling that broader capability. Existing state
is resolved compatibly without changing schema v2. Rust remains safe for
development warning mode and explicitly incomplete for strict release checksum
policy until authoritative rustup-init SHA-256 metadata is configured.

### M1.3 — Platform/cloud development (implemented)

- Android
- Kubernetes
- IaC
- Dev Containers
- shell/VSCodium integration

Implemented with user-scoped Android CLI tooling, Kubernetes clients only,
OpenTofu-first IaC, and a Dev Container CLI backed by the reusable existing
Docker capability. License acceptance and external mutations remain explicit.

### M1.4 — Engineering workstation

Status: implemented using Ubuntu archive CAD/electronics/FPGA packages and an
isolated uv-managed scikit-rf environment. Qucs-S remains optional/manual; no
SDR payload or hardware programming is performed.

- CAD
- electronics
- FPGA
- RF design
- embedded integration

### M1.5 — Debugging and analysis

Status: implemented with canonical debugger ownership, non-invasive profiling,
quality tooling, defensive security-development tools, and an open analysis
layer. Isolated Python payloads use uv; heavyweight GUI, specialized
instrumentation, and proprietary tools remain disabled or optional.

- debugging
- profiling
- quality
- security-dev
- reverse engineering

### M1.6 — Retro development

Status: implemented with a pinned authoritative amiga-gcc source build, Ubuntu
C64 toolchains, ROM-free fixtures, bounded isolated emulator helpers, and
monitor/symbol debugging conventions.

- Amiga cross-development
- C64 cross-development
- retro-debugging
- sample builds

### M1.7 — BBS development

Status: implemented with SyncTERM source provisioning, explicit NetRunner,
Moebius, and PabloDraw contracts, isolated Durdraw, and ANSI/CP437/SAUCE tests.

- SyncTERM
- NetRunner
- bbs-terminal
- bbs-developer profile
- local terminal fixtures/tests

### M1.8 — Virtualization and documentation

Status: implemented with Ubuntu-archive VirtualBox, curated Ubuntu TeX Live, the composed documentation profile, and allowlist-only local state export with integrity verification and restore planning.

- VirtualBox
- LaTeX
- documentation toolchain
- workstation backup/state export

### M1.9 — Release engineering

Status: implemented with a generic core-dependent module, canonical versions,
contained staging, manifests/checksums, and explicit target-specific GitHub,
Aminet, and itch.io publication. Provisioning and all quality gates remain
publication-free.

- packaging framework
- GitHub release support
- AppImage/Flatpak/OCI guidance
- itch.io Butler integration
- controlled publication records

### M1.10 — Hardening and release readiness

- full integration suite
- checksum completeness
- docs audit
- CI audit
- security gates
- migration/recovery documentation

Each slice MUST leave the repository in a tested, usable state.

---

## 58. Required global validation

Run all existing gates plus M1-specific plans.

At minimum:

```bash
bash -n scripts/*.sh
python3 -m pytest -q

ansible-playbook --syntax-check \
  -i inventory/localhost.yml \
  playbooks/workstation.yml

ansible-playbook --syntax-check \
  -i inventory/localhost.yml \
  playbooks/profile.yml

ansible-playbook --syntax-check \
  -i inventory/localhost.yml \
  playbooks/profile_plan.yml

ansible-playbook --syntax-check \
  -i inventory/localhost.yml \
  playbooks/verify.yml

make preflight
make integration-test
make check-compose
make release-readiness
git diff --check
```

Once module commands exist, validate representative modules:

```bash
make module-plan MODULE=rust
make module-plan MODULE=go
make module-plan MODULE=java
make module-plan MODULE=electronics
make module-plan MODULE=fpga
make module-plan MODULE=rf-design
make module-plan MODULE=reverse-engineering
make module-plan MODULE=amiga-dev
make module-plan MODULE=c64-dev
make module-plan MODULE=bbs-terminal
make module-plan MODULE=virtualization
make module-plan MODULE=release-engineering
```

And profiles:

```bash
make profile-plan PROFILE=developer
make profile-plan PROFILE=gamedev
make profile-plan PROFILE=electronics
make profile-plan PROFILE=retro
make profile-plan PROFILE=retro-developer
make profile-plan PROFILE=bbs-developer
```

---

## 59. Acceptance criteria

M1 is complete when:

1. Profiles and modules are first-class, planned and state-aware.
2. Existing M0 profiles continue to work or have documented migrations.
3. Rust, Go, Java and .NET development are provisionable.
4. Java uses mise and SDKMAN is not introduced.
5. Android CLI development is provisionable without silent license acceptance.
6. Kubernetes client and IaC tooling are provisionable without external mutation.
7. Dev Containers work with Docker and VSCodium-oriented workflows.
8. CAD and electronics workflows include FreeCAD/OpenSCAD/KiCad and simulation tooling.
9. FPGA development provides a coherent open toolchain.
10. RF design is supported while SDR reception software remains excluded.
11. Debugging, profiling, quality and secure-development tooling are coherent modules.
12. Reverse engineering has a broad open toolset.
13. Amiga source can be cross-built using the documented open toolchain path.
14. C64 C and assembly examples can be cross-built.
15. Retro debugging workflows are documented and testable.
16. SyncTERM and NetRunner are provisionable without overwriting user state.
17. `bbs-developer` and `retro-developer` are first-class profiles.
18. VirtualBox is provisionable without modifying existing VMs or disabling Secure Boot.
19. LibreOffice and existing creative/game/embedded tooling remain supported.
20. Release engineering supports controlled, explicit itch.io publication through Butler.
21. Normal CI never publishes externally.
22. Doctor/verify are deterministic and profile/module scoped.
23. No restricted artifacts or credentials are committed.
24. Preflight and release-readiness cover M1 invariants.
25. Documentation is sufficient for a new contributor to understand and extend the system.

---

## 60. Explicit constraints

The following are release-blocking invariants:

- NO SDR reception/demodulation tooling.
- NO native database-server services.
- NO Ubuntu system Python modification.
- NO root-level global npm installation.
- NO SDKMAN.
- NO unofficial mutable binary downloads.
- NO unguarded remote shell installers.
- NO automatic Android license acceptance.
- NO automatic VirtualBox Extension Pack license acceptance.
- NO Secure Boot disabling.
- NO automatic modification/deletion of existing VMs.
- NO kubeconfig mutation.
- NO public-BBS dependency in CI.
- NO copyrighted Amiga/Commodore ROMs.
- NO Workbench media or proprietary NDK content committed.
- NO automatic itch.io upload.
- NO credentials in Git.
- NO silent replacement of existing working installations under default policy.
- NO broad architecture rewrite that discards working M0 safety mechanisms without a migration path.

---

## 61. Implementation instructions for Codex

When implementing M1:

1. Read this specification completely before editing.
2. Inspect the current repository and preserve working M0 conventions where they satisfy M1.
3. Do not implement all slices in one uncontrolled change.
4. Implement one M1.x slice at a time.
5. Before each slice, identify the exact files/roles/tests affected.
6. Keep diffs reviewable.
7. Add tests with implementation.
8. Run the applicable validation gates.
9. Never claim a hardware-, GUI-, emulator-, authentication-, or publication-dependent check passed unless it actually ran.
10. Do not commit unless explicitly instructed.
11. At the end of each slice report:
    - implementation summary
    - architecture decisions
    - package/channel decisions
    - security/licensing decisions
    - tests added/changed
    - validation results
    - skipped checks and why
    - known limitations
    - exact `git status --short`
    - suggested commit message

---

## 62. Suggested first implementation task

Begin with **M1.1 — Architecture and state** only.

Do not install Rust, Go, FPGA tools, VirtualBox, Butler, or other M1 application payloads during M1.1.

M1.1 should establish:

- profile/module distinction
- canonical module registry
- dependency resolution
- `module-plan`
- `module`
- applied-state schema v2
- profile/module-scoped doctor
- profile/module-scoped verify
- backward compatibility with M0 profile state
- deterministic plans
- tests
- documentation

Suggested M1.1 commit message:

```text
feat: add profile-module architecture for M1
```

After M1.1 is reviewed and accepted, proceed to M1.2.

---

# End of M1 specification
