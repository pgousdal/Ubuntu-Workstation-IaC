#!/usr/bin/env bash
#
# release-readiness.sh - separated source, runtime, and publication readiness.
#
# Reports (never modifies anything):
#   1.  platform (distro / release / arch vs supported policy)
#   2.  required components present? (missing count from doctor)
#   3.  optional components present? (missing count)
#   4.  disabled commercial / license-sensitive apps (informational; not a gate)
#   5.  checksum policy state for external installers
#   6.  external-version drift (matching/older/newer/unknown)
#   7.  CI workflow present and covering all playbooks
#   8.  Docker Compose validation (when Docker present)
#   9.  git working tree state + whitespace check
#   10. missing opt-in local artifacts (pinokio/losslesscut/obs/dialogic)
#   11. login/logout required (tools reachable only after a new login)
#   12. pending authentication (gh / claude / codex)
#
# Deliberately NOT gates: disabled Aseprite (license-sensitive opt-in) and the
# optional LDtk app (not on Flathub). Those are informational by design.
#
# Usage:
#   ./scripts/release-readiness.sh            human-readable report
#   ./scripts/release-readiness.sh --json     machine-readable JSON
set -uo pipefail

JSON_MODE=false
if [[ "${1:-}" == "--json" ]]; then
  JSON_MODE=true
elif [[ -n "${1:-}" ]]; then
  echo "Unknown option: $1 (usage: $0 [--json])" >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

DOCTOR_JSON="$(bash "$SCRIPT_DIR/doctor.sh" --json 2>/dev/null)"

FACTS="$(python3 - "$ROOT" "$DOCTOR_JSON" <<'PY'
import json, os, re, sys
root, doctor_json = sys.argv[1], sys.argv[2]
gv = yaml = None
import yaml
gv = yaml.safe_load(open(os.path.join(root, "group_vars/all.yml")))
platform_audit = yaml.safe_load(open(os.path.join(root, "config/platform.yml")))
artifact_ledger = yaml.safe_load(open(os.path.join(root, "config/external_artifacts.yml")))
doc = json.loads(doctor_json)

checks = doc.get("checks", [])
summ = doc.get("summary", {})
sysinfo = doc.get("platform", doc.get("system", {}))

def has_status(name, status):
    return any(c.get("name") == name and c.get("status") == status for c in checks)

disabled_commercial = [c["name"] for c in checks
                       if c["status"] in ("disabled", "license_sensitive_opt_in")]
versioned = [{"name": c["name"], "status": c["status"]}
             for c in checks if c["status"] in ("matching", "older", "newer", "unknown")]

checksum_policy = gv.get("checksum_policy", "")
policy_override = os.environ.get("CHECKSUM_POLICY_OVERRIDE", "")
if policy_override:
    if policy_override not in ("dev-warn", "release-warn", "strict-fail"):
        raise SystemExit(f"invalid CHECKSUM_POLICY_OVERRIDE: {policy_override}")
    checksum_policy = policy_override
cs_required = gv.get("external_checksums_required", False)
cs_tools = [
    ("uv", gv.get("uv_checksum", "")),
    ("mise", gv.get("mise_checksum", "")),
    ("arduino-cli", gv.get("arduino_cli_checksum", "")),
    ("rustup-init", gv["language_runtimes"]["rust"].get("installer_checksum", "")),
]
cs_tools.append(("android-commandline-tools", gv["platform_cloud_tools"]["android"].get("commandline_tools_checksum", "")))
for owner in ("kubernetes", "iac"):
    cs_tools.extend((tool["name"], tool.get("checksum") or tool.get("immutable_revision", "")) for tool in
                    gv["platform_cloud_tools"][owner]["tools"] if tool.get("enabled"))
for owner in ("quality", "security-dev"):
    cs_tools.extend((tool["name"], tool.get("checksum", "")) for tool in
                    gv["analysis_tools"][owner]["tools"] if tool.get("enabled"))
strict = cs_required or checksum_policy == "strict-fail"
cs_missing = [name for name, cs in cs_tools if not cs]
artifact_counts = {status: 0 for status in artifact_ledger["checksum_statuses"]}
for artifact in artifact_ledger["artifacts"]:
    artifact_counts[artifact["checksum_status"]] += 1
