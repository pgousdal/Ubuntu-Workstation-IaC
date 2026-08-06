# Profiles and dependency model

`make profile PROFILE=<name>` applies one profile. Every profile is an ordered
list of roles; the last entry is the profile's own role, the preceding entries
are explicit prerequisites. This means profiles work on a fresh machine without
a prior full installation.

The model lives in `group_vars/all.yml` under `profile_roles`.

| Profile | Roles applied (prerequisites first) |
| --- | --- |
| base | base |
| developer | base, toolchains, developer |
| ai | base, toolchains, ai |
| gamedev | base, gamedev |
| graphics | base, graphics |
| pixelart | base, pixelart |
| audio | base, audio |
| video | base, video |
| content_creator | base, video, content_creator |
| retro | base, retro |
| embedded | base, toolchains, embedded |
| documentation | base, documentation |
| networking | base, networking |
| docker | base, docker |

Notes:

- **base** is a prerequisite of every profile. It installs the apt foundation,
  the `fd` link, git-lfs for the workstation user, and the Flathub remote used by
  later profiles.
- **toolchains** is pulled in by `ai`, `developer`, and `embedded` because those
  profiles rely on uv tool environments (e.g. `platformio`, `esptool` for
  embedded) or Node/Node CLIs (ai, developer).
- **gamedev** and **content_creator** only need the Flatpak setup and the apt
  stack from `base`/`video`; they do not pull the full developer toolchain.
- **video** is self-contained (OBS, HandBrake, MKVToolNix, MediaInfo, FFmpeg).
  **content_creator** builds on `video` and adds Kdenlive, yt-dlp, ImageMagick
  and ExifTool.
- `workstation.yml` applies the union of every profile, so a full install always
  equals the sum of the profiles.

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
- Currently only amd64 is validated.