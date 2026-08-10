# Package policy

Installed `apt` packages are grouped per profile. Every package goes through the
shared `roles/apt_mgmt` mechanism, which queries `apt-cache show` first. The only
raw-`apt` exceptions are the Docker official repository (`roles/docker`, whose
packages are not in the Ubuntu archive) and the local-DEB Pinokio install
(`roles/ai`); both are documented in their roles and audited by the tests.

## Required vs optional

- **required** — the package is core to its profile. If it is not available in
  the Ubuntu archive for the detected release, provisioning **fails** with an
  actionable message (never a silent skip or silent break).
- **optional** — installed only when available in the archive, with a warning
  otherwise. Optional lists are opt-in extensions.

## Implementation

Each package role calls:

```yaml
- ansible.builtin.include_role:
    name: apt_mgmt
  vars:
    pm_required: "<role>_packages"
    pm_optional: "<role>_packages_optional | default([])"
```

`apt_mgmt`:

1. resolves the explicit release override in `apt_package_overrides`,
2. checks availability of every effective required package (`apt-cache show`),
3. fails when a required package is unavailable,
4. installs required packages (`state: present`),
5. checks/installs optional packages and warns when unavailable.

`config/platform.yml` records the 24.04/26.04 archive audit. All managed names
are available on both, so both release overrides are empty. `main`, `universe`,
and `multiverse` are required; only VICE uses multiverse.

## Adding a package

1. Add it to the relevant `<role>_packages` list in `group_vars/all.yml`.
2. If it is only sometimes present, add it to `<role>_packages_optional`.
3. Reference it in `scripts/tool_inventory.yml` if the doctor/verify gates
   should check for it.

## If a package is not in the archive

Do **not** guess a mirror URL or add an unofficial PPA. Provide a documented,
opt-in local artifact (see `docs/local-artifacts.md`), or a pinned `get_url`
from an official release (see `docs/external-tools.md`).

## LibreOffice (office profile)

The `office` profile installs LibreOffice from Ubuntu's **official archive**
only — no PPA, no `get_url` installer. All of the following were verified
resolvable on Ubuntu 24.04 and 26.04 (amd64) in the integration tests:

- **required** (`office_packages`): `libreoffice` (metapackage pulling
  Writer/Calc/Impress/Draw/Math/Base + `python3-uno`), `libreoffice-gtk3` +
  `libreoffice-gnome` (desktop integration), `libreoffice-help-en-us`
  (English help), and `libreoffice-l10n-en-gb` + `libreoffice-l10n-nb`
  (English GB + Norwegian Bokmål UI).
- **optional** (`office_packages_optional`, installed when present, warn
  otherwise): `libreoffice-l10n-nn` (Nynorsk), `myspell-nb`, `myspell-nn`
  (Norwegian spell-check dictionaries).

`libreoffice-help-nb` (Norwegian help) is **not** available in the Ubuntu 24.04
archive, so it is intentionally not listed; English help is used instead.
