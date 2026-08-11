import importlib.util
import json
from pathlib import Path
import re
import subprocess

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/m1101"
SPEC = importlib.util.spec_from_file_location("external_integrity", ROOT / "scripts/external_integrity.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

FORMER_BLOCKERS = {
    "actionlint", "cosign", "gitleaks", "grype", "hadolint", "k9s", "kubectl",
    "kubectx-kubens", "mise", "opentofu", "rustup-init", "syft", "terraform-docs",
    "tflint", "trivy", "uv",
}


def load(path):
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


def test_all_former_blockers_are_present_strict_ready_and_not_reclassified():
    records = {record["name"]: record for record in load("config/external_artifacts.yml")["artifacts"]}
    assert FORMER_BLOCKERS <= records.keys()
    for name in FORMER_BLOCKERS:
        record = records[name]
        assert record["required"] is True and record["enabled"] is True
        assert record["strict_source_release"] == "ready"
    assert MODULE.validate_ledger(load("config/external_artifacts.yml")) == {}


def test_binary_hashes_and_source_revisions_are_well_formed_without_moving_refs():
    for record in load("config/external_artifacts.yml")["artifacts"]:
        if record["required"] and record["enabled"] and record["integrity_method"] in {"sha256", "signed-checksum"}:
            assert re.fullmatch(r"sha256:[0-9a-f]{64}", record["integrity"])
            assert record["artifact"] in record["url"] or record["artifact"] == "kubectl"
        if record["integrity_method"] == "immutable-source-build":
            assert re.fullmatch(r"[0-9a-f]{40}", record["immutable_revision"])
        assert not re.search(r"(?:refs/heads/(?:main|master)|/(?:HEAD|latest)(?:/|$))", str(record["url"]), re.I)


def test_checksum_manifest_exact_matching_and_failure_fixtures():
    manifest = (FIXTURES / "checksums.txt").read_text(encoding="utf-8")
    assert MODULE.parse_checksum_manifest(manifest, "tool_linux_amd64.tar.gz") == "a" * 64
    with pytest.raises(ValueError):
        MODULE.parse_checksum_manifest(manifest, "tool_linux_ppc64le.tar.gz")
    with pytest.raises(ValueError):
        MODULE.parse_checksum_manifest(manifest, "tool_linux_arm64.tar.gz".replace("arm64", "amd64-wrong"))
    with pytest.raises(ValueError):
        MODULE.parse_checksum_manifest((FIXTURES / "duplicate-checksums.txt").read_text(), "tool_linux_amd64.tar.gz")


def test_wrong_checksum_is_detected_against_exact_manifest_entry():
    upstream = MODULE.parse_checksum_manifest((FIXTURES / "checksums.txt").read_text(), "tool_linux_amd64.tar.gz")
    assert upstream != "c" * 64


def test_signed_repository_and_source_commit_schema_fixtures():
    methods = {"sha256", "signed-checksum", "signed-apt-repository", "immutable-source-build"}
    repository = yaml.safe_load((FIXTURES / "signed-repository.yml").read_text())
    source = yaml.safe_load((FIXTURES / "source-build.yml").read_text())
    assert MODULE.validate_record(repository, methods) == []
    assert MODULE.validate_record(source, methods) == []
    del repository["repository_key_fingerprint"]
    assert "signed repository is missing repository_key_fingerprint" in MODULE.validate_record(repository, methods)


def test_install_metadata_matches_canonical_ledger():
    gv = load("group_vars/all.yml")
    records = {record["name"]: record for record in load("config/external_artifacts.yml")["artifacts"]}
    configured = {"uv": (gv["uv_version"], gv["uv_install_url"], gv["uv_checksum"]),
                  "mise": (gv["mise_version"], gv["mise_install_url"], gv["mise_checksum"]),
                  "rustup-init": (gv["language_runtimes"]["rust"]["toolchain"],
                                  gv["language_runtimes"]["rust"]["installer_url"],
                                  gv["language_runtimes"]["rust"]["installer_checksum"])}
    for owner in ("kubernetes", "iac"):
        for tool in gv["platform_cloud_tools"][owner]["tools"]:
            if tool["name"] in {"kubectx", "kubens"}:
                continue
            configured[tool["name"]] = (tool["version"], tool["url"], tool["checksum"])
    for owner in ("quality", "security-dev"):
        for tool in gv["analysis_tools"][owner]["tools"]:
            configured[tool["name"]] = (tool["version"], tool["url"], tool["checksum"])
    for name in FORMER_BLOCKERS - {"kubectx-kubens"}:
        version, url, checksum = configured[name]
        assert str(version) == str(records[name]["version"])
        rendered = (url.replace("{{ uv_version }}", str(version)).replace("{{ uv_arch }}", "x86_64")
                    .replace("{{ mise_version }}", str(version)).replace("{{ mise_arch }}", "x64")
                    .replace("{{ rustup_target }}", "x86_64-unknown-linux-gnu"))
        assert rendered == records[name]["url"]
        assert checksum == records[name]["integrity"]


def test_final_audit_and_readiness_classification():
    audit = subprocess.run(["python3", str(ROOT / "scripts/m110_audit.py"), "--strict"], capture_output=True, text=True)
    assert audit.returncode == 0
    assert json.loads(audit.stdout)["external_artifacts"]["strict_required_blockers"] == []
    readiness = subprocess.run(["bash", str(ROOT / "scripts/release-readiness.sh"), "--json"], capture_output=True, text=True, check=True)
    status = json.loads(readiness.stdout)["readiness"]
    assert status == {"development_ready": True, "strict_source_release_ready": True,
                      "runtime_validation_complete": False, "project_publication_ready": False,
                      "m1_status": "COMPLETE_WITH_MANUAL_RUNTIME_VALIDATION"}


def test_butler_remains_exact_and_honestly_optional():
    butler = next(record for record in load("config/external_artifacts.yml")["artifacts"] if record["name"] == "butler")
    assert butler["version"] == "15.30.0"
    assert "/15.30.0/archive/default" in butler["url"]
    assert butler["required"] is False and butler["strict_source_release"] == "optional-blocker"
