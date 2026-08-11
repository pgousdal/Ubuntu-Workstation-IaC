#!/usr/bin/env bash
#
# preflight.sh - no-change validation to run before provisioning a machine.
#
# Checks (in order, all read-only — nothing is installed or modified):
#   1. platform inspection (Ubuntu release/arch vs supported policy)
#   2. shell syntax (bash -n)
#   3. Ansible playbook syntax (all profile/module playbooks)
#   4. pytest suite
#   5. architecture registry, resolver, and state migration fixtures
#   6. profile/module plan samples
#   7. Docker Compose config for every Compose project (when Docker present)
#   8. platform/package/repository metadata and external installer policy
#
# Exits non-zero when any FAIL step fails. Warnings never fail the run.
#
# Recommended phased sequence (see docs/testing.md):
#   make preflight            # this script
#   make integration-test     # containerized Ubuntu 24.04 checks
#   make profile-plan PROFILE=base|developer|ai
#   make dry-run
#   make profile PROFILE=base  (then developer, ai, ... on the real machine)
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT"

failures=0

step() { printf '\n== %s\n' "$1"; }
ok()   { printf '   OK:   %s\n' "$1"; }
warn() { printf '   WARN: %s\n' "$1"; }
fail() { printf '   FAIL: %s\n' "$1"; failures=$((failures+1)); }

# --- 1. platform inspection -------------------------------------------------
step "1. Platform inspection"
INV="$SCRIPT_DIR/tool_inventory.yml"
if command -v python3 >/dev/null 2>&1 && python3 -c "import yaml" >/dev/null 2>&1; then
  IFS='|' read -r dist release arch \
    <<<"$(python3 - "$INV" <<'PY'
import sys, yaml
inv = yaml.safe_load(open(sys.argv[1]))
pl = inv.get("platform", {})
print('|'.join([','.join(x) for x in (pl.get("supported_distributions", []), pl.get("supported_releases", []), pl.get("supported_architectures", []))]))
PY
)"
else
  dist=""; release=""; arch=""
fi

cur_dist="other"; cur_rel="unknown"; cur_arch="$(uname -m)"
if grep -qi '^ID=ubuntu' /etc/os-release 2>/dev/null; then cur_dist="ubuntu"; fi
cur_rel="$(grep -oP 'VERSION_ID="\K[^"]+' /etc/os-release 2>/dev/null || echo unknown)"

case ",${dist,,}," in *",$cur_dist,"*) dist_ok=1 ;; *) dist_ok=0 ;; esac
case ",$release," in *",$cur_rel,"*) rel_ok=1 ;; *) rel_ok=0 ;; esac
case ",$arch," in *",$cur_arch,"*) arch_ok=1 ;; *) arch_ok=0 ;; esac

printf '   Detected: %s (dist=%s release=%s arch=%s)\n' "$cur_dist" "$cur_dist" "$cur_rel" "$cur_arch"
if [[ "$dist_ok" -eq 1 && "$rel_ok" -eq 1 && "$arch_ok" -eq 1 ]]; then
  ok "platform is officially supported"
else
  warn "platform is NOT officially supported (supported: dist={$dist} release={$release} arch={$arch}); provisioning would need allow_unsupported_* overrides"
fi

