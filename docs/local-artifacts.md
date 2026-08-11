# Local artifacts

Release staging excludes restricted local-artifact contracts, ROMs, Workbench,
NDK/SDK content, proprietary payloads, secrets, and symlinked material.

State exports never copy local-artifact payloads such as NDK, ROM, Workbench, proprietary SDK, or BBS archives.

M1.7 NetRunner and Moebius contracts require an authoritative user-supplied
file and explicit SHA-256 before any mutation.

M1.6 adds disabled typed references for Amiga NDK, Kickstart, and Workbench. They support optional SHA-256 checks and are never copied into Git or recorded in state.

`files/local-apps/` and `files/godot-addons/` hold official, versioned artifacts
for applications that have no stable official OS channel on the supported
release, and for per-project Godot add-ons. The directories are gitignored to
keep binaries out of the repository (only their READMEs are tracked).

## Conventions

- Official binaries/archives only. No guessed or unofficial download URLs.
- Name the variable in `group_vars/all.yml` that consumes the file.
- Keep a consumer toggle off by default so an unset/invalid artifact is never
  applied silently.
- Re-run the relevant profile after adding a file.

## Consumers

| Artifact | Variable(s) | Profile |
| --- | --- | --- |
| Pinokio `.deb` | `install_pinokio`, `pinokio_deb_filename` | ai |
| LosslessCut AppImage | `install_losslesscut`, `losslesscut_artifact_path` | content_creator |
| Dialogic ZIP | `dialogic_install`, `dialogic_archive`, `dialogic_project_path` | gamedev (per-project) |
| OBS plugin ZIP | `obs_plugins_enabled` + per-plugin `version` | content_creator |

Any other application placed here is out of scope for automation and is managed
manually; keep the artifact official and versioned and document it.

See also `docs/content-creator.md` (LosslessCut), `docs/godot-dialogic.md`
(Dialogic), and `files/local-apps/README.md` (general pinokio/local apps).
