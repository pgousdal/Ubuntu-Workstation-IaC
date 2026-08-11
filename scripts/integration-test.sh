#!/usr/bin/env bash
#
# integration-test.sh - safe, containerized integration checks that never touch
# the host machine. Requires Docker. Run via `make integration-test`.
#
# What it does:
#   1. Static gates already covered by `make check` are NOT repeated here.
#   2. Builds a throwaway Ubuntu release container, installs ansible-core + pyyaml,
#      creates a non-root test user, and runs:
#        - Ansible syntax checks for every playbook
#        - the identity role (user/home resolution from the account database)
#        - profile_plan for every selectable profile
#      inside the container as the test user (no sudo on the host).
#   3. Compose files are validated on the host with `docker compose config`
#      (this does not start services).
#
# No host package is installed, no group membership is changed, and no
# container state survives the run.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UBUNTU_RELEASE="${UBUNTU_RELEASE:-24.04}"
case "$UBUNTU_RELEASE" in 24.04|26.04) ;; *) echo "ERROR: unsupported integration fixture: $UBUNTU_RELEASE" >&2; exit 2 ;; esac
IMAGE="ubuntu:$UBUNTU_RELEASE"
CONTAINER="devstation-integration-$RANDOM"

cleanup() {
  docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
}
trap cleanup EXIT

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker is required for integration-test." >&2
  exit 2
fi

echo ">>> Validating Compose projects (config only, nothing started)"
for d in ai databases documentation testing web; do
  docker compose -f "$ROOT/compose/$d/compose.yml" config >/dev/null
  echo "    compose/$d OK"
done

echo ">>> Starting throwaway Ubuntu $UBUNTU_RELEASE container ($IMAGE)"
docker run --name "$CONTAINER" -d --workdir /repo \
  -v "$ROOT":/repo "$IMAGE" sleep infinity >/dev/null

echo ">>> Installing ansible-core + pyyaml inside the container"
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq python3-venv make >/dev/null
  python3 -m venv /opt/validation
  /opt/validation/bin/pip install -q ansible-core pyyaml
  groupadd -g 2000 testuser
  useradd -m -u 2000 -g 2000 -s /bin/bash testuser
' >/dev/null
echo "    bootstrap OK"

echo ">>> Running identity role resolution (as testuser)"
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export PATH="/opt/validation/bin:$PATH:/root/.local/bin:/usr/local/bin"
  cat > /tmp/identity_check.yml <<EOF
- name: identity resolution check
  hosts: all
  gather_facts: false
  vars_files:
    - /repo/group_vars/all.yml
  roles:
    - identity
EOF
  ansible-playbook -i inventory/localhost.yml \
    -e workstation_user_override=testuser /tmp/identity_check.yml 2>&1 \
    | grep -q "Provisioning for user .testuser. with home .*/testuser" \
    || { echo "FAIL: identity did not resolve testuser home"; exit 1; }
  echo "    identity OK"
'

echo ">>> Managed package availability in the Ubuntu $UBUNTU_RELEASE archive"
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive
  /opt/validation/bin/python3 - <<EOF
import sys, yaml
d = yaml.safe_load(open("/repo/group_vars/all.yml"))
platform = yaml.safe_load(open("/repo/config/platform.yml"))
packages = []
for key, values in d.items():
    if isinstance(values, list) and ("packages" in key or key.endswith("_apt_packages")):
        packages.extend(p for p in values if isinstance(p, str))
release = next(line.split("=", 1)[1].strip().strip(chr(34)) for line in open("/etc/os-release") if line.startswith("VERSION_ID="))
override = d["apt_package_overrides"][release]
packages = [override["replace"].get(p, p) for p in packages if p not in override["remove"]]
packages = [p for p in packages if p not in platform["package_audit"]["unavailable"][release]]
print(" ".join(dict.fromkeys(packages)))
EOF
' > /tmp/managed_pkgs.$$ 2>/dev/null
REQ="$(sed -n 1p /tmp/managed_pkgs.$$)"
rm -f /tmp/managed_pkgs.$$
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  missing=0
  for package in '"$REQ"'; do
    if ! apt-cache show "$package" >/dev/null 2>&1; then
      echo "FAIL: package unavailable: $package" >&2
      missing=1
    fi
  done
  if [[ "$missing" -eq 0 ]]; then
    echo "    all managed packages resolvable in the selected Ubuntu archive"
  else
    echo "FAIL: one or more managed packages are not available in the Ubuntu archive" >&2
    exit 1
  fi
