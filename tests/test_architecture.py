from pathlib import Path
import json
import os
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.workstation_arch import ArchitectureError, load_registry, read_state, resolve, update_state

REGISTRY = ROOT / "config/architecture.yml"
SCRIPT = ROOT / "scripts/workstation_arch.py"


def registry():
    return load_registry(REGISTRY)


def test_profile_and_module_registry_parse():
    data = registry()
    assert data["profiles"]["developer"]["status"] == "implemented"
    for name in ("mise-runtime", "rust", "go", "java", "dotnet"):
        assert data["modules"][name]["status"] == "implemented"


def test_valid_resolution_is_deterministic_and_identity_first():
    first = resolve(registry(), "profile", "developer")
    second = resolve(registry(), "profile", "developer")
    assert first == second
    assert first["roles"] == ["identity", "base", "mise_runtime", "toolchains", "debugging", "developer"]
    assert first["modules"] == ["core", "mise-runtime", "toolchains", "debugging"]


def test_duplicate_dependencies_collapse():
    data = registry()
    data["modules"]["toolchains"]["modules"] = ["mise-runtime", "mise-runtime"]
    assert resolve(data, "module", "toolchains")["modules"] == ["core", "mise-runtime", "toolchains"]


@pytest.mark.parametrize("kind,name", [("profile", "nope"), ("module", "nope")])
def test_unknown_names_fail(kind, name):
    with pytest.raises(ArchitectureError, match=f"unknown {kind}"):
        resolve(registry(), kind, name)


def test_cycle_detection():
    data = registry()
    data["modules"]["core"]["modules"] = ["toolchains"]
    with pytest.raises(ArchitectureError, match="dependency cycle"):
        resolve(data, "module", "core")


@pytest.mark.parametrize("name,modules,roles", [
    ("mise-runtime", ["core", "mise-runtime"], ["identity", "base", "mise_runtime"]),
    ("rust", ["core", "rust"], ["identity", "base", "rust"]),
    ("go", ["core", "mise-runtime", "go"], ["identity", "base", "mise_runtime", "go"]),
    ("java", ["core", "mise-runtime", "java"], ["identity", "base", "mise_runtime", "java"]),
    ("dotnet", ["core", "dotnet"], ["identity", "base", "dotnet"]),
])
def test_language_module_plans(name, modules, roles):
    plan = resolve(registry(), "module", name)
    assert plan["modules"] == modules
    assert plan["roles"] == roles
    assert plan["unavailable"] == []


