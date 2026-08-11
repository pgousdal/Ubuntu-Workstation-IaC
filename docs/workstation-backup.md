# Workstation backup and state export

This capability exports only repository-managed state. It is not a home-directory or disk backup. The schema-v1 JSON manifest uses portable `~/...` sources and `home/...` archive paths, records classification, required status, size, and SHA-256, and never stores file contents or credentials in metadata.

The allowlist currently covers schema-v2 applied state, its optional legacy state file, and an optional dedicated managed shell snippet. It never recursively walks `$HOME`. SSH/GPG keys, cloud and Docker credentials, kubeconfig, browser/password-manager state, projects, Downloads, VM disks/directories, Android signing keys, `.env` secrets, BBS phonebooks, and proprietary local artifacts are excluded by design. Local-artifact payloads are never copied.

Use `make workstation-backup-plan BACKUP_HOME=/safe/home`, `make state-export BACKUP_HOME=/safe/home`, and `make workstation-backup BACKUP_HOME=/safe/home DEST=/explicit/export.tar.gz`. Creation refuses overwrite, uses atomic finalization, deterministic member order/metadata, embeds `manifest.json` and `state-export.json`, and writes a SHA-256 sidecar. `make workstation-backup-verify BACKUP=...` validates the sidecar, schema, paths, member types, per-entry hashes, and exact expected members without restoring.

`make workstation-restore-plan BACKUP=... BACKUP_HOME=/target/home` implements inspect/validate/plan only. It reports creates and conflicts, never extracts or overwrites. Reapply packages through profiles/modules after inspection; file restoration remains an explicit future workflow.