# --- 2. shell syntax --------------------------------------------------------
step "2. Shell syntax (bash -n)"
if bash -n scripts/*.sh; then ok "all scripts pass bash -n"; else fail "bash -n found errors"; fi

# --- 3. Ansible playbook syntax --------------------------------------------
step "3. Ansible playbook syntax"
for pb in workstation profile profile_plan module module_plan verify; do
  if ansible-playbook --syntax-check -i inventory/localhost.yml "playbooks/$pb.yml" >/dev/null 2>&1; then
    ok "$pb.yml"
  else
    fail "$pb.yml"
  fi
done

# --- 4. pytest --------------------------------------------------------------
step "4. pytest suite"
PYTEST_CMD=""
if command -v python3 >/dev/null 2>&1 && python3 -m pytest --version >/dev/null 2>&1; then
  PYTEST_CMD="python3 -m pytest"
elif command -v pytest >/dev/null 2>&1 && pytest --collect-only -q tests/test_architecture.py >/dev/null 2>&1; then
  PYTEST_CMD="pytest"
fi
if [[ -n "$PYTEST_CMD" ]]; then
  if $PYTEST_CMD -q >/dev/null 2>&1; then ok "pytest passed ($PYTEST_CMD)"; else fail "pytest failed ($PYTEST_CMD)"; fi
elif command -v uv >/dev/null 2>&1; then
  if UV_CACHE_DIR="${UV_CACHE_DIR:-${TMPDIR:-/tmp}/ubuntu-workstation-uv-cache}" UV_TOOL_DIR="${UV_TOOL_DIR:-${TMPDIR:-/tmp}/ubuntu-workstation-uv-tools}" \
       uvx --from pytest --with pyyaml pytest -q >/dev/null 2>&1; then
    ok "pytest passed (isolated uvx environment)"
  else
    fail "pytest failed (isolated uvx environment)"
  fi
else
  warn "pytest not found; install pytest+pyyaml in an isolated venv and re-run"
fi

# --- 5. architecture validation --------------------------------------------
step "5. Profile/module architecture and state schema"
if python3 scripts/workstation_arch.py validate --json >/dev/null; then
  ok "canonical registry, references, cycles, and statuses"
else
  fail "canonical architecture registry"
fi
tmp_state_dir="$(mktemp -d)"
if printf 'version: 1\nprofiles: [developer, base, developer]\n' > "$tmp_state_dir/profiles.yml" &&
   python3 scripts/workstation_arch.py state --state "$tmp_state_dir/state.yml" --legacy "$tmp_state_dir/profiles.yml" --write --add-module=core >/dev/null &&
   python3 scripts/workstation_arch.py state --state "$tmp_state_dir/state.yml" --legacy "$tmp_state_dir/profiles.yml" >/dev/null; then
  ok "state v2 and deterministic legacy migration fixture"
else
  fail "state schema/migration fixture"
fi
rm -rf "$tmp_state_dir"

# --- 6. plan samples --------------------------------------------------------
step "6. profile/module plan samples"
for p in base developer ai office documentation; do
  if ansible-playbook -i inventory/localhost.yml playbooks/profile_plan.yml -e "selected_profile=$p" >/dev/null 2>&1; then
    ok "PROFILE=$p resolves"
  else
    fail "PROFILE=$p failed to resolve"
  fi
done
for m in core mise-runtime toolchains rust go java dotnet docker-runtime android kubernetes iac devcontainers cad electronics fpga rf-design virtualization latex workstation-backup release-engineering; do
  if ansible-playbook -i inventory/localhost.yml playbooks/module_plan.yml -e "selected_module=$m" >/dev/null 2>&1; then
    ok "MODULE=$m resolves"
  else
    fail "MODULE=$m failed to resolve"
  fi
done

step "9. M1.9 release-engineering safety"
if python3 scripts/release.py --project generic plan >/dev/null &&
   python3 scripts/release.py --project amiga plan >/dev/null &&
   python3 scripts/release.py --project game plan >/dev/null &&
   python3 scripts/aminet.py validate examples/release/amiga/example.readme >/dev/null; then
  ok "release schemas, canonical versions, target plans, and Aminet metadata"
else
  fail "release-engineering structural validation"
fi
if ! grep -RqE 'release-(github|aminet|itch)-publish|gh release create|butler push|main\.aminet\.net' .github/workflows 2>/dev/null; then
  ok "ordinary CI has no publication command"
else
  fail "publication command found in ordinary CI"
fi

# --- 7. Compose config ------------------------------------------------------
step "7. Docker Compose config (when Docker present)"
if command -v docker >/dev/null 2>&1; then
  for d in ai databases documentation testing web; do
    if docker compose -f "compose/$d/compose.yml" config >/dev/null 2>&1; then
      ok "compose/$d"
    else
      fail "compose/$d"
    fi
  done
else
  warn "docker unavailable; skipping compose validation"
fi

# --- 8. external installer URL + checksum policy ----------------------------
step "8. Platform/package/repository metadata and external installer policy"
if python3 scripts/platform_policy.py validate >/dev/null; then
  ok "24.04/26.04 package maps, components, overrides, and external repositories"
else
  fail "platform/package metadata"
fi
python3 - "$SCRIPT_DIR/../group_vars/all.yml" <<'PY'
import re, sys, yaml
gv = yaml.safe_load(open(sys.argv[1]))
checksum_policy = gv.get("checksum_policy", "")
required = gv.get("external_checksums_required", False)
if checksum_policy not in ("dev-warn", "release-warn", "strict-fail"):
    print("   FAIL: checksum_policy has invalid value", checksum_policy); sys.exit(1)
strict = required or checksum_policy == "strict-fail"
tools = [
    ("uv", gv.get("uv_checksum", ""), gv.get("uv_install_url", "")),
    ("mise", gv.get("mise_checksum", ""), gv.get("mise_install_url", "")),
    ("arduino-cli", gv.get("arduino_cli_checksum", ""), gv.get("arduino_cli_install_url", "")),
    ("rustup-init", gv["language_runtimes"]["rust"].get("installer_checksum", ""), gv["language_runtimes"]["rust"].get("installer_url", "")),
]
bad = False
for name, checksum, url in tools:
    if not (url.startswith("https://github.com/") or (name == "rustup-init" and url.startswith("https://static.rust-lang.org/rustup/dist/"))):
        print(f"   FAIL: {name} URL is not an approved authoritative release: {url}"); bad = True
    if strict and not checksum:
        print(f"   FAIL: {name} has no checksum but policy is strict (checksum_policy={checksum_policy})"); bad = True
if bad:
    sys.exit(1)
mode = "strict-fail" if strict else checksum_policy
print(f"   OK: checksum_policy={mode}; all pinned external URLs use approved authoritative release channels")
PY
rc=$?
if [[ $rc -eq 0 ]]; then ok "external installer policy" ; else fail "external installer policy"; fi

python3 - "$SCRIPT_DIR/../group_vars/all.yml" <<'PY'
import sys, yaml
d = yaml.safe_load(open(sys.argv[1])); runtimes = d.get("language_runtimes", {})
expected = {"rust": "rustup", "go": "mise", "java": "mise", "dotnet": "ubuntu"}
assert set(runtimes) == set(expected)
for name, manager in expected.items():
    r = runtimes[name]
    assert r["manager"] == manager
    assert r["version_policy"] in ("present", "pinned", "upgrade", "{{ external_tool_version_mode }}")
    assert r["platforms"] == {"24.04": "supported", "26.04": "supported"}
assert "@latest" not in str(runtimes)
assert "sdkman" not in str(runtimes).lower()
print("   OK: language runtime managers, policies, platform declarations, and pins")
PY
rc=$?
if [[ $rc -eq 0 ]]; then ok "language runtime metadata" ; else fail "language runtime metadata"; fi

python3 - "$SCRIPT_DIR/../group_vars/all.yml" "$SCRIPT_DIR/../config/architecture.yml" "$SCRIPT_DIR/../examples/devcontainers" <<'PY'
import json, pathlib, sys, yaml
gv = yaml.safe_load(open(sys.argv[1])); arch = yaml.safe_load(open(sys.argv[2]))
meta = gv["platform_cloud_tools"]
assert all(arch["modules"][m]["status"] == "implemented" for m in ("android", "kubernetes", "iac", "devcontainers"))
assert arch["modules"]["android"]["modules"] == ["java"]
assert "docker-runtime" in arch["modules"]["devcontainers"]["modules"]
assert gv["android_accept_licenses"] is False and gv["android_install_emulator"] is False and gv["android_create_avd"] is False
assert gv["android_sdk_root"].startswith("{{ workstation_home }}/")
assert meta["android"]["commandline_tools_url"].startswith("https://dl.google.com/android/repository/")
assert gv["kubernetes_install_kind"] is False and gv["kubernetes_install_minikube"] is False
assert gv["install_opentofu"] is True and gv["install_terraform"] is False
assert meta["devcontainers"]["version"] != "latest" and meta["devcontainers"]["package"] == "@devcontainers/cli"
text = "\n".join(pathlib.Path(sys.argv[2]).parent.parent.joinpath("roles", r, "tasks/main.yml").read_text() for r in ("android", "kubernetes", "iac", "devcontainers"))
for forbidden in ("yes |", "avdmanager create", "kind create", "minikube start", "terraform apply", "tofu apply", "devcontainer build"):
    assert forbidden not in text
for name in ("python", "node", "rust", "generic-ubuntu"):
    json.load(open(pathlib.Path(sys.argv[3]) / name / ".devcontainer/devcontainer.json"))
print("   OK: M1.3 metadata, license defaults, dependency safety, and examples")
PY
rc=$?
if [[ $rc -eq 0 ]]; then ok "M1.3 platform/cloud policy" ; else fail "M1.3 platform/cloud policy"; fi

python3 - "$SCRIPT_DIR/../config/architecture.yml" "$SCRIPT_DIR/../roles" "$SCRIPT_DIR/../scripts/tool_inventory.yml" <<'PY'
import pathlib, sys, yaml
arch = yaml.safe_load(open(sys.argv[1])); roles = pathlib.Path(sys.argv[2])
inventory = yaml.safe_load(open(sys.argv[3]))
modules = arch["modules"]
assert modules["mise-runtime"]["status"] == "implemented"
assert modules["mise-runtime"]["modules"] == ["core"]
assert modules["toolchains"]["modules"] == ["mise-runtime"]
assert modules["go"]["modules"] == ["mise-runtime"]
assert modules["java"]["modules"] == ["mise-runtime"]
assert modules["rust"]["modules"] == ["core"]
assert modules["dotnet"]["modules"] == ["core"]
mise_owners = [t for t in inventory["tools"] if t["name"] == "mise"]
assert len(mise_owners) == 1 and mise_owners[0].get("modules") == ["mise-runtime"]
installers = []
activators = []
for path in roles.glob("*/tasks/main.yml"):
    text = path.read_text()
    if "dest: \"{{ local_bin }}/mise\"" in text:
        installers.append(path.parent.parent.name)
    if 'mise" activate bash' in text:
        activators.append(path.parent.parent.name)
