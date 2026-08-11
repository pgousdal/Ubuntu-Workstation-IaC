# Supported platforms

M1.9 supports Ubuntu 24.04 and 26.04 amd64. `gh`/`lha` are Ubuntu packages;
Butler is a generic Linux amd64 artifact from official itch.io Broth.

M1.8 uses official Ubuntu archive packages on 24.04 and 26.04 amd64. Oracle repository support is not claimed for Ubuntu 26.04.

M1.7 targets Ubuntu 24.04/26.04 amd64 and labels generic source, uv, and manual
channels accurately rather than calling them Ubuntu-native.

M1.6 uses Ubuntu archive `cc65`, `64tass`, `acme`, `vice`, and `lha` on 24.04/26.04 amd64. Amiga GCC is a generic pinned source build, never described as Ubuntu-native.

M1.5 required package names are audited for Ubuntu 24.04 and 26.04 amd64. Release-varying analysis packages are optional and checked by `apt_mgmt`; absence warns without silently choosing another source.

M1.3 targets Ubuntu 24.04 and 26.04 amd64. Android, Kubernetes, and IaC use
OS-independent upstream artifacts; this indicates binary portability rather
than a vendor distro-support promise. Dev Containers also depends on Docker's
explicit per-release official repository mapping.

| Platform | Architecture | Status |
| --- | --- | --- |
| Ubuntu 24.04 LTS | amd64 (`x86_64`) | supported |
| Ubuntu 26.04 LTS | amd64 (`x86_64`) | supported |
| Ubuntu other | amd64 | unsupported unless `allow_unsupported_release` |
| Ubuntu | arm64 | best-effort only with `allow_unsupported_arch`; not validated |
| Debian | any | unsupported |

The canonical machine-readable policy is split between `group_vars/all.yml`,
`scripts/tool_inventory.yml`, and the audited evidence in
`config/platform.yml`; preflight asserts that they agree.

Both supported releases expose all 99 managed APT package names. No release
override is active. The package set requires Ubuntu `main`, `universe`, and
`multiverse` (`vice` is the sole multiverse package). These components are
enabled idempotently through Ubuntu's official `add-apt-repository` mechanism.

Docker CE is the only implemented external APT channel. The vendor-published
`noble` and `resolute` suites are declared explicitly; an undeclared release
fails instead of substituting an older codename. VSCodium remains planned and
does not configure an external repository in M1.1.1.

Flatpak IDs are release-independent. The Ubuntu `flatpak` host package is
available on both targets; required/optional, scope, LDtk fallback, GodotSharp,
and Aseprite policies are unchanged. Existing uv, mise, Node/Corepack, Python
CLI, AI CLI, Mermaid, inkjs, and optional Arduino CLI artifacts use GNU/Linux
architecture mappings rather than Ubuntu codenames, so no 26.04 fallback is
needed.
M1.2 audit: rustup, mise Go, and mise Temurin/Maven/Gradle use Linux amd64
artifacts independent of the Ubuntu codename. .NET 10 is in the built-in
Canonical archive on both 24.04 and 26.04; Microsoft documents that its own
package feed is not the Ubuntu channel. See `config/platform.yml`.
# M1.4 audit note

CAD, electronics, and FPGA packages are audited per release in
`config/platform.yml`. Ubuntu 24.04 and 26.04 may ship different application
major versions. This project claims archive availability, not upstream Ubuntu
certification. Qucs-S is not treated as available on both releases.
