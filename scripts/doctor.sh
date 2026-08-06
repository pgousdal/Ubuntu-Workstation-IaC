#!/usr/bin/env bash
#
# doctor.sh - health check for the provisioned workstation.
#
# Tool, Flatpak, and platform policy are read from scripts/tool_inventory.yml
# (the single source of truth shared with the Ansible `verify` role and the
# release-readiness/preflight scripts). Exit code is non-zero when any
# *required* component is missing, a required Flatpak is missing, or a tool is
# only reachable after a new login. Optional tools, optional Flatpaks, and
# disabled license-sensitive apps are reported but never fatal.
#
# Classifications:
#   tools (command)     installed | requires_new_login | missing_required |
#                       missing_optional
#   tools (versioned)   matching | older | newer | unknown | missing_required |
#                       missing_optional        (uv, mise, node, arduino-cli)
#   auth                authenticated | auth_missing   (informational)
#   flatpaks            installed_required | installed_optional |
#                       missing_required | missing_optional | disabled |
#                       unavailable_on_remote | unsupported_on_platform |
#                       license_sensitive_opt_in
#   platform            supported | unsupported (best-effort; never fatal)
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

# Parse tool_inventory.yml into TAB-delimited lines.
# Tools:  TOOL<tab>name<tab>category<tab>command<tab>known_paths<tab>expected_version<tab>version_match
# Flatpak: FLATPAK<tab>id<tab>name<tab>profile<tab>enabled<tab>required<tab>license_sensitive<tab>fallback
# Platform: PLATFORM<tab>distros<tab>releases<tab>arches
load_inventory() {
  if command -v python3 >/dev/null 2>&1 && python3 -c "import yaml" >/dev/null 2>&1; then
    python3 - "$INVENTORY" <<'PY'
import sys, yaml
inv = yaml.safe_load(open(sys.argv[1]))
for t in inv.get("tools", []):
    kp = ";".join(t.get("known_paths", []))
    ev = str(t.get("expected_version", ""))
    vm = t.get("version_match", "")
    print(f"TOOL\t{t['name']}\t{t['category']}\t{t['command']}\t{kp}\t{ev}\t{vm}")
for f in inv.get("flatpaks", []):
    fb = (f.get("fallback") or "").replace("\t", " ").replace("\n", " ")
    print(f"FLATPAK\t{f['id']}\t{f.get('name', f['id'])}\t{f.get('profile', '')}\t{int(f.get('enabled', True))}\t{int(f.get('required', False))}\t{int(f.get('license_sensitive', False))}\t{fb}")
pl = inv.get("platform", {})
print(f"PLATFORM\t{','.join(pl.get('supported_distributions', []))}\t{','.join(pl.get('supported_releases', []))}\t{','.join(pl.get('supported_architectures', []))}")
PY
  else
    echo "doctor.sh: python3+yaml not available; inventory not loaded (see make check / docs)." >&2
    return 0
  fi
}

# Normalize a version comparison to a bash string comparator (<, =, >).
cmp_versions() {
  local a="$1" b="$2"
  if [[ "$a" == "$b" ]]; then echo "="; return; fi
  local first
  first="$(printf '%s\n%s\n' "$a" "$b" | sort -V | head -n1)"
  if [[ "$first" == "$a" ]]; then echo "<"; else echo ">"; fi
}

missing_required=0
missing_optional=0
needs_login=0
update_checked=0
rows_status=()
rows_msg=()

expand_home() { printf '%s' "${1//\$HOME/$HOME}"; }