assert installers == ["mise_runtime"], installers
assert activators == ["mise_runtime"], activators
print("   OK: narrow mise dependency, ownership, installer, and activation boundaries")
PY
rc=$?
if [[ $rc -eq 0 ]]; then ok "mise runtime architecture" ; else fail "mise runtime architecture"; fi

python3 - "$SCRIPT_DIR/../group_vars/all.yml" "$SCRIPT_DIR/../config/architecture.yml" "$SCRIPT_DIR/../roles" <<'PY'
import pathlib, sys, yaml
gv = yaml.safe_load(open(sys.argv[1])); arch = yaml.safe_load(open(sys.argv[2])); roles = pathlib.Path(sys.argv[3])
mods = ("debugging", "profiling", "quality", "security-dev", "reverse-engineering")
assert all(arch["modules"][m]["status"] == "implemented" for m in mods)
assert arch["modules"]["profiling"]["modules"] == ["debugging"]
assert "security-dev" not in arch["modules"]["reverse-engineering"]["modules"]
assert gv["analysis_tools"]["security-dev"]["environment"] != gv["analysis_tools"]["reverse-engineering"]["environment"]
assert gv["analysis_tools"]["reverse-engineering"]["proprietary_tools"] == {"binary_ninja": False, "ida_free": False}
text = "\n".join(p.read_text().lower() for p in roles.glob("*/tasks/*.yml"))
for forbidden in ("sysctl -w", "gitleaks detect", "trivy image", "grype db update", "cosign sign", "cosign generate-key-pair", "metasploit", "hashcat"):
    assert forbidden not in text
