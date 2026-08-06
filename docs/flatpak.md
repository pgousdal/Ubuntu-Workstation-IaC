# Flatpak policy

Flatpak desktop applications are tracked with an enriched typed model in
`group_vars/all.yml`. Every entry carries the full metadata needed by the
installer (`roles/flatpak_mgmt`) and by verification (`make verify` /
`make doctor`, which both consume the mirrored `flatpaks:` section of
`scripts/tool_inventory.yml`):

```yaml
<profile>_flatpak_apps:
  - id: org.example.App            # Flathub app ID (never guessed)
    name: Example App              # display name (kept through verify/doctor)
    profile: <profile>             # owning profile (gamedev | pixelart)
    enabled: true                  # install + verify this app
    required: true                 # fail when unavailable on the remote
    license_sensitive: false       # commercial / license-bound → opt-in only
    fallback: "hint when skipped"  # for optional / disabled apps
```

## Mechanics

`roles/flatpak_mgmt` (used by `gamedev` and `pixelart`):

- **Disabled apps** (`enabled: false`) are never queried, installed, or verified
  as failing; they are reported as intentionally disabled. License-sensitive
  apps default to disabled and stay opt-in.
- **Enabled apps** are checked with `flatpak remote-info --system flathub <id>`:
  - **required** (`required: true`) — provisioning **fails** if the app is not on
    the remote.
  - **optional** (`required: false`) — a warning (including any `fallback`) is
    printed and the app is skipped.

Nothing is installed silently and no app ID is guessed: `remote-info` must
succeed first.

## Current apps

| App ID | Profile | Enabled | Required | License | Notes |
| --- | --- | --- | --- | --- | --- |
| `org.godotengine.Godot` | gamedev | yes | yes | no | |
| `org.godotengine.GodotSharp` | gamedev | yes | no | no | Community-maintained unofficial Flathub build (.NET). Experimental: the .NET SDK integration is not guaranteed. A future `dotnet` role (not shipped yet) may add the official SDK; nothing installs it today. |
| `org.renpy.RenPy` | gamedev | yes | yes | no | |
| `io.ldtk.LDtk` | gamedev | yes | no | no | Not on Flathub yet (deepnight/ldtk#625); use the official Linux build from https://ldtk.io/download/ |
| `org.aseprite.Aseprite` | pixelart | **no** | no | **yes** | Commercial license required. Disabled by default; set `enabled: true` to opt in. Free alternatives LibreSprite and Pixelorama are installed by the pixelart profile. |
| `com.github.libresprite.LibreSprite` | pixelart | yes | yes | no | |
| `com.orama_interactive.Pixelorama` | pixelart | yes | yes | no | |

## Disabling Flatpak entirely

Set `flatpak_install_optional: false` in `group_vars/all.yml`. The Flathub
remote is then not added and no Flatpak role runs.

## Verification and doctor classifications

`make verify` and `make doctor` classify every app with one of eight statuses:

| Status | Meaning | Fatal? |
| --- | --- | --- |
| `installed_required` | installed, required | no |
| `installed_optional` | installed, optional | no |
| `missing_required` | required but not installed | **yes** |
| `missing_optional` | optional but not installed | no |
| `disabled` | `enabled: false` (e.g. Aseprite) | no |
| `unavailable_on_remote` | not on Flathub for this platform | no |
| `unsupported_on_platform` | Flatpak/remote unavailable on this platform | no |
| `license_sensitive_opt_in` | commercial app, not installed | no |

Both consumers read the same `scripts/tool_inventory.yml` `flatpaks:` section,
which the test suite keeps in sync with `group_vars/all.yml`.
