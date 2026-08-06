#!/usr/bin/env bash
set -euo pipefail
prepare_only=false
[[ "${1:-}" == "--prepare-only" ]] && prepare_only=true
sudo apt-get update
sudo apt-get install -y ansible python3-pytest python3-yaml git curl ca-certificates
if [[ "$prepare_only" == false ]]; then
  exec ansible-playbook -K -i inventory/localhost.yml playbooks/workstation.yml
fi
