# Conservative workstation rebuild

Backup/restore preserves a narrow set of repository-owned configuration and state; reprovision/rebuild recreates declared capabilities. They are not full disaster recovery.

1. Install a supported Ubuntu amd64 release.
2. Clone this repository.
3. Verify and inspect the local IaC export; optionally plan its repository-owned files.
4. Run profile/module plans.
5. Reapply selected profiles and modules.
6. Restore excluded personal/private data with the user's separate backup system.

The export contains no VM images, projects, credentials, private keys, browser state, proprietary ROMs/SDKs, or remote-backup configuration. M1.8 configures no S3, cloud drive, NAS, SSH, rsync, Borg, or Restic transport.
