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

1. checks availability of every `pm_required` package (`apt-cache show`),
2. fails when a required package is unavailable,
3. installs required packages (`state: present`),
4. checks and installs available optional packages,
5. warns about unavailable optional packages.

## Adding a package

1. Add it to the relevant `<role>_packages` list in `group_vars/all.yml`.
2. If it is only sometimes present, add it to `<role>_packages_optional`.
3. Reference it in `scripts/tool_inventory.yml` if the doctor/verify gates
   should check for it.

## If a package is not in the archive

Do **not** guess a mirror URL or add an unofficial PPA. Provide a documented,
opt-in local artifact (see `docs/local-artifacts.md`), or a pinned `get_url`
from an official release (see `docs/external-tools.md`).
