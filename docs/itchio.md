# itch.io publishing

Butler is installed user-scoped from itch.io's official automation-friendly
Broth stable selector. The official `LATEST` selector is mutable, so metadata
calls it `present` and records the detected version; it is not falsely claimed
as pinned. Installation uses Ansible `get_url` and never `curl | sh`.

Authentication is manual with `butler login`. The role neither runs login nor
stores/prints credentials. A configured `user/project` page must already exist.
Channels are lower-case kebab-case and project-defined, including retro or
HTML5 channels. Every push passes the canonical version with `--userversion`.

Use `make release-itch-plan`, `make release-itch-validate`, and then:

```bash
make release-itch-publish PROJECT=game CHANNEL=linux-amd64 APPROVE=yes
```

Planning remains repository-side and offline. Operators may additionally run
Butler `push --dry-run` after local validation; `push-preview` is not automatic
because it authenticates and queries the existing remote build. HTML5 needs an
`index.html`, and upload alone does not enable browser play on the project page.
