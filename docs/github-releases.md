# GitHub Releases

GitHub Releases use the existing `gh` CLI and authentication. Configuration
provides `owner/repository`, tag prefix, draft/prerelease flags, assets, and
either a Markdown notes file or GitHub-generated notes. Provisioning never
runs `gh auth login` and no token belongs in release configuration.

`make release-github-plan PROJECT=<id>` shows repository, canonical version,
tag, title, notes source, draft/prerelease state, and source commit. Validate
staging with `make release-github-validate`. Publish only with:

```bash
make release-github-publish PROJECT=<id> APPROVE=yes
```

M1.9 requires the configured tag to map exactly to the canonical version and
requires that tag to exist. `create_tag` is false; tags are never created,
moved, forced, or deleted. An existing release fails safely and is never
overwritten. Release assets include the staged files and `SHA256SUMS`.
