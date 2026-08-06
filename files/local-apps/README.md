# Optional local applications

Official, versioned Linux artifacts may be placed here for applications that do
not have a stable official APT/Flatpak/npm channel on the supported release.
This directory is gitignored (except this README) so binaries and archives are
never committed.

Supported opt-in consumers:

- **Pinokio** — official DEB. Set `install_pinokio` and `pinokio_deb_filename` in
  `group_vars/all.yml`; the `ai` role installs it when present.
- **LosslessCut** — official AppImage. Set `install_losslesscut` and
  `losslesscut_artifact_path` and re-run `content_creator`.
- Other niche applications (Furnace, OpenMPT, FamiStudio, ChipTone, Material
  Maker, Ghidra, etc.) remain manually managed — this repository does not scrape
  or guess download URLs.

Rules:

- Only place official, versioned artifacts.
- Never set a filename without the artifact actually being present.
- Update the `group_vars/all.yml` variable that references the file.
- Re-run the relevant profile after adding a file.

See also `docs/local-artifacts.md`.
