#!/usr/bin/env bash
#
# doctor.sh - health check for the provisioned workstation.
#
# Tool, Flatpak, and platform policy are read from scripts/tool_inventory.yml
# (the single source of truth shared with the Ansible `verify` role and the
# release-readiness/preflight scripts). Exit code is non-zero when any
# *expected* required component is missing, a required Flatpak is missing, or a
# tool is only reachable after a new login. Optional tools, optional Flatpaks,
# and disabled license-sensitive apps are reported but never fatal.
#
# Verification scope: doctor checks a tool/app as required only when one of its
# owning profiles has been applied. The applied profiles come from the profile
# state manifest written by roles/profile_state
# (`state.yml`, with transparent legacy `profiles.yml` reading); `--profile=X`
# or `--module=X` overrides the corresponding scope. Components whose owner is
# outside both scopes are reported as
# `not_in_scope` and are never fatal.
#
# Classifications:
#   tools (command)     installed | requires_new_login | missing_required |
#                       missing_optional | not_in_scope
#   tools (versioned)   matching | older | newer | unknown | missing_required |
#                       missing_optional | not_in_scope  (uv, mise, node, arduino-cli)
#   auth                authenticated | auth_missing   (informational)
#   flatpaks            installed_required | installed_optional |
#                       missing_required | missing_optional | disabled |
#                       unavailable_on_remote | unsupported_on_platform |
#                       license_sensitive_opt_in | not_in_scope
#   platform            supported | supported_with_package_override |
#                       unsupported_release | unsupported_architecture |
#                       best_effort_override (never fatal)
#
# Usage:
#   ./scripts/doctor.sh              human-readable output
#   ./scripts/doctor.sh --json      deterministic machine-readable JSON
#   ./scripts/doctor.sh --profile=X  scope expectations to profile X
#   ./scripts/doctor.sh --json --profile=X
#   ./scripts/doctor.sh --json --module=X
set -uo pipefail

JSON_MODE=false
PROFILE_SCOPE=""
MODULE_SCOPE=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --json) JSON_MODE=true; shift ;;
    --profile=*) PROFILE_SCOPE="${1#--profile=}"; shift ;;
    --profile) PROFILE_SCOPE="$2"; shift 2 ;;
    --module=*) MODULE_SCOPE="${1#--module=}"; shift ;;
    --module) MODULE_SCOPE="$2"; shift 2 ;;
    -h|--help) grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1 (usage: $0 [--json] [--profile=X] [--module=X])" >&2; exit 2 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INVENTORY="$SCRIPT_DIR/tool_inventory.yml"
GROUP_VARS="$SCRIPT_DIR/../group_vars/all.yml"
STATE_FILE="$HOME/.local/state/ubuntu-workstation-iac/state.yml"
LEGACY_STATE_FILE="$HOME/.local/state/ubuntu-workstation-iac/profiles.yml"

export HOME_VALUE="${HOME:-}"
export HOME_BIN="$HOME_VALUE/.local/bin"
export MISE_SHIMS="$HOME_VALUE/.local/share/mise/shims"

# Parse tool_inventory.yml into '|'-delimited lines. A '|' delimiter (non-IFS
# whitespace) preserves empty fields across the read loop.
# Tools: TOOL|name|category|command|known_paths|expected_version|version_match|profiles|modules
# Flatpak: FLATPAK|id|name|profile|enabled|required|license_sensitive|fallback
# Platform: PLATFORM|distros|releases|arches
load_inventory() {
  if command -v python3 >/dev/null 2>&1 && python3 -c "import yaml" >/dev/null 2>&1; then
    python3 - "$INVENTORY" <<'PY'
import sys, yaml
inv = yaml.safe_load(open(sys.argv[1]))
def s(x):
    return str(x or "").replace("\t", " ").replace("\n", " ").replace("|", " ")
for t in inv.get("tools", []):
    kp = ";".join(t.get("known_paths", []))
    print(f"TOOL|{s(t['name'])}|{s(t['category'])}|{s(t['command'])}|{s(kp)}|{s(t.get('expected_version',''))}|{s(t.get('version_match',''))}|{','.join(t.get('profiles', []))}|{','.join(t.get('modules', []))}")
for f in inv.get("flatpaks", []):
    print(f"FLATPAK|{s(f['id'])}|{s(f.get('name', f['id']))}|{s(f.get('profile',''))}|{int(f.get('enabled', True))}|{int(f.get('required', False))}|{int(f.get('license_sensitive', False))}|{s(f.get('fallback',''))}")
pl = inv.get("platform", {})
print(f"PLATFORM|{','.join(pl.get('supported_distributions', []))}|{','.join(pl.get('supported_releases', []))}|{','.join(pl.get('supported_architectures', []))}")
PY
  else
    echo "doctor.sh: python3+yaml not available; inventory not loaded (see make check / docs)." >&2
    return 0
  fi
}

