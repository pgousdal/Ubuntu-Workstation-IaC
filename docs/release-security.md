# Release security

Release configuration contains no credentials. Staging is repository-contained,
never the repository root, does not follow symlinks, and rejects traversal,
VCS/cache directories, common secret/key names, and proprietary Amiga material.
Only manifest-listed, checksum-verified staged paths are published.

Provisioning, doctor, verify, preflight, integration tests, and ordinary CI do
not publish, authenticate, create tags, contact Aminet, or push with Butler.
Publication needs a target-specific command and `APPROVE=yes`. GitHub refuses
existing releases, Aminet provides upload-only operations, and Butler uses an
explicit channel/version. Records contain hashes and tool versions, never
tokens/passwords. Signing hooks are disabled and never generate keys.
