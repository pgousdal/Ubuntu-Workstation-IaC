# Profiles and dependency model

Release engineering is an explicitly selected reusable module and is not
silently added to a workflow profile.

The `documentation` profile resolves `identity`, `core`, `latex`, then its existing documentation role, excluding unrelated heavy capabilities.

`bbs-developer` composes developer/debugging, the existing networking workflow,
`bbs-terminal`, `bbs-art`, and `retro-debugging`; it is distinct from retro profiles.

`retro-developer` is the development profile; lightweight `retro` remains emulator-only and unchanged.

The developer profile composes `debugging`; GDB, LLDB, and Valgrind moved from the legacy role to that canonical owner without changing the effective developer payload.

The legacy `docker` profile now composes `docker-runtime` without changing its
effective identity/base/docker role order. M1.3 modules pull no unrelated
workflow profiles.

A profile is a user-facing workflow; a module is a reusable capability.
`config/architecture.yml` is canonical, while `profile_roles` remains a checked
M0 compatibility view.

```bash
make profile-plan PROFILE=developer
make profile PROFILE=developer
make verify-profile PROFILE=developer
```

`make profile PROFILE=<name>` applies one profile. Every profile is an ordered
list of roles; the last entry is the profile's own role, the preceding entries
are explicit prerequisites. This means profiles work on a fresh machine without
a prior full installation.

The canonical model lives in `config/architecture.yml`; the table below shows
the equivalent M0 role view retained in `group_vars/all.yml`.

| Profile | Roles applied (prerequisites first) |
| --- | --- |
| base | identity, base |
| developer | identity, base, mise_runtime, toolchains, developer |
| ai | identity, base, mise_runtime, toolchains, ai |
| gamedev | identity, base, gamedev |
| graphics | identity, base, graphics |
| pixelart | identity, base, pixelart |
| audio | identity, base, audio |
| video | identity, base, video |
| content_creator | identity, base, video, content_creator |
| retro | identity, base, retro |
| embedded | identity, base, mise_runtime, toolchains, embedded |
| documentation | identity, base, documentation |
| networking | identity, base, networking |
| docker | identity, base, docker |
| office | identity, base, office |

To see what a profile would do **without applying anything**:

```bash
make profile-plan PROFILE=embedded
# PROFILE=embedded ROLES=identity, base, mise_runtime, toolchains, embedded (5 roles)
```

Notes:

- **identity** is the first role of every profile. It resolves the workstation
  user and home directory from the account database (see
  `docs/architecture.md`).
- **base** installs the apt foundation, the `fd` link, git-lfs for the
  workstation user, and the Flathub remote used by later profiles.
- **toolchains** is pulled in by `ai`, `developer`, and `embedded` because those
  profiles rely on uv tool environments (e.g. `platformio`, `esptool` for
  embedded) or Node/Node CLIs (ai, developer). Its `mise-runtime` prerequisite
  owns only the shared mise binary and activation.
- **gamedev** and **content_creator** only need the Flatpak setup and the apt
  stack from `base`/`video`; they do not pull the full developer toolchain.
- **video** is self-contained (OBS, HandBrake, MKVToolNix, MediaInfo, FFmpeg).
  **content_creator** builds on `video` and adds Kdenlive, yt-dlp, ImageMagick
  and ExifTool.
- **office** installs LibreOffice from Ubuntu's official archive (no PPAs);
  see `docs/packages.md` for the required/optional language-pack split.
- `workstation.yml` applies the union of every profile, so a full install always
  equals the sum of the profiles.

Language platforms are explicit modules in M1.2. Existing profiles and full
`make apply` defaults are unchanged; use `make module MODULE=rust|go|java|dotnet`
to opt into each environment. The `gamedev` profile does not require .NET.

## Profile-scoped verification

`roles/profile_state` records applied profiles and modules in user-owned
schema-v2 `~/.local/state/ubuntu-workstation-iac/state.yml`.
`doctor.sh` and the `verify` role read that manifest so that a component is a
hard requirement only when one of its owning profiles has been applied:

```bash
make verify                       # scope from the manifest (all applied profiles)
make verify-profile PROFILE=office  # scope to a single profile, e.g. office
./scripts/doctor.sh --profile=office --json
```

Required components from profiles that were **not** applied are reported as
`not_in_scope` and are never fatal. A machine with no manifest falls back to the
`base` scope. Legacy M0 `profiles.yml` is read automatically.

## Re-running a profile

Re-running the same profile is idempotent: versioned installers skip when the
expected command already exists, apt/flatpak operations are `changed_when`
guarded, and shell configuration uses idempotent block files.

## Unsupported or optional applications

Applications not available through an official channel are handled explicitly:

- **LosslessCut** is not packaged for Ubuntu. It is opt-in only
  (`install_losslesscut: true` + an official artifact path).
- **Pinokio** has no stable official APT/Flatpak channel; it is installed from an
  official local DEB under `files/local-apps/` only when
  `pinokio_deb_filename` is set.
- **OBS plugins** (Source Record, Move Transition, Advanced Scene Switcher,
  Aitum Vertical) are not auto-installed from unofficial sources. See
  [`docs/content-creator.md`](content-creator.md). WebSocket, Browser Source and
  Virtual Camera are bundled by OBS Studio ≥ 28.
- **arduino-cli** and serial udev rules are opt-in (`docs/embedded.md`).
- Ubuntu 24.04 and 26.04 (amd64) are supported. Other releases or
  architectures **fail** unless `allow_unsupported_release` /
  `allow_unsupported_arch` is set explicitly (`docs/architecture.md`).
- **Aseprite** is commercial and license-sensitive: it stays disabled by default
  and is not installed unless `enabled: true` is set in `pixelart_flatpak_apps`.
  Free alternatives LibreSprite and Pixelorama are installed by the pixelart
  profile.
- **Godot Mono (.NET)** (`GodotSharp`) is a community-maintained optional
  Flatpak; the .NET SDK integration is experimental and not guaranteed. A
  future `dotnet` role may provide the official SDK, but none is shipped today.
M1.4 is exposed as reusable modules rather than new profiles. Apply with
`make module MODULE=cad|electronics|fpga|rf-design`.