# Resolve scopes through the same registry/state implementation as plans.
resolve_scopes() {
  python3 - "$SCRIPT_DIR" "$STATE_FILE" "$LEGACY_STATE_FILE" "$PROFILE_SCOPE" "$MODULE_SCOPE" <<'PY'
import json, subprocess, sys
script, state, legacy, profile, module = sys.argv[1:]
arch = script + "/workstation_arch.py"
raw = subprocess.check_output(["python3", arch, "state", "--state", state, "--legacy", legacy], text=True)
applied = json.loads(raw)
profiles = [profile] if profile else applied["profiles"]
modules = [module] if module else applied["modules"]
if not profiles and not modules:
    profiles = ["base"]
resolved_p, resolved_m, statuses = set(), set(), {}
for kind, names in (("profile", profiles), ("module", modules)):
    for name in names:
        out = subprocess.check_output(["python3", arch, "plan", kind, name, "--json", "--allow-unavailable"], text=True)
        plan = json.loads(out)
        resolved_p.update(plan["profiles"]); resolved_m.update(plan["modules"])
        if kind == "module": statuses[name] = plan["status"]
print(",".join(sorted(resolved_p)) + "|" + ",".join(sorted(resolved_m)) + "|" + json.dumps(statuses, sort_keys=True, separators=(",", ":")))
PY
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

# True when at least one comma-separated profile is part of the resolved scope.
profile_in_scope() {
  local profiles="$1" p
  [[ -z "$profiles" ]] && return 1      # no profile owner match; globals bypass this function
  for p in ${profiles//,/ }; do
    case ",$RESOLVED_PROFILES," in
      *",$p,"*) return 0 ;;
    esac
  done
  return 1
}

module_in_scope() {
  local modules="$1" m
  [[ -z "$modules" ]] && return 1
  for m in ${modules//,/ }; do
    case ",$RESOLVED_MODULES," in *",$m,"*) return 0 ;; esac
  done
  return 1
}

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
  local name category cmd known_paths expected vm profiles modules out login p st
  while IFS=$'|' read -r name category cmd known_paths expected vm profiles modules; do
    [[ -z "$name" ]] && continue
    if [[ -n "$profiles" || -n "$modules" ]] && ! profile_in_scope "$profiles" && ! module_in_scope "$modules"; then
      rows_status+=("$name|not_in_scope")
      rows_msg+=("$name|owner not in profile/module scope (profiles=${profiles}; modules=${modules})")
      continue
    fi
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
  while IFS=$'|' read -r id name profile enabled required license fb; do
    [[ -z "$id" ]] && continue
    if [[ "$enabled" == "0" ]]; then
      rows_status+=("$id|disabled")
      rows_msg+=("$id|intentionally disabled${license:+; license-sensitive, opt-in}")
      continue
    fi
    if ! profile_in_scope "$profile"; then
      rows_status+=("$id|not_in_scope")
      rows_msg+=("$id|profile '$profile' not applied")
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
      if profile_in_scope "$profile"; then
        missing_required=$((missing_required+1))
        rows_status+=("$id|missing_required")
        rows_msg+=("$id|required Flatpak not installed")
      else
        rows_status+=("$id|not_in_scope")
        rows_msg+=("$id|profile '$profile' not applied")
      fi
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
  case "${line%%$'|'*}" in
    TOOL)     printf '%s\n' "${line#TOOL$'|'}" >> "$TMP_TOOLS" ;;
    FLATPAK)  printf '%s\n' "${line#FLATPAK$'|'}" >> "$TMP_FLATPAKS" ;;
    PLATFORM) printf '%s\n' "${line#PLATFORM$'|'}" >> "$TMP_PLATFORM" ;;
  esac
done < <(load_inventory)