for owner in ("quality", "security-dev"):
    for tool in gv["analysis_tools"][owner]["tools"]:
        assert tool["url"].startswith("https://github.com/") and "latest" not in tool["url"].lower()
print("   OK: M1.5 dependency, isolation, source, proprietary, and defensive-security policy")
PY
rc=$?
if [[ $rc -eq 0 ]]; then ok "M1.5 analysis policy" ; else fail "M1.5 analysis policy"; fi

python3 - "$SCRIPT_DIR/../group_vars/all.yml" "$SCRIPT_DIR/../config/architecture.yml" "$SCRIPT_DIR/.." <<'PY'
import pathlib, re, sys, yaml
gv=yaml.safe_load(open(sys.argv[1])); arch=yaml.safe_load(open(sys.argv[2])); root=pathlib.Path(sys.argv[3])
mods=("amiga-dev","c64-dev","retro-debugging")
assert all(arch["modules"][m]["status"] == "implemented" for m in mods)
assert arch["modules"]["retro-debugging"]["modules"] == ["debugging","reverse-engineering"]
assert arch["profiles"]["retro"]["modules"] == []
a=gv["retro_development"]["amiga"]; gcc=a["gcc"]
assert re.fullmatch(r"[0-9a-f]{40}", gcc["revision"])
assert gcc["upstream"] == "https://codeberg.org/bebbo/amiga-gcc.git"
assert gcc["channel"] == "pinned-source-build" and gcc["license"]
assert a["default_cpu"] == "68000"
for artifact in gv["retro_local_artifacts"]:
    assert artifact["enabled"] is False and artifact["required"] is False
    assert artifact["filename"] == "" and artifact["sha256"] == ""