'
echo ">>> Managed package archive availability OK"

echo ">>> Building redistributable C64 fixtures"
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive
  apt-get install -y -qq cc65 64tass acme >/dev/null
  install -m 0755 /repo/roles/retro_debugging/files/retro-prg-info /usr/local/bin/retro-prg-info
  for project in cc65-hello ca65-hello 64tass-hello sprite-or-screen-demo; do
    make -C "/repo/examples/c64/$project" clean all >/dev/null
    test -n "$(find "/repo/examples/c64/$project/build/bin" -type f -name "*.prg" -print -quit)"
    make -C "/repo/examples/c64/$project" clean >/dev/null
  done
  echo "    C64 C/assembly fixtures OK"
'

echo ">>> Building the redistributable LaTeX fixture"
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive
  apt-get install -y -qq texlive texlive-latex-extra texlive-fonts-recommended texlive-bibtex-extra biber latexmk >/dev/null
  make -C /repo/examples/latex/basic-document clean all >/dev/null
  test -s /repo/examples/latex/basic-document/build/document.pdf
  make -C /repo/examples/latex/basic-document clean >/dev/null
  echo "    LaTeX/Biber fixture OK"
'

echo ">>> Exercising backup workflow against a fake home"
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  fake=/tmp/m18-home
  mkdir -p "$fake/.local/state/ubuntu-workstation-iac"
  printf "schema_version: 2\nprofiles: [documentation]\nmodules: [latex]\n" > "$fake/.local/state/ubuntu-workstation-iac/state.yml"
  python3 /repo/scripts/workstation_backup.py --home "$fake" plan >/dev/null
  python3 /repo/scripts/workstation_backup.py --home "$fake" backup --dest /tmp/m18.tar.gz >/dev/null
  python3 /repo/scripts/workstation_backup.py verify --backup /tmp/m18.tar.gz >/dev/null
  python3 /repo/scripts/workstation_backup.py --home "$fake" restore-plan --backup /tmp/m18.tar.gz >/dev/null
  echo "    backup plan/archive/verify/restore-plan OK"
'

echo ">>> Profile-plan for every selectable profile"
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export PATH="/opt/validation/bin:$PATH:/root/.local/bin:/usr/local/bin"
  python3 - <<EOF
import sys, yaml
d = yaml.safe_load(open("/repo/group_vars/all.yml"))
for p in d["profile_roles"]:
    print(p)
EOF
' | while read -r profile; do
  docker exec "$CONTAINER" bash -lc '
    set -euo pipefail
    export PATH="/opt/validation/bin:$PATH:/root/.local/bin:/usr/local/bin"
    ansible-playbook -i inventory/localhost.yml playbooks/profile_plan.yml \
      -e selected_profile='"$profile"' >/dev/null
  ' && echo "    profile-plan $profile OK"
done

echo ">>> Syntax-checking every playbook inside the container"
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export PATH="/opt/validation/bin:$PATH:/root/.local/bin:/usr/local/bin"
  for pb in workstation profile profile_plan module module_plan verify; do
    ansible-playbook --syntax-check -i inventory/localhost.yml \
      playbooks/$pb.yml >/dev/null
  done
  echo "    all playbook syntax OK"
'

echo ">>> Module-plan for implemented modules"
for module in core mise-runtime toolchains rust go java dotnet docker-runtime android kubernetes iac devcontainers cad electronics fpga rf-design debugging profiling quality security-dev reverse-engineering retro-debugging amiga-dev c64-dev virtualization latex workstation-backup; do
  docker exec "$CONTAINER" bash -lc '
    set -euo pipefail
    export PATH="/opt/validation/bin:$PATH:/root/.local/bin:/usr/local/bin"
    ansible-playbook -i inventory/localhost.yml playbooks/module_plan.yml \
      -e selected_module='"$module"' >/dev/null
  '
  echo "    module-plan $module OK"
done

echo ">>> Integration checks passed (no host changes made)."
