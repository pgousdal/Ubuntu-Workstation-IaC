#!/usr/bin/env bash
#
# bootstrap.sh - install the minimum host dependencies to run this Ansible
# repository, then optionally apply the full workstation playbook.
#
# Usage:
#   ./scripts/bootstrap.sh                 deps + full provisioning
#   ./scripts/bootstrap.sh --prepare-only  deps only (print next steps, exit 0)
#   ./scripts/bootstrap.sh --skip-deps     full provisioning only (assumes deps)
#   ./scripts/bootstrap.sh --check         syntax-check playbooks, do not apply
#
# Running the playbook twice is harmless (provisioning is idempotent); prefer
# running one of the flows above rather than chaining several together.
set -euo pipefail

prepare_only=false
skip_deps=false
syntax_check=false

for arg in "$@"; do
  case "$arg" in
    --prepare-only) prepare_only=true ;;
    --skip-deps)    skip_deps=true ;;
    --check)        syntax_check=true ;;
    --help|-h)
      echo "Usage: $0 [--prepare-only|--skip-deps|--check]" >&2
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 2
      ;;
  esac
done

# --- Verify Ubuntu ---------------------------------------------------------
ID="$(. /etc/os-release 2>/dev/null && printf '%s' "$ID")"
VERSION_ID="$(. /etc/os-release 2>/dev/null && printf '%s' "$VERSION_ID")"
ARCH="$(uname -m)"
if [[ "$ID" != "ubuntu" ]]; then
  echo "ERROR: This repository provisions Ubuntu. Detected OS: '${ID:-unknown}'." >&2
  echo "Supported: Ubuntu 24.04 LTS (amd64)." >&2
  exit 1
fi
if [[ "$VERSION_ID" != "24.04" ]]; then
  echo "WARNING: Ubuntu $VERSION_ID is not explicitly supported (24.04 LTS is)." >&2
  echo "Provisioning continues but is not validated upstream; verify with 'make verify'." >&2
fi
if [[ "$ARCH" != "x86_64" ]]; then
  echo "WARNING: architecture '$ARCH' is not validated (amd64 is)." >&2
  echo "Provisioning continues only if allow_unsupported_arch: true; verify with 'make verify'." >&2
fi

inventory="inventory/localhost.yml"
playbook="playbooks/workstation.yml"

if [[ "$syntax_check" == true ]]; then
  ansible-playbook --syntax-check -i "$inventory" "$playbook"
  ansible-playbook --syntax-check -i "$inventory" playbooks/profile.yml
  ansible-playbook --syntax-check -i "$inventory" playbooks/verify.yml
  echo "Syntax OK."
  exit 0
fi

# --- Install minimum bootstrap dependencies (idempotent) --------------------
if [[ "$skip_deps" != true ]]; then
  echo ">>> Installing bootstrap dependencies (idempotent)..."
  sudo apt-get update
  sudo apt-get install -y \
    ansible-core \
    python3-pytest \
    python3-yaml \
    git \
    curl \
    ca-certificates
fi

if [[ "$prepare_only" == true ]]; then
  cat <<EOF
Bootstrap dependencies are ready.
Next step (option 1 - full workstation):  ./scripts/bootstrap.sh
Next step (option 2 - one profile):      make profile PROFILE=<name>
EOF
  exit 0
fi

echo ">>> Applying workstation playbook..."
exec ansible-playbook --diff -i "$inventory" "$playbook"
