# Release engineering

The `release-engineering` module depends only on `core`. It installs the local
release helpers, LhA inspection support, and the official Butler CLI. It does
not depend on `amiga-dev`, `docker-runtime`, `toolchains`, or `security-dev`.

Projects are declared in `config/release_projects.yml`, a deterministic JSON
document (and therefore a strict YAML subset). Each entry has an internal ID,
enabled flag, configured canonical version source, repository-contained
staging root, and non-secret target objects. The examples use a version file;
Git tags, explicit values, and explicitly enabled overrides are also supported.
All target versions derive from the one resolved value.

The lifecycle is `build -> stage -> validate -> plan -> approve -> publish ->
record`. Use `make release-plan PROJECT=...`, then `make release-stage`, and
`make release-validate`. Plans never mutate. Staging is always
`dist/releases/<project>/<version>/`; it rejects traversal, symlinks, secret-like
paths, VCS/cache content, ROMs, and Workbench-like material. It writes a sorted
`SHA256SUMS` and schema-1 JSON manifest with source commit and artifact metadata.

Publication is target-specific and requires `APPROVE=yes`. There is no generic
`make release` or multi-target publish target. A failure produces no success
record. Earlier target successes are not rolled back, so operators publish one
target at a time and can see partial completion in `make release-records`.
Records are atomic, non-secret JSON under
`~/.local/state/ubuntu-workstation-iac/releases/` and mean only that the local
command succeeded.

Syft may generate optional SPDX JSON or CycloneDX JSON before staging when the
`security-dev` module is installed. Cosign/GPG are optional external hooks:
configuration and an explicit operator command are required. This module never
generates keys, searches for private keys, or initiates OIDC signing.

Godot and Ren'Py exports remain project-owned: export without GUI automation,
point a configured channel source at that output, stage, validate, then push.
HTML5 exports require `index.html`; the itch.io page must separately be set to
HTML/playable in its web settings.