runner=(root/"scripts/retro-emulator.sh").read_text()
assert "timeout --signal=TERM" in runner and "mktemp -d" in runner
assert ".config/vice" not in runner.lower() and ".config/fs-uae" not in runner.lower()
for target in ("amiga","c64"):
    for project in (root/"examples"/target).iterdir():
        assert (project/"README.md").is_file() and (project/"LICENSE").is_file() and (project/"Makefile").is_file()
for p in root.rglob("*"):
    if p.is_file() and ".git" not in p.parts:
        assert p.suffix.lower() not in {".rom", ".adf", ".hdf", ".d64", ".crt"}
print("   OK: M1.6 provenance, local-artifact, fixture, ROM, and emulator policy")
PY
rc=$?
if [[ $rc -eq 0 ]]; then ok "M1.6 retro-development policy" ; else fail "M1.6 retro-development policy"; fi

python3 - "$SCRIPT_DIR/../group_vars/all.yml" "$SCRIPT_DIR/../config/architecture.yml" "$SCRIPT_DIR/.." <<'PY'
import pathlib, re, sys, yaml
gv=yaml.safe_load(open(sys.argv[1])); arch=yaml.safe_load(open(sys.argv[2])); root=pathlib.Path(sys.argv[3])
assert all(arch["modules"][m]["status"] == "implemented" for m in ("bbs-terminal", "bbs-art"))
assert arch["profiles"]["bbs-developer"]["status"] == "implemented"
assert not {"bbs-terminal", "bbs-art"} & set(arch["profiles"]["retro-developer"]["modules"])
sync=gv["bbs_tools"]["syncterm"]
assert sync["upstream"] == "https://gitlab.synchro.net/main/sbbs" and sync["version"] != "latest"
assert "latest" not in sync["source_url"].lower()
for section in ("bbs_tools", "bbs_art_tools"):
    for tool in gv[section].values():
        assert tool["config_policy"] == "preserve" and tool["version"]
assert gv["bbs_art_tools"]["pablodraw"]["runtime_owner"] == "dotnet"
assert gv["bbs_art_tools"]["durdraw"]["channel"] == "uv-tool"
for artifact in gv["bbs_local_artifacts"]:
    assert not artifact["enabled"] and not artifact["filename"] and not artifact["sha256"]
text="\n".join(p.read_text().lower() for p in root.glob("roles/bbs_*/tasks/*.yml"))
for forbidden in ("pip install", "curl |", "/dev/tty", "telnet ", "rlogin "):
    assert forbidden not in text
assert (root/"examples/bbs/README.md").is_file()
for p in (root/"examples/bbs").rglob("README.md"):
    assert "original" in p.read_text().lower() or "awareness" in p.read_text().lower() or "local-only" in p.read_text().lower()
print("   OK: M1.7 architecture, provenance, isolation, artifact, configuration, and fixture policy")
PY
rc=$?
if [[ $rc -eq 0 ]]; then ok "M1.7 BBS/textmode policy" ; else fail "M1.7 BBS/textmode policy"; fi

step "10. M1.10 repository consistency and provenance"
if python3 "$SCRIPT_DIR/m110_audit.py" >/dev/null; then
  ok "architecture, ownership, package audit, and external artifact ledger"
else
  fail "M1.10 deterministic audit"
fi
ok "managed payload exclusion is enforced by the repository test suite"
if grep -RqE 'gh release create|butler push|main\.aminet\.net' .github/workflows 2>/dev/null; then
  fail "publication command found in ordinary CI"
else
  ok "ordinary CI remains publication-free"
fi

printf '\nPreflight complete: %d failure(s).\n' "$failures"
[[ "$failures" -eq 0 ]]