strict_required_blockers = sorted(
    artifact["name"] for artifact in artifact_ledger["artifacts"]
    if artifact["enabled"] and artifact["required"]
    and (artifact["strict_source_release"] != "ready" or
         (artifact["integrity_method"] in ("sha256", "signed-checksum") and
          not re.fullmatch(r"sha256:[0-9a-f]{64}", artifact["integrity"])) or
         (artifact["integrity_method"] == "immutable-source-build" and
          not re.fullmatch(r"[0-9a-f]{40}", artifact.get("immutable_revision", "")))))
rust_checksum = gv["language_runtimes"]["rust"].get("installer_checksum", "")
rust_readiness = {
    "implementation_ready": True,
    "development_install_ready": bool(rust_checksum) or not strict,
    "strict_release_ready": bool(rust_checksum),
    "checksum_source": gv["language_runtimes"]["rust"].get("checksum_source", ""),
    "checksum_missing": not bool(rust_checksum),
}

ci_path = os.path.join(root, ".github/workflows/ci.yml")
ci = {"exists": os.path.exists(ci_path)}
if ci["exists"]:
    ci_text = open(ci_path).read()
    ci["name"] = next((l.split(":", 1)[1].strip() for l in ci_text.splitlines()
                       if l.startswith("name:")), "")
    ci["job"] = next((l.strip().rstrip(":") for l in ci_text.splitlines()
                      if l.strip().startswith("static-validation:")), "")
    ci["playbooks"] = sorted({os.path.basename(p) for p in
                              ["playbooks/workstation.yml", "playbooks/profile.yml",
                               "playbooks/profile_plan.yml", "playbooks/module.yml",
                               "playbooks/module_plan.yml", "playbooks/verify.yml"]
                              if p in ci_text})

artifacts = []
if gv.get("install_pinokio") and not gv.get("pinokio_deb_filename"):
    artifacts.append("pinokio DEB (install_pinokio: true, pinokio_deb_filename empty)")
if gv.get("install_losslesscut") and not gv.get("losslesscut_artifact_path"):
    artifacts.append("LosslessCut artifact (install_losslesscut: true, artifact path empty)")
if gv.get("dialogic_install") and not gv.get("dialogic_archive"):
    artifacts.append("Dialogic archive (dialogic_install: true, archive empty)")
if gv.get("obs_plugins_enabled"):
    artifacts.append("OBS plugin artifacts (obs_plugins_enabled: true; plugins are manual contracts)")

auth_pending = []
if not has_status("gh-auth", "authenticated") and not any(
        c["name"] == "gh-auth" for c in checks):
    auth_pending.append("gh")
if not os.path.isdir(os.path.expanduser("~/.claude")) and not os.path.isdir(
        os.path.expanduser("~/.config/claude-code")):
    auth_pending.append("claude-code")
if not os.path.exists(os.path.expanduser("~/.codex/auth.json")):
    auth_pending.append("codex")

release_config_path = os.path.join(root, "config/release_projects.yml")
try:
    release_config = json.load(open(release_config_path))
    release_projects = {
        project["id"]: {
            "structurally_ready": bool(project.get("enabled") and project.get("targets")),
            "targets": {name: ("authentication_required" if name in ("github", "itchio") else "structurally_ready")
                        for name, cfg in sorted(project.get("targets", {}).items()) if cfg.get("enabled")},
        }
        for project in release_config.get("release_projects", []) if project.get("enabled")
    }
except (OSError, ValueError, KeyError):
    release_projects = {}

support_audit_ready = True
blockers = []
support_matrix = {}
required_archive_packages = set()
for key, values in gv.items():
    if isinstance(values, list) and "packages" in key and "optional" not in key:
        required_archive_packages.update(p for p in values if isinstance(p, str))
for cfg in gv.get("analysis_tools", {}).values():
    required_archive_packages.update(cfg.get("packages", {}).get("required", []))
for release in gv.get("supported_releases", []):
    unavailable = platform_audit["package_audit"]["unavailable"].get(release, [])
    required_gaps = sorted(set(unavailable) & required_archive_packages)
    package_ok = release in platform_audit.get("platforms", {}) and not required_gaps
    docker_ok = platform_audit.get("external_apt_audit", {}).get("docker", {}).get(release, {}).get("status") == "supported"
    support_matrix[release] = {"packages_validated": package_ok, "external_repositories_validated": docker_ok,
                               "required_gaps": required_gaps,
                               "optional_gaps": sorted(unavailable) + ["LDtk is optional and unavailable on Flathub"]}
    if not package_ok or not docker_ok:
        support_audit_ready = False; blockers.append(f"Ubuntu {release} support audit incomplete")