# Detect platform (best-effort; never fatal here).
detect_platform() {
  local dist="unknown" release="unknown" arch="unknown"
  [[ -r /etc/os-release ]] && {
    if grep -qi '^ID=ubuntu' /etc/os-release; then dist="ubuntu"; fi
    release="$(grep -oP 'VERSION_ID="\K[^"]+' /etc/os-release 2>/dev/null || echo unknown)"
  }
  arch="$(uname -m)"
  [[ "$arch" == "x86_64" ]] && arch="x86_64"
  [[ "$arch" == "aarch64" ]] && arch="aarch64"
  printf '%s\t%s\t%s\n' "$dist" "$release" "$arch"
}

run_tool_checks() {
  local name category cmd known_paths expected vm out login p st
  while IFS=$'\t' read -r name category cmd known_paths expected vm; do
    [[ -z "$name" ]] && continue
    out=""
    if bash -lc "$cmd" >/dev/null 2>&1; then
      out="$(bash -lc "$cmd" 2>/dev/null | head -n1)"
      if [[ -n "$expected" && -n "$vm" ]]; then
        local ver
        ver="$(printf '%s' "$out" | grep -oP "$vm" | head -n1)"
        if [[ -z "$ver" ]]; then
          rows_status+=("$name|unknown")
          rows_msg+=("$name|installed (version not parseable; expected $expected)")
          update_checked=1
        else
          case "$(cmp_versions "$ver" "$expected")" in
            "=") rows_status+=("$name|matching"); rows_msg+=("$name|$ver (expected $expected)") ;;
            "<") rows_status+=("$name|older"); rows_msg+=("$name|$ver (pinned $expected; update availability known only when checked)") ;;
            ">") rows_status+=("$name|newer"); rows_msg+=("$name|$ver (pinned $expected)") ;;
          esac
          update_checked=1
        fi
      else
        rows_status+=("$name|installed")
        rows_msg+=("$name|$(printf '%s' "$out")")
      fi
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

run_flatpak_checks() {
  local id name profile enabled required license fb st
  local installed_list=() available=0
  if command -v flatpak >/dev/null 2>&1 && flatpak list --system --app --columns=application >/dev/null 2>&1; then
    available=1
    mapfile -t installed_list < <(flatpak list --system --app --columns=application 2>/dev/null)
  fi
  while IFS=$'\t' read -r id name profile enabled required license fb; do
    [[ -z "$id" ]] && continue
    if [[ "$enabled" == "0" ]]; then
      rows_status+=("$id|disabled")
      rows_msg+=("$id|intentionally disabled${license:+; license-sensitive, opt-in}")
      continue
    fi
    if [[ "$available" -eq 0 ]]; then
      rows_status+=("$id|unsupported_on_platform")
      rows_msg+=("$id|flatpak not available on this platform")
      continue
    fi
    local is_installed=0
    for i in "${installed_list[@]:-}"; do [[ "$i" == "$id" ]] && is_installed=1 && break; done
    if [[ "$is_installed" -eq 1 ]]; then
      if [[ "$required" == "1" ]]; then
        rows_status+=("$id|installed_required"); rows_msg+=("$id|")
      else
        rows_status+=("$id|installed_optional"); rows_msg+=("$id|")
      fi
      continue
    fi
    if [[ "$license" == "1" ]]; then
      rows_status+=("$id|license_sensitive_opt_in")
      rows_msg+=("$id|license-sensitive; not installed (opt-in)${fb:+; $fb}")
      continue
    fi
    local on_remote=0
    if flatpak remote-info --system flathub "$id" >/dev/null 2>&1; then on_remote=1; fi
    if [[ "$on_remote" -eq 0 ]]; then
      rows_status+=("$id|unavailable_on_remote")
      rows_msg+=("$id|not on remote${fb:+; $fb}")
    elif [[ "$required" == "1" ]]; then
      missing_required=$((missing_required+1))
      rows_status+=("$id|missing_required")
      rows_msg+=("$id|required Flatpak not installed")
    else
      missing_optional=$((missing_optional+1))
      rows_status+=("$id|missing_optional")
      rows_msg+=("$id|optional Flatpak not installed${fb:+; $fb}")
    fi
  done
}

# Parse inventory once into per-kind temporary files so subsequent loops are
# single-pass.
TMP_TOOLS="$(mktemp)"; TMP_FLATPAKS="$(mktemp)"; TMP_PLATFORM="$(mktemp)"
trap 'rm -f "$TMP_TOOLS" "$TMP_FLATPAKS" "$TMP_PLATFORM"' EXIT
while IFS= read -r line; do
  case "${line%%$'\t'*}" in
    TOOL)     printf '%s\n' "${line#TOOL$'\t'}" >> "$TMP_TOOLS" ;;
    FLATPAK)  printf '%s\n' "${line#FLATPAK$'\t'}" >> "$TMP_FLATPAKS" ;;
    PLATFORM) printf '%s\n' "${line#PLATFORM$'\t'}" >> "$TMP_PLATFORM" ;;
  esac
done < <(load_inventory)