platform_line="$(cat "$TMP_PLATFORM")"
dist_ok_releases="${platform_line%%$'|'*}"   # unused here (distribution names)
rest="${platform_line#*$'|'}"
supported_releases="${rest%%$'|'*}"
supported_arches="${rest#*$'|'}"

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
platform_status="supported"
if [[ "$sys_dist" != "ubuntu" || "$release_supported" != true ]]; then
  platform_status="unsupported_release"
elif [[ "$arch_supported" != true ]]; then
  platform_status="unsupported_architecture"
else
  has_override="$(python3 - "$INVENTORY" "$sys_release" <<'PY'
import sys, yaml
p = yaml.safe_load(open(sys.argv[1])).get("platform", {})
print(str(bool(p.get("release_package_overrides", {}).get(sys.argv[2], False))).lower())
PY
)"
  [[ "$has_override" == true ]] && platform_status="supported_with_package_override"
fi
best_effort_enabled="$(python3 - "$GROUP_VARS" <<'PY'
import sys, yaml
v = yaml.safe_load(open(sys.argv[1]))
print(str(bool(v.get("allow_unsupported_release") or v.get("allow_unsupported_arch"))).lower())
PY
)"
if [[ "$platform_status" == unsupported_* && "$best_effort_enabled" == true ]]; then
  platform_status="best_effort_override"
fi

# Resolve profile/module scope and run the checks.
scope_line="$(resolve_scopes)" || exit 2
RESOLVED_PROFILES="${scope_line%%|*}"
scope_rest="${scope_line#*|}"
RESOLVED_MODULES="${scope_rest%%|*}"
MODULE_STATUSES="${scope_rest#*|}"
while IFS=$'\t' read -r scoped_module scoped_status; do
  [[ -z "$scoped_module" ]] && continue
  rows_status+=("module:$scoped_module|$scoped_status")
  rows_msg+=("module:$scoped_module|module implementation status")
done < <(python3 - "$MODULE_STATUSES" <<'PY'
import json, sys
for name, status in sorted(json.loads(sys.argv[1]).items()):
    print(f"{name}\t{status}")
PY
)
run_tool_checks < "$TMP_TOOLS"
run_flatpak_checks < "$TMP_FLATPAKS"

# Module-specific, secret-free readiness facts. These do not contact devices,
# clusters, cloud APIs, or Docker and never inspect Terraform state.
if module_in_scope android; then
  IFS='|' read -r sdk_root api build accept emulator studio <<<"$(python3 - "$GROUP_VARS" "$HOME" <<'PY'
import sys, yaml
v=yaml.safe_load(open(sys.argv[1])); root=v['android_sdk_root'].replace('{{ workstation_home }}', sys.argv[2])
print('|'.join(map(str, (root, v['android_platform_api'], v['android_build_tools_version'], v['android_accept_licenses'], v['android_install_emulator'], v['android_install_studio']))))
PY
)"
  rows_status+=("android-sdk-root|configured" "android-platform|configured" "android-build-tools|configured")
  rows_msg+=("android-sdk-root|$sdk_root" "android-platform|API $api" "android-build-tools|$build")
  if [[ "$accept" == "False" ]]; then
    rows_status+=("android-licenses|license_acceptance_pending")
    rows_msg+=("android-licenses|explicit android_accept_licenses opt-in required")
  else
    rows_status+=("android-licenses|accepted_by_explicit_opt_in")
    rows_msg+=("android-licenses|license acceptance was explicitly enabled")
  fi
  rows_status+=("android-emulator|$([[ "$emulator" == True ]] && echo enabled || echo disabled)")
  rows_msg+=("android-emulator|no emulator is launched by doctor")
  rows_status+=("android-studio|$([[ "$studio" == True ]] && echo enabled || echo disabled)")
  rows_msg+=("android-studio|optional GUI is not launched by doctor")
fi
if module_in_scope kubernetes; then
  if [[ -f "$HOME/.kube/config" ]]; then
    context_count="unknown"
    if command -v kubectl >/dev/null 2>&1; then
      context_count="$(kubectl config get-contexts -o name 2>/dev/null | wc -l)"
    fi
    rows_status+=("kubeconfig|present")
    rows_msg+=("kubeconfig|context_count=$context_count; authentication unknown; contents not inspected")
  else
    rows_status+=("kubeconfig|absent")
    rows_msg+=("kubeconfig|no cluster access attempted")
  fi