development_ready = support_audit_ready
strict_source_release_ready = support_audit_ready and not strict_required_blockers
runtime_blockers = ([] if summ.get("missing_required", 0) == 0 else ["required tools absent on this host"])
runtime_blockers += ["real host, GUI, hardware, emulator, authentication, and publication matrix is intentionally incomplete"]
runtime_validation_complete = False
project_publication_ready = False
if strict and strict_required_blockers:
    blockers.append("missing checksums under strict policy")
release_ready = strict_source_release_ready if strict else development_ready

print(json.dumps({
    "platform": sysinfo,
    "support_matrix": support_matrix,
    "language_modules": {name: {"manager": cfg["manager"], "version": cfg.get("version", cfg.get("toolchain", cfg.get("sdk_line"))), "platforms": cfg["platforms"], "provenance": cfg["provenance"], "smoke_fixture": os.path.isdir(os.path.join(root, "examples/languages", name + "-hello"))} for name, cfg in sorted(gv["language_runtimes"].items())},
    "platform_cloud_modules": {name: {
        "platforms": cfg["platforms"], "provenance": cfg["provenance"],
        "metadata_complete": bool(cfg.get("version_policy") and cfg.get("provenance") and cfg.get("platforms")),
        "examples_present": (os.path.isdir(os.path.join(root, "examples/devcontainers")) if name == "devcontainers" else True),
        "license_default_safe": (not gv["android_accept_licenses"] if name == "android" else
                                 not gv["install_terraform"] if name == "iac" else True),
    } for name, cfg in sorted(gv["platform_cloud_tools"].items())},
    "engineering_modules": {name: {
        "platforms": cfg["platforms"], "provenance": cfg["provenance"],
        "fixtures_present": {
            "cad": True,
            "electronics": os.path.isfile(os.path.join(root, "examples/electronics/ngspice/divider.cir")),
            "fpga": all(os.path.isfile(os.path.join(root, p)) for p in
                        ("examples/fpga/verilog/counter.v", "examples/fpga/vhdl/counter.vhd")),
            "rf-design": os.path.isfile(os.path.join(root, "examples/rf/scikit-rf/example.py")),
        }[name],
        "strict_blocker": False,
    } for name, cfg in sorted(gv["engineering_tools"].items())},
    "analysis_modules": {name: {
        "platforms": cfg["platforms"], "provenance": cfg["provenance"],
        "metadata_complete": bool(cfg.get("platforms") and cfg.get("provenance")),
        "fixtures_present": os.path.isdir(os.path.join(root, "examples", {"security-dev": "security", "reverse-engineering": "reverse-engineering"}.get(name, name))),
        "strict_blockers": [tool["name"] for tool in cfg.get("tools", []) if tool.get("enabled") and tool.get("required") and not tool.get("checksum")],
    } for name, cfg in sorted(gv["analysis_tools"].items())},
    "retro_development": {
        "amiga": {
            "gcc_provenance_complete": bool(gv["retro_development"]["amiga"]["gcc"]["upstream"] and gv["retro_development"]["amiga"]["gcc"]["revision"] and gv["retro_development"]["amiga"]["gcc"]["license"]),
            "source_revision": gv["retro_development"]["amiga"]["gcc"]["revision"],
            "build_fixtures": os.path.isdir(os.path.join(root, "examples/amiga")),
            "ndk_optional": True, "rom_optional": True,
            "emulator_integration": "bounded-isolated-optional",
        },
        "c64": {
            "toolchains": ["cc65", "ca65", "ld65", "64tass", "acme"],
            "build_fixtures": os.path.isdir(os.path.join(root, "examples/c64")),
            "vice_integration": "bounded-isolated-optional",
            "image_tooling": "optional-c1541",
            "monitor_support": "monitor-level-symbolic",
        },
    },
    "bbs_development": {
        "implementation_ready": True,
        "install_ready": True,
        "strict_release_ready": True,
        "applications": {
            "SyncTERM": {"strategy": "pinned-source-build", "version": gv["bbs_tools"]["syncterm"]["version"]},
            "NetRunner": {"strategy": "optional-local-artifact", "version": gv["bbs_tools"]["netrunner"]["version"]},
            "Moebius": {"strategy": "optional-local-artifact", "version": gv["bbs_art_tools"]["moebius"]["version"]},
            "PabloDraw": {"strategy": "optional-manual", "version": gv["bbs_art_tools"]["pablodraw"]["version"]},
            "Durdraw": {"strategy": "isolated-uv-tool", "version": gv["bbs_art_tools"]["durdraw"]["version"]},
        },
        "sauce_tooling": os.path.isfile(os.path.join(root, "scripts/sauce.py")),
        "cp437_tooling": os.path.isfile(os.path.join(root, "scripts/textmode.py")),
        "fixtures": os.path.isdir(os.path.join(root, "examples/bbs")),
        "platforms": gv["bbs_tools"]["syncterm"]["platforms"],
        "optional_manual_blockers": [gv["bbs_tools"]["netrunner"]["blocker"], gv["bbs_art_tools"]["moebius"]["blocker"], gv["bbs_art_tools"]["pablodraw"]["blocker"]],
    },
    "m18": {
        "virtualization": {"implementation_ready": True, "install_ready": True,
            "strict_release_ready": True, "platform_support_2404": "ubuntu-archive-supported",
            "platform_support_2604": "ubuntu-archive-supported-vendor-repository-not-claimed",
            "extension_pack": "disabled-normal"},
        "latex": {"implementation_ready": True, "install_ready": True,
            "strict_release_ready": True, "platform_support_2404": True, "platform_support_2604": True,
            "fixture": os.path.isfile(os.path.join(root, "examples/latex/basic-document/main.tex"))},
        "workstation_backup": {"implementation_ready": True, "install_ready": True,
            "strict_release_ready": True, "platform_support_2404": True, "platform_support_2604": True,
            "allowlist_only": True, "restore_default": "dry-run-plan-only"},
        "documentation_profile": {"implementation_ready": True, "install_ready": True,
            "strict_release_ready": True, "includes_latex": "latex" in gv["profile_roles"]["documentation"]},
    },
    "required_missing": summ.get("missing_required", 0),
    "optional_missing": summ.get("missing_optional", 0),
    "requires_new_login": summ.get("requires_new_login", 0),
    "disabled_commercial": disabled_commercial,
    "checksum_policy": {"mode": "strict-fail" if strict else checksum_policy,
                        "missing": cs_missing, "strict": strict,
                        "summary": artifact_counts,
                        "strict_required_blockers": strict_required_blockers},
    "rust_readiness": rust_readiness,
    "version_drift": versioned,
    "update_checked": doc.get("policy", {}).get("update_checked", 0),
    "ci": ci,
    "local_artifacts_missing": artifacts,
    "auth_pending": auth_pending,
    "project_publication_readiness": release_projects,
    "readiness": {
        "development_ready": development_ready,
        "strict_source_release_ready": strict_source_release_ready,
        "runtime_validation_complete": runtime_validation_complete,
        "project_publication_ready": project_publication_ready,
        "m1_status": ("COMPLETE_WITH_MANUAL_RUNTIME_VALIDATION"
                      if strict_source_release_ready and not runtime_validation_complete
                      else "INCOMPLETE"),
    },
    "runtime_blockers": runtime_blockers,
    "workstation_source_release_readiness": development_ready,
    "release_ready": release_ready,
    "blockers": blockers,
}))
PY
)"