platform_line="$(cat "$TMP_PLATFORM")"
dist_ok_releases="${platform_line%%$'\t'*}"   # unused here (distribution names)
rest="${platform_line#*$'\t'}"
supported_releases="${rest%%$'\t'*}"
supported_arches="${rest#*$'\t'}"

sys_line="$(detect_platform)"
sys_dist="${sys_line%%$'\t'*}"
sys_rest="${sys_line#*$'\t'}"
sys_release="${sys_rest%%$'\t'*}"
sys_arch="${sys_rest#*$'\t'}"

release_supported=false
arch_supported=false
case ",$supported_releases," in
  *",$sys_release,"*) release_supported=true ;;
esac
case ",$supported_arches," in
  *",$sys_arch,"*) arch_supported=true ;;
esac

run_tool_checks < "$TMP_TOOLS"
run_flatpak_checks < "$TMP_FLATPAKS"

if $JSON_MODE; then
  checks_json="["
  for i in "${!rows_status[@]}"; do
    entry="${rows_status[$i]}"
    name="${entry%%|*}"; st="${entry##*|}"
    msg="${rows_msg[$i]}"
    msg="${msg#*$'\t'}"               # strip duplicate name field
    if [[ "$msg" == "$name|"* ]]; then msg="${msg#$name|}"; fi
    [[ "$i" -gt 0 ]] && checks_json+=","
    printf -v line '{"name":"%s","status":"%s"' "$name" "$st"
    if [[ -n "$msg" ]]; then
      printf -v esc '%s' "$msg"
      printf -v line '%s,"detail":"%s"' "$line" "$esc"
    fi
    printf -v line '%s}' "$line"
    checks_json+="$line"
  done
  checks_json+="]"
  printf '{\n'
  printf '  "system": {"id": "%s", "release": "%s", "arch": "%s", "release_supported": "%s", "arch_supported": "%s"},\n' \
    "$sys_dist" "$sys_release" "$sys_arch" "$release_supported" "$arch_supported"
  printf '  "policy": {"supported_releases": "%s", "supported_arches": "%s", "update_checked": %s},\n' \
    "$supported_releases" "$supported_arches" "$update_checked"
  printf '  "checks": %s,\n' "$checks_json"
  printf '  "summary": {"missing_required": %d, "missing_optional": %d, "requires_new_login": %d}\n' \
    "$missing_required" "$missing_optional" "$needs_login"
  printf '}\n'
  [[ "$missing_required" -eq 0 && "$needs_login" -eq 0 ]]
  exit $?
fi

for entry in "${rows_status[@]}"; do
  name="${entry%%|*}"; st="${entry##*|}"
  msg=""
  for m in "${rows_msg[@]}"; do
    [[ "${m%%|*}" == "$name" ]] && msg="${m#*|}" && break
  done
  printf '%-22s %s\n' "$name" "$st"
  [[ -n "$msg" ]] && printf '%-22s   %s\n' "" "$msg"
done

# authentication checks (informational, never fatal)
if command -v gh >/dev/null 2>&1; then
  if gh auth status >/dev/null 2>&1; then
    printf '%-22s authenticated (gh)\n' "gh-auth"
  else
    printf '%-22s auth_missing (run: gh auth login)\n' "gh-auth"
  fi
fi
if [[ -d "$HOME/.claude" ]] || [[ -d "$HOME/.config/claude-code" ]]; then
  printf '%-22s configured (claude-auth)\n' "claude-auth"
else
  printf '%-22s auth_missing (claude-auth)\n' "claude-auth"
fi
if [[ -f "$HOME/.codex/auth.json" ]]; then
  printf '%-22s configured (codex-auth)\n' "codex-auth"
else
  printf '%-22s auth_missing (codex-auth)\n' "codex-auth"
fi

printf '\n'
printf 'Platform: %s %s (%s) — supported release: %s, supported arch: %s.\n' \
  "$sys_dist" "$sys_release" "$sys_arch" "$release_supported" "$arch_supported"
printf 'Summary: %d missing required, %d missing optional, %d require new login.\n' \
  "$missing_required" "$missing_optional" "$needs_login"
if [[ "$update_checked" -eq 1 ]]; then
  printf 'Note: pinned external versions were checked; update availability is only known when checked (see scripts/tool_inventory.yml).\n'
fi

[[ "$missing_required" -eq 0 && "$needs_login" -eq 0 ]]