fi
if module_in_scope amiga-dev; then
  primary="$(python3 - "$GROUP_VARS" <<'PY'
import sys,yaml
v=yaml.safe_load(open(sys.argv[1])); print(v['retro_development']['amiga']['primary_toolchain'])
PY
)"
  rows_status+=("amiga-primary-toolchain|configured")
  rows_msg+=("amiga-primary-toolchain|$primary")
  if command -v m68k-amigaos-gcc >/dev/null 2>&1 || [[ -x "$HOME/.local/share/ubuntu-workstation-iac/toolchains/amiga/bin/m68k-amigaos-gcc" ]]; then
    rows_status+=("amiga_build_ready|build_only_ready")
  else
    rows_status+=("amiga_build_ready|missing_required")
  fi
  rows_msg+=("amiga_build_ready|freestanding builds do not require NDK or ROM material")
  rows_status+=("amiga_ndk_optional_missing|missing_optional" "amiga-debugger|monitor_level_manual")
  rows_msg+=("amiga_ndk_optional_missing|disabled local-artifact contract" "amiga-debugger|map/listing correlation; no source-level claim")
  if command -v fs-uae >/dev/null 2>&1; then
    rows_status+=("amiga_emulator_runtime_missing|configured_runtime_missing_system_material")
  else
    rows_status+=("amiga_emulator_runtime_missing|missing_optional")
  fi
  rows_msg+=("amiga_emulator_runtime_missing|doctor does not read or launch runtime material")
fi
if module_in_scope c64-dev; then
  vice_cmd="$(command -v x64sc || command -v x64 || true)"
  rows_status+=("c64-primary-toolchain|configured" "c64-monitor|monitor_level_symbolic")
  rows_msg+=("c64-primary-toolchain|cc65" "c64-monitor|VICE labels/scripts; emulator is not launched")
  rows_status+=("c64-vice-command|$([[ -n "$vice_cmd" ]] && echo installed || echo missing_optional)")
  rows_msg+=("c64-vice-command|${vice_cmd:-x64sc/x64 not detected}")
fi
if module_in_scope retro-debugging; then
  rows_status+=("retro-output-conventions|configured" "retro-emulator-launch|disabled")
  rows_msg+=("retro-output-conventions|bin,images,maps,symbols,listings,logs" "retro-emulator-launch|doctor never launches or attaches")
fi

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
  printf '  "platform": {"distribution": "%s", "release": "%s", "architecture": "%s", "status": "%s"},\n' \
    "${sys_dist^}" "$sys_release" "$sys_arch" "$platform_status"
  printf '  "system": {"id": "%s", "release": "%s", "arch": "%s", "release_supported": "%s", "arch_supported": "%s"},\n' \
    "$sys_dist" "$sys_release" "$sys_arch" "$release_supported" "$arch_supported"
  printf '  "policy": {"supported_releases": "%s", "supported_arches": "%s", "profile_scope": "%s", "module_scope": "%s", "module_statuses": %s, "update_checked": %s},\n' \
    "$supported_releases" "$supported_arches" "$RESOLVED_PROFILES" "$RESOLVED_MODULES" "$MODULE_STATUSES" "$update_checked"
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
if command -v butler >/dev/null 2>&1; then
  if butler status >/dev/null 2>&1; then
    printf '%-22s ready (butler; identity hidden)\n' "butler-auth"
  else
    printf '%-22s auth_required (run manually: butler login)\n' "butler-auth"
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
printf 'Platform: %s %s (%s) — %s.\n' \
  "$sys_dist" "$sys_release" "$sys_arch" "$platform_status"
printf 'Profile scope: %s. Components from unapplied profiles are reported as not_in_scope.\n' \
  "$RESOLVED_PROFILES"
printf 'Module scope: %s. Module statuses: %s.\n' "$RESOLVED_MODULES" "$MODULE_STATUSES"
printf 'Summary: %d missing required, %d missing optional, %d require new login.\n' \
  "$missing_required" "$missing_optional" "$needs_login"
if [[ "$update_checked" -eq 1 ]]; then
  printf 'Note: pinned external versions were checked; update availability is only known when checked (see scripts/tool_inventory.yml).\n'
fi

[[ "$missing_required" -eq 0 && "$needs_login" -eq 0 ]]