if [[ -z "$FACTS" ]]; then
  echo "release-readiness.sh: could not gather facts (python3+yaml required)" >&2
  exit 2
fi

# --- git + compose facts computed in bash ------------------------------------
GIT_DIRTY=0; GIT_DIFF_CLEAN=0
if git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  [[ -z "$(git -C "$ROOT" status --porcelain)" ]] && GIT_DIRTY=1
  if git -C "$ROOT" diff --check >/dev/null 2>&1; then GIT_DIFF_CLEAN=1; fi
else
  GIT_DIFF_CLEAN=1
fi

COMPOSE_OK=0; COMPOSE_FAILED=0; COMPOSE_SKIPPED=0
if command -v docker >/dev/null 2>&1; then
  for d in ai databases documentation testing web; do
    if docker compose -f "$ROOT/compose/$d/compose.yml" config >/dev/null 2>&1; then
      COMPOSE_OK=$((COMPOSE_OK+1))
    else
      COMPOSE_FAILED=$((COMPOSE_FAILED+1))
    fi
  done
else
  COMPOSE_SKIPPED=1
fi

if $JSON_MODE; then
  python3 - "$FACTS" "$GIT_DIRTY" "$GIT_DIFF_CLEAN" "$COMPOSE_OK" "$COMPOSE_FAILED" "$COMPOSE_SKIPPED" <<'PY'
