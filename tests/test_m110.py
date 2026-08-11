import json
from pathlib import Path
import re
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


def test_all_implemented_modules_are_role_backed_or_explicitly_composed():
    arch = load("config/architecture.yml")
    roles = {path.name for path in (ROOT / "roles").iterdir() if path.is_dir()}
    for name, module in arch["modules"].items():
        if module["status"] != "implemented":
            continue
        assert module.get("roles") or module.get("modules"), f"{name} has no implementation or composition"
        assert set(module.get("roles", [])) <= roles


def test_every_profile_and_implemented_module_resolves_identity_first():
    arch = load("config/architecture.yml")
    for kind, entries in (("profile", arch["profiles"]), ("module", arch["modules"])):
        for name, cfg in entries.items():
            if cfg["status"] != "implemented":
                continue
            result = subprocess.run(
                ["python3", str(ROOT / "scripts/workstation_arch.py"), "plan", kind, name, "--json"],
                capture_output=True, text=True, check=True)
            assert json.loads(result.stdout)["roles"][0] == "identity"


def test_external_artifact_ledger_is_typed_unique_and_strictly_classified():
    data = load("config/external_artifacts.yml")
    allowed = set(data["checksum_statuses"])
    records = data["artifacts"]
    names = [record["name"] for record in records]
    assert len(names) == len(set(names))
    required = {"uv", "mise", "rustup-init", "android-commandline-tools", "kubectl", "helm", "k9s",
                "kubectx-kubens", "opentofu", "tflint", "terraform-docs", "actionlint", "hadolint",
                "gitleaks", "trivy", "syft", "grype", "cosign", "syncterm-source", "butler", "amiga-gcc"}
    assert required <= set(names)
    for record in records:
        assert {"name", "owner", "source", "version", "architectures", "url", "integrity",
                "checksum_status", "required", "enabled", "strict_source_release", "license"} <= set(record)
        assert record["owner"] in load("config/architecture.yml")["modules"] or record["owner"] == "embedded"
        assert record["checksum_status"] in allowed
        assert str(record["url"]).startswith("https://")
        if record["checksum_status"] == "checksum_complete":
            assert re.fullmatch(r"sha256:[0-9a-f]{64}", record["integrity"])
        if record["checksum_status"] == "checksum_not_applicable":
            assert re.fullmatch(r"git:[0-9a-f]{40}", record["integrity"])
    moving = [r["name"] for r in records if r["checksum_status"] == "moving_upstream_selector"]
    assert moving == []
    butler = next(r for r in records if r["name"] == "butler")
    assert butler["version"] == "15.30.0" and "/15.30.0/archive/default" in butler["url"]


def test_m110_audit_is_deterministic_and_reports_exact_strict_blockers():
    command = ["python3", str(ROOT / "scripts/m110_audit.py")]
    first = subprocess.run(command, capture_output=True, text=True, check=True)
    second = subprocess.run(command, capture_output=True, text=True, check=True)
    assert first.stdout == second.stdout
    payload = json.loads(first.stdout)
    assert payload["architecture"]["duplicate_tool_names"] == []
    strict = subprocess.run(command + ["--strict"], capture_output=True, text=True)
    assert strict.returncode == (1 if payload["external_artifacts"]["strict_required_blockers"] else 0)


def test_inventory_has_one_record_per_tool_and_only_canonical_owners():
    inventory = load("scripts/tool_inventory.yml")["tools"]
    arch = load("config/architecture.yml")
    names = [item["name"] for item in inventory]
    assert len(names) == len(set(names))
    for item in inventory:
        assert item["category"] in {"required", "optional"}
        assert set(item.get("modules", [])) <= set(arch["modules"])
        assert set(item.get("profiles", [])) <= set(arch["profiles"])


def test_examples_have_repository_level_license_and_no_hardcoded_home():
    assert (ROOT / "examples/LICENSE").is_file()
    for path in (ROOT / "examples").rglob("*"):
        if path.is_file() and path.name != "LICENSE":
            content = path.read_bytes()
            assert b"/home/" not in content


def test_ci_and_integration_have_timeouts_and_all_plan_coverage():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    integration = (ROOT / "scripts/integration-test.sh").read_text(encoding="utf-8")
    assert "timeout-minutes:" in ci
    assert "config/architecture.yml" in integration and "implemented" in integration
    assert "timeout " in integration


def test_acceptance_evidence_and_support_documents_exist():
    acceptance = (ROOT / "docs/milestones/M1-acceptance.md").read_text(encoding="utf-8")
    for evidence in ("make check", "make preflight", "make integration-test", "make release-readiness"):
        assert evidence in acceptance
    for path in ("docs/support-matrix.md", "docs/runtime-validation.md", "docs/reproducibility.md"):
        assert (ROOT / path).is_file()
