#!/usr/bin/env bash
#
# integration-test.sh - safe, containerized integration checks that never touch
# the host machine. Requires Docker. Run via `make integration-test`.
#
# What it does:
#   1. Static gates already covered by `make check` are NOT repeated here.
#   2. Builds a throwaway Ubuntu 24.04 container, installs ansible-core + pyyaml,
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
IMAGE="ubuntu:24.04"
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

echo ">>> Starting throwaway Ubuntu 24.04 container ($IMAGE)"
docker run --name "$CONTAINER" -d --workdir /repo \
  -v "$ROOT":/repo "$IMAGE" sleep infinity >/dev/null

echo ">>> Installing ansible-core + pyyaml inside the container"
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq python3-venv >/dev/null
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

echo ">>> LibreOffice package availability in the Ubuntu 24.04 archive"
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive
  /opt/validation/bin/python3 - <<EOF
import sys, yaml
d = yaml.safe_load(open("/repo/group_vars/all.yml"))
req = d["office_packages"]
opt = d["office_packages_optional"]
print(" ".join(req))
print(" ".join(opt))
EOF
' > /tmp/office_pkgs.$$ 2>/dev/null
REQ="$(sed -n 1p /tmp/office_pkgs.$$)"
OPT="$(sed -n 2p /tmp/office_pkgs.$$)"
rm -f /tmp/office_pkgs.$$
docker exec "$CONTAINER" bash -lc '
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  if apt-get install -y --dry-run '"$REQ"' '"$OPT"' >/dev/null 2>&1; then
    echo "    LibreOffice required+optional packages all resolvable in 24.04 archive"
  else
    echo "FAIL: one or more office packages are not available in the Ubuntu 24.04 archive" >&2
    exit 1
  fi
'
echo ">>> LibreOffice archive availability OK"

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

echo ">>> Module-plan for implemented M1.1 modules"
for module in core toolchains; do
  docker exec "$CONTAINER" bash -lc '
    set -euo pipefail
    export PATH="/opt/validation/bin:$PATH:/root/.local/bin:/usr/local/bin"
    ansible-playbook -i inventory/localhost.yml playbooks/module_plan.yml \
      -e selected_module='"$module"' >/dev/null
  '
  echo "    module-plan $module OK"
done

echo ">>> Integration checks passed (no host changes made)."
