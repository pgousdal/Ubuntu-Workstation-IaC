# Flatpak policy

Flatpak desktop applications are tracked with a typed model in
`group_vars/all.yml`:

```yaml
<profile>_flatpak_apps:
  - id: org.example.App
    required: true
  - id: io.example.Optional
    required: false
    fallback: "hint shown when skipped"
```

## Mechanics

`roles/flatpak_mgmt` (used by `gamedev` and `pixelart`) runs
`flatpak remote-info --system flathub <id>` for every entry:

- **required** (`required: true`) — provisioning **fails** if the app is not on
  the remote.
- **optional** (`required: false`) — a warning is printed (including any
  `fallback` hint) and the app is skipped.

Nothing is installed silently and no app ID is guessed: `remote-info` must
succeed first.

## Current apps

| App ID | Profile | Required | Notes |
| --- | --- | --- | --- |
| `org.godotengine.Godot` | gamedev | yes | |
| `org.godotengine.GodotSharp` | gamedev | no | Unofficial Flathub build (.NET) |
| `org.renpy.RenPy` | gamedev | yes | |
| `io.ldtk.LDtk` | gamedev | no | Not on Flathub yet (deepnight/ldtk#625); use the official Linux build from https://ldtk.io/download/ |
| `org.aseprite.Aseprite` | pixelart | yes | |
| `com.github.libresprite.LibreSprite` | pixelart | yes | |
| `com.orama_interactive.Pixelorama` | pixelart | yes | |

## Disabling Flatpak entirely

Set `flatpak_install_optional: false` in `group_vars/all.yml`. The Flathub
remote is then not added and no Flatpak role runs.

## Verify

`verify_flatpak_apps` is derived from the typed lists and checked by
`make verify` against `flatpak list` (reported, never fatal).