# Conservative workstation rebuild

Backup/restore preserves a narrow set of repository-owned configuration and state; reprovision/rebuild recreates declared capabilities. They are not full disaster recovery.

1. Install a supported Ubuntu amd64 release.
2. Clone this repository.
3. Verify and inspect the local IaC export; optionally plan its repository-owned files.
4. Run profile/module plans.
5. Reapply selected profiles and modules.
6. Restore excluded personal/private data with the user's separate backup system.

State migration is read-only until a successful apply writes schema v2. M0
profile-only state migrates its explicit profiles only. Early M1 state retains
its explicit modules; legacy `toolchains` remains compatible with the current
`mise-runtime` prerequisite but does not get silently rewritten or inferred.
Corrupt, unknown-schema, or non-mapping state fails with an actionable error.

To recover, first copy the state file outside its state directory. Repair it to
schema v2 with explicit, actually applied profiles/modules, or move it aside and
rebuild by reapplying the desired profile/module plans. Never populate state by
guessing from binaries on PATH. Manual removal is not required for supported
migrations; moving corrupt state aside is an explicit recovery action.

The export contains no VM images, projects, credentials, private keys, browser state, proprietary ROMs/SDKs, or remote-backup configuration. M1.8 configures no S3, cloud drive, NAS, SSH, rsync, Borg, or Restic transport.
