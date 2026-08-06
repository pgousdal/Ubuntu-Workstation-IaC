#!/usr/bin/env bash
#
# doctor.sh - health check for the provisioned workstation.
#
# Tool inventory is read from scripts/tool_inventory.yml (the single source of
# truth shared with the Ansible `verify` role). Exit code is non-zero when any
# *required* component is missing or only reachable after a new login. Optional
# tools are reported but never fatal.
#
# Usage:
#   ./scripts/doctor.sh              human-readable output
#   ./scripts/doctor.sh --json      deterministic machine-readable JSON
set -uo pipefail

JSON_MODE=false
if [[ "${1:-}" == "--json" ]]; then
  JSON_MODE=true
elif [[ -n "${1:-}" ]]; then
  echo "Unknown option: $1 (usage: $0 [--json])" >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INVENTORY="$SCRIPT_DIR/tool_inventory.yml"

export HOME_VALUE="${HOME:-}"
export HOME_BIN="$HOME_VALUE/.local/bin"
export MISE_SHIMS="$HOME_VALUE/.local/share/mise/shims"

# Parse tool_inventory.yml; field: name<tab>category<tab>command<tab>semicolon-joined-known_paths
load_inventory() {
  if command -v python3 >/dev/null 2>&1 && python3 -c "import yaml" >/dev/null 2>&1; then
    python3 - "$INVENTORY" <<'PY'
import sys, yaml
inv = yaml.safe_load(open(sys.argv[1]))
for t in inv.get("tools", []):
    kp = ";".join(t.get("known_paths", []))
    print(f"{t['name']}\t{t['category']}\t{t['command']}\t{kp}")
PY
  else
    echo "doctor.sh: python3+yaml not available; tool inventory not loaded (see make check / docs)." >&2
    return 0
  fi
}

missing_required=0
missing_optional=0
needs_login=0
rows_msg=()
rows_status=()

expand_home() { printf '%s' "${1//\$HOME/$HOME}"; }

run_checks() {
  local name category cmd known_paths out login p
  while IFS=$'\t' read -r name category cmd known_paths; do
    [[ -z "$name" ]] && continue
    if out="$(bash -lc "$cmd" 2>/dev/null)"; then
      rows_status+=("$name|installed")
      rows_msg+=("$name|$(printf '%s' "$out" | head -n1)")
      continue
    fi
    login=0
    if [[ -n "$known_paths" ]]; then
      IFS=';' read -r -a kpaths <<< "$known_paths"
      for p in "${kpaths[@]:-}"; do
        if [[ -n "$p" && -x "$(expand_home "$p")" ]]; then login=1; break; fi
      done
    fi
    if [[ "$login" -eq 1 ]]; then
      needs_login=$((needs_login+1))
      rows_status+=("$name|requires_new_login")
      rows_msg+=("$name|")
      continue
    fi
    if [[ "$category" == "required" ]]; then
      missing_required=$((missing_required+1))
      rows_status+=("$name|missing_required")
    else
      missing_optional=$((missing_optional+1))
      rows_status+=("$name|missing_optional")
    fi
    rows_msg+=("$name|")
  done
}

release="$(grep -oP 'VERSION_ID="\K[^"]+' /etc/os-release 2>/dev/null || echo unknown)"
if [[ -r /etc/os-release ]] && ! grep -qi '^ID=ubuntu' /etc/os-release; then
  printf 'Unsupported system: not Ubuntu.\n'
  exit 1
fi

run_checks < <(load_inventory)

if $JSON_MODE; then
  checks_json="["
  for i in "${!rows_status[@]}"; do
    entry="${rows_status[$i]}"
    name="${entry%%|*}"; st="${entry##*|}"
    [[ "$i" -gt 0 ]] && checks_json+=","
    checks_json+="{\"name\":\"$name\",\"status\":\"$st\"}"
  done
  checks_json+="]"
  printf '{\n'
  printf '  "system": {"id": "ubuntu", "release": "%s", "supported": "%s"},\n' \
    "$release" "$([[ "$release" == "24.04" || "$release" == "26.04" ]] && echo true || echo false)"
  printf '  "checks": %s,\n' "$checks_json"
  printf '  "summary": {"missing_required": %d, "missing_optional": %d, "requires_new_login": %d}\n' \
    "$missing_required" "$missing_optional" "$needs_login"
  printf '}\n'
  [[ "$missing_required" -eq 0 && "$needs_login" -eq 0 ]]
  exit $?
fi

for entry in "${rows_status[@]}"; do
  name="${entry%%|*}"; st="${entry##*|}"
  case "$st" in
    installed)          printf '%-20s installed\n' "$name" ;;
    requires_new_login) printf '%-20s requires-new-login\n' "$name" ;;
    missing_required)   printf '%-20s MISSING-REQUIRED\n' "$name" ;;
    missing_optional)   printf '%-20s missing-optional\n' "$name" ;;
  esac
done

# authentication checks (informational, never fatal)
if command -v gh >/dev/null 2>&1; then
  if gh auth status >/dev/null 2>&1; then
    printf '%-20s authenticated (gh)\n' "gh-auth"
  else
    printf '%-20s configured-not-authenticated (run: gh auth login)\n' "gh-auth"
  fi
fi
if [[ -d "$HOME/.claude" ]] || [[ -d "$HOME/.config/claude-code" ]]; then
  printf '%-20s configured (claude-auth)\n' "claude-auth"
fi
if [[ -f "$HOME/.codex/auth.json" ]]; then
  printf '%-20s configured (codex-auth)\n' "codex-auth"
fi

printf '\nSummary: %d missing required, %d missing optional, %d require new login.\n' \
  "$missing_required" "$missing_optional" "$needs_login"

[[ "$missing_required" -eq 0 && "$needs_login" -eq 0 ]]