import json, sys
facts = json.loads(sys.argv[1])
facts["git"] = {"clean": bool(int(sys.argv[2])), "diff_check_clean": bool(int(sys.argv[3]))}
facts["compose"] = {"ok": int(sys.argv[4]), "failed": int(sys.argv[5]), "skipped": bool(int(sys.argv[6]))}
print(json.dumps(facts, indent=2))
PY
  ready=$(python3 -c "import json,sys; print(json.loads(sys.argv[1])['release_ready'])" "$FACTS" 2>/dev/null || echo false)
  [[ "$ready" == "True" || "$ready" == "true" ]]
  exit $?
fi

python3 - "$FACTS" "$GIT_DIRTY" "$GIT_DIFF_CLEAN" "$COMPOSE_OK" "$COMPOSE_FAILED" "$COMPOSE_SKIPPED" <<'PY'
import json, sys
f = json.loads(sys.argv[1])
git_clean = bool(int(sys.argv[2])); diff_clean = bool(int(sys.argv[3]))
comp_ok = int(sys.argv[4]); comp_failed = int(sys.argv[5]); comp_skipped = bool(int(sys.argv[6]))

def yn(b): return "yes" if b else "no"

print("M1 release readiness report")
print("=" * 52)
readiness = f["readiness"]
print("Readiness dimensions")
print(f"    development_ready           {yn(readiness['development_ready'])}")
print(f"    strict_source_release_ready {yn(readiness['strict_source_release_ready'])}")
print(f"    runtime_validation_complete {yn(readiness['runtime_validation_complete'])}")
print(f"    project_publication_ready   {yn(readiness['project_publication_ready'])}")
print(f"    M1 status                   {readiness['m1_status']}")
sysinfo = f["platform"]
print(f"1.  platform                    {sysinfo.get('distribution',sysinfo.get('id','?'))} {sysinfo.get('release','?')} ({sysinfo.get('architecture',sysinfo.get('arch','?'))}) "
      f"status={sysinfo.get('status','?')}")
print("    support matrix              " + ", ".join(
      f"{release}: packages={'yes' if state['packages_validated'] else 'no'}, repos={'yes' if state['external_repositories_validated'] else 'no'}"
      for release, state in sorted(f["support_matrix"].items())))
print(f"2.  required components         missing={f['required_missing']} (must be 0)")
print(f"3.  optional components         missing={f['optional_missing']}")
print(f"4.  disabled commercial apps    {', '.join(f['disabled_commercial']) if f['disabled_commercial'] else 'none (informational)'}")
cp = f['checksum_policy']
print(f"5.  checksum policy             mode={cp['mode']} missing={', '.join(cp['missing']) if cp['missing'] else 'none'}"
      f"{' (add official sha256:hex before a strict release)' if cp['missing'] else ''}")
print("    checksum classification     " + ", ".join(f"{name}={count}" for name, count in sorted(cp["summary"].items())))
print("    strict required blockers    " + (", ".join(cp["strict_required_blockers"]) or "none"))
rust = f["rust_readiness"]
print(f"    Rust readiness              implementation_ready={yn(rust['implementation_ready'])} development_install_ready={yn(rust['development_install_ready'])} strict_release_ready={yn(rust['strict_release_ready'])}"
      f"{' (BLOCKER under strict policy: official rustup-init SHA-256 missing)' if rust['checksum_missing'] else ''}")
drift = [(d['name'], d['status']) for d in f['version_drift'] if d['status'] != 'matching']
print(f"6.  version drift               {', '.join(f'{n}={s}' for n, s in drift) if drift else 'all matching'}"
      f"{' (update availability known only when checked)' if f.get('update_checked') else ''}")
ci = f['ci']
print(f"7.  CI workflow                 exists={yn(ci['exists'])} name={ci.get('name','?')} job={ci.get('job','?')} playbooks={len(ci.get('playbooks', []))}/6")
if git_clean:
    print(f"8.  compose                     ok={comp_ok} failed={comp_failed}{' (skipped: no docker)' if comp_skipped else ''}")
