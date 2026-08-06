# Content creator foundation

The `content_creator` profile builds on `video` and adds streaming/editing
assistant tooling. It is the OBS/content-creator foundation.

## Included applications

| Tool | Channel |
| --- | --- |
| OBS Studio | apt (`obs-studio`) |
| HandBrake (+ CLI) | apt |
| FFmpeg | apt |
| MKVToolNix (+ GUI) | apt |
| MediaInfo | apt |
| Kdenlive | apt |
| yt-dlp | apt |
| ImageMagick | apt |
| ExifTool | apt (`libimage-exiftool-perl`) |
| LosslessCut | **opt-in local artifact** (not packaged for Ubuntu) |

`content_creator` builds on the `video` profile (OBS/HandBrake/MKVToolNix/
MediaInfo/FFmpeg) and adds Kdenlive, yt-dlp, ImageMagick, and ExifTool.

## OBS Studio built-in features (no plugin needed)

Since OBS Studio 28, the following are bundled and need **no** third-party plugin:

- OBS WebSocket (default WebSocket server port 4455)
- Browser Source
- Virtual Camera

The `video` role prints a note to this effect instead of installing plugins.

## Third-party OBS plugins

Plugins such as Source Record, Move Transition, Advanced Scene Switcher, and
Aitum Vertical are **never installed automatically** from unofficial sources,
and no download URL is ever guessed. The repository tracks them in
`group_vars/all.yml` (`obs_plugins`) as versioned **installation contracts**,
each with:

- `version` — pinned plugin version (empty = not enabled)
- `checksum_sha256` — optional integrity pin
- `destination` — where the plugin lands (under `~/.config/obs-studio/plugins/`)
- `uninstall` — the exact removal command
- `available_on_flathub` — bundled/integrated apps are marked accordingly

Enabling `obs_plugins_enabled: true` only **reports** the contracts. To install
a plugin, place its official zip at
`files/local-apps/obs-plugins/<name>.zip`, set the plugin's `version`, and
re-run the `content_creator` profile; the role unarchives it to
`destination`'s parent only when an artifact exists. Bundled features (Virtual
Camera, Browser Source, WebSocket) need no install.

Check your OBS build for bundled features:

```bash
obs --version
# WebSocket: OBS -> Tools -> WebSocket Server Settings (bundled since 28)
```

## LosslessCut

LosslessCut is not in the Ubuntu archive. To use it:

1. Download the official AppImage for your architecture from the project's
   official release page.
2. Place it under `files/local-apps/`.
3. Set `install_losslesscut: true` and
   `losslesscut_artifact_path: files/local-apps/losslesscut.AppImage`
   in `group_vars/all.yml`.
4. Re-run `make profile PROFILE=content_creator`.

No download URL is guessed by this repository.