def test_module_plan_is_non_mutating(tmp_path):
    before = sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*"))
    result = subprocess.run(["python3", str(SCRIPT), "plan", "module", "core", "--json"],
                            cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0
    assert json.loads(result.stdout)["roles"] == ["identity", "base"]
    assert before == sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*"))


def test_state_v2_writing_is_atomic_sorted_and_additive(tmp_path):
    path = tmp_path / "state.yml"
    update_state(path, None, ["developer", "base"], ["toolchains", "core"])
    update_state(path, None, ["base"], ["core"])
    assert read_state(path) == {"schema_version": 2, "profiles": ["base", "developer"],
                                "modules": ["core", "toolchains"]}
    assert not list(tmp_path.glob(".state.yml.*"))
    assert path.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("name", ["mise-runtime", "toolchains", "rust", "go", "java", "dotnet"])
def test_language_module_state_records_resolved_prerequisites(name, tmp_path):
    path = tmp_path / "state.yml"
    plan = resolve(registry(), "module", name)
    update_state(path, None, [], plan["modules"])
    assert read_state(path)["modules"] == sorted(set(plan["modules"]))


def test_legacy_state_migrates_profiles_without_modules_idempotently(tmp_path):
    legacy, state = tmp_path / "profiles.yml", tmp_path / "state.yml"
    legacy.write_text("version: 1\nprofiles: [developer, base, developer]\n", encoding="utf-8")
    interpreted = read_state(state, legacy)
    assert interpreted == {"schema_version": 2, "profiles": ["base", "developer"], "modules": []}
    first = update_state(state, legacy, [], [])
    content = state.read_bytes()
    second = update_state(state, legacy, [], [])
    assert first == second and state.read_bytes() == content
    assert legacy.exists()


def test_existing_toolchains_state_resolves_new_prerequisite_without_rewrite(tmp_path):
    path = tmp_path / "state.yml"
    update_state(path, None, [], ["core", "toolchains"])
    before = path.read_bytes()
    state = read_state(path)
    assert state["modules"] == ["core", "toolchains"]
    assert resolve(registry(), "module", "toolchains")["modules"] == ["core", "mise-runtime", "toolchains"]
    assert path.read_bytes() == before


def test_m0_profile_effective_payload_roles_are_preserved():
    for name, payload in {
        "base": ["base"],
        "developer": ["mise_runtime", "toolchains", "developer"],
        "ai": ["mise_runtime", "toolchains", "ai"],
        "embedded": ["mise_runtime", "toolchains", "embedded"],
    }.items():
        plan = resolve(registry(), "profile", name)
        assert plan["roles"][0] == "identity"
        assert all(role in plan["roles"] for role in payload)


def test_failed_application_cannot_record_state():
    module_playbook = (ROOT / "playbooks/module.yml").read_text(encoding="utf-8")
    assert module_playbook.index("Apply module prerequisites") < module_playbook.index("Record applied modules")


def test_profile_compatibility_map_matches_resolved_roles():
    group_vars = yaml.safe_load((ROOT / "group_vars/all.yml").read_text(encoding="utf-8"))
    for name, roles in group_vars["profile_roles"].items():
        assert resolve(registry(), "profile", name)["roles"] == roles


def test_inventory_module_owners_are_canonical():
    inventory = yaml.safe_load((ROOT / "scripts/tool_inventory.yml").read_text(encoding="utf-8"))
    known = set(registry()["modules"])
    for tool in inventory["tools"]:
        assert set(tool.get("modules", [])) <= known


def test_doctor_module_scope_json():
    result = subprocess.run(["bash", str(ROOT / "scripts/doctor.sh"), "--json", "--module", "core"],
                            capture_output=True, text=True)
    payload = json.loads(result.stdout)
    assert payload["policy"]["module_scope"] == "core"
    assert payload["policy"]["module_statuses"] == {"core": "implemented"}
    assert {"name": "module:core", "status": "implemented", "detail": "module implementation status"} in payload["checks"]


def test_doctor_reports_language_module_status():
    result = subprocess.run(["bash", str(ROOT / "scripts/doctor.sh"), "--json", "--module", "rust"],
                            capture_output=True, text=True)
    payload = json.loads(result.stdout)
    assert any(c["name"] == "module:rust" and c["status"] == "implemented" for c in payload["checks"])


def test_doctor_mise_runtime_scope_does_not_require_language_payloads():
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/doctor.sh"), "--json", "--module", "mise-runtime"],
        capture_output=True, text=True)
    payload = json.loads(result.stdout)
    checks = {check["name"]: check["status"] for check in payload["checks"]}
    assert checks["module:mise-runtime"] == "implemented"
    assert checks["mise"] in {"matching", "older", "newer", "unknown", "missing_required", "requires_new_login"}
    for name in ("go", "gopls", "java", "mvn", "gradle"):
        assert checks[name] == "not_in_scope"


def test_verify_uses_shared_inventory_for_module_scope():
    verify = (ROOT / "roles/verify/tasks/main.yml").read_text(encoding="utf-8")
    assert "verify_scope_modules" in verify
    assert "item.modules" in verify
    assert "tool_inventory['tools']" in verify


def test_preflight_validates_architecture():
    preflight = (ROOT / "scripts/preflight.sh").read_text(encoding="utf-8")
    assert "workstation_arch.py validate" in preflight
    assert "state v2" in preflight