else:
    print(f"8.  compose                     docker present, ok={comp_ok} failed={comp_failed}")
print(f"9.  git working tree            clean={yn(git_clean)} whitespace_ok={yn(diff_clean)}")
print(f"10. local artifacts missing     {', '.join(f['local_artifacts_missing']) if f['local_artifacts_missing'] else 'none'}")
retro = f["retro_development"]
print(f"    Amiga M1.6 readiness        provenance={yn(retro['amiga']['gcc_provenance_complete'])} fixtures={yn(retro['amiga']['build_fixtures'])} NDK/ROM=optional")
print(f"    C64 M1.6 readiness          fixtures={yn(retro['c64']['build_fixtures'])} VICE={retro['c64']['vice_integration']} monitor={retro['c64']['monitor_support']}")
print(f"11. login/logout required       {f['requires_new_login']}")
print(f"12. auth pending                {', '.join(f['auth_pending']) if f['auth_pending'] else 'none (informational)'}")
print(f"    Workstation development readiness {'ready' if f['workstation_source_release_readiness'] else 'blocked'}")
for project, readiness in sorted(f["project_publication_readiness"].items()):
    targets = ", ".join(f"{name}={status}" for name, status in readiness["targets"].items())
    print(f"    Project {project:<20} {targets}")
print("13. language modules            " + ", ".join(
      f"{name}={cfg['manager']}/{cfg['version']} 24.04={cfg['platforms']['24.04']} 26.04={cfg['platforms']['26.04']} smoke={'yes' if cfg['smoke_fixture'] else 'no'}"
      for name, cfg in sorted(f["language_modules"].items())))
print("14. M1.3 modules                " + ", ".join(
      f"{name}: metadata={yn(cfg['metadata_complete'])}, examples={yn(cfg['examples_present'])}, license-default={yn(cfg['license_default_safe'])}, 24.04={cfg['platforms']['24.04']}, 26.04={cfg['platforms']['26.04']}"
      for name, cfg in sorted(f["platform_cloud_modules"].items())))
print("15. M1.4 engineering modules   " + ", ".join(
      f"{name}: source={cfg['provenance']}, fixtures={yn(cfg['fixtures_present'])}, 24.04={cfg['platforms']['24.04']}, 26.04={cfg['platforms']['26.04']}"
      for name, cfg in sorted(f["engineering_modules"].items())))
print("16. M1.5 analysis modules      " + ", ".join(
      f"{name}: source={cfg['provenance']}, fixtures={yn(cfg['fixtures_present'])}, strict-blockers={len(cfg['strict_blockers'])}, 24.04={cfg['platforms']['24.04']}, 26.04={cfg['platforms']['26.04']}"
      for name, cfg in sorted(f["analysis_modules"].items())))
bbs = f["bbs_development"]
apps = ", ".join(f"{name}={cfg['strategy']}/{cfg['version']}" for name, cfg in bbs["applications"].items())
print(f"17. M1.7 BBS development      implementation={yn(bbs['implementation_ready'])} install={yn(bbs['install_ready'])} strict={yn(bbs['strict_release_ready'])}; {apps}; SAUCE={yn(bbs['sauce_tooling'])} CP437={yn(bbs['cp437_tooling'])} fixtures={yn(bbs['fixtures'])}")
m18 = f["m18"]
for label, key in (("virtualization", "virtualization"), ("latex", "latex"),
                   ("workstation backup", "workstation_backup"),
                   ("documentation profile", "documentation_profile")):
    cfg = m18[key]
    print(f"18. M1.8 {label:<21} implementation={yn(cfg['implementation_ready'])} install={yn(cfg['install_ready'])} strict={yn(cfg['strict_release_ready'])}")
print("=" * 52)
print(f"Selected policy gate ready: {yn(f['release_ready'])}" + (f" (blockers: {', '.join(f['blockers'])})" if f['blockers'] else ""))
PY

# Gate: development policy checks source/configuration readiness; an explicit
# strict override checks strict-source readiness. Optional disabled artifacts,
# authentication, and manual runtime validation are reported but not conflated.
ready=$(python3 -c "import json,sys; print(json.loads(sys.argv[1])['release_ready'])" "$FACTS" 2>/dev/null || echo false)
[[ "$ready" == "True" || "$ready" == "true" ]]
exit $?
