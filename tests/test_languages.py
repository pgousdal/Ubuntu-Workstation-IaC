from pathlib import Path
import json
import os
import subprocess

import yaml


ROOT = Path(__file__).resolve().parents[1]


def data():
    return yaml.safe_load((ROOT / "group_vars/all.yml").read_text(encoding="utf-8"))


def role(name):
    return (ROOT / "roles" / name / "tasks/main.yml").read_text(encoding="utf-8")


def test_runtime_registry_is_typed_and_platform_complete():
    runtimes = data()["language_runtimes"]
    assert set(runtimes) == {"rust", "go", "java", "dotnet"}
    for runtime in runtimes.values():
        assert runtime["enabled"] is True
        assert runtime["version_policy"] == "{{ external_tool_version_mode }}"
        assert runtime["platforms"] == {"24.04": "supported", "26.04": "supported"}
        assert runtime["provenance"]


def test_mise_runtime_is_the_single_shared_mise_owner_and_implementation():
    architecture = yaml.safe_load((ROOT / "config/architecture.yml").read_text(encoding="utf-8"))
    modules = architecture["modules"]
    assert modules["mise-runtime"]["modules"] == ["core"]
    assert modules["toolchains"]["modules"] == ["mise-runtime"]
    assert modules["go"]["modules"] == ["mise-runtime"]
    assert modules["java"]["modules"] == ["mise-runtime"]
    assert "toolchains" not in modules["go"]["modules"] + modules["java"]["modules"]
    inventory = yaml.safe_load((ROOT / "scripts/tool_inventory.yml").read_text(encoding="utf-8"))
    mise = [tool for tool in inventory["tools"] if tool["name"] == "mise"]
    assert len(mise) == 1 and mise[0]["modules"] == ["mise-runtime"]
    installers = [p for p in (ROOT / "roles").glob("*/tasks/main.yml")
                  if 'dest: "{{ local_bin }}/mise"' in p.read_text(encoding="utf-8")]
    assert installers == [ROOT / "roles/mise_runtime/tasks/main.yml"]


def test_rust_checksum_readiness_is_explicit_and_authoritative():
    rust = data()["language_runtimes"]["rust"]
    assert rust["installer_checksum"] == ""
    assert rust["installer_url"].startswith("https://static.rust-lang.org/rustup/dist/")
    assert rust["checksum_source"] == "official-rust-distribution-metadata"
    readiness = (ROOT / "scripts/release-readiness.sh").read_text(encoding="utf-8")
    assert '"strict_release_ready": bool(rust_checksum)' in readiness
    assert "BLOCKER under strict policy" in readiness


def test_strict_release_readiness_blocks_missing_rust_checksum():
    env = os.environ.copy()
    env["CHECKSUM_POLICY_OVERRIDE"] = "strict-fail"
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/release-readiness.sh"), "--json"],
        capture_output=True, text=True, env=env, check=False)
    payload = json.loads(result.stdout)
    assert result.returncode != 0
    assert payload["rust_readiness"] == {
        "implementation_ready": True,
        "development_install_ready": False,
        "strict_release_ready": False,
        "checksum_source": "official-rust-distribution-metadata",
        "checksum_missing": True,
    }
    assert "missing checksums under strict policy" in payload["blockers"]


def test_rust_uses_staged_rustup_and_user_scoped_cargo():
    rust = data()["language_runtimes"]["rust"]
    tasks = role("rust")
    assert rust["manager"] == "rustup"
    assert set(rust["required_components"]) == {"rustfmt", "clippy", "rust-analyzer"}
    assert "ansible.builtin.get_url" in tasks and "--no-modify-path" in tasks
    assert "become_user: \"{{ workstation_user }}\"" in tasks
    assert "curl" not in tasks and "@latest" not in tasks
    assert all(tool["version"] and tool["required"] is False for tool in rust["cargo_tools"])


def test_go_uses_mise_and_only_pinned_authoritative_module_paths():
    go = data()["language_runtimes"]["go"]
    assert go["manager"] == "mise" and go["version"].count(".") == 2
    assert {x["command"] for x in go["tools"]} >= {"gopls", "dlv", "staticcheck", "gofumpt"}
    assert all(x["module"] and x["version"].startswith("v") for x in go["tools"])
    assert "@latest" not in str(go)
    assert "become_user: \"{{ workstation_user }}\"" in role("go")


def test_java_is_temurin_21_via_mise_without_sdkman_or_java_home_override():
    java = data()["language_runtimes"]["java"]
    tasks = role("java")
    assert java["manager"] == "mise" and java["distribution"] == "temurin"
    assert java["expected_major"] == "21"
    assert java["maven_version"] and java["gradle_version"]
    assert "sdkman" not in tasks.lower() and "JAVA_HOME" not in tasks


def test_dotnet_uses_supported_canonical_ubuntu_channel():
    dotnet = data()["language_runtimes"]["dotnet"]
    tasks = role("dotnet")
    assert dotnet["manager"] == "ubuntu"
    assert dotnet["authoritative_support"] == "microsoft-documented-canonical-feed"
    assert dotnet["package"] == "dotnet-sdk-10.0"
    assert "packages.microsoft.com" not in tasks
    assert "apt_mgmt" in tasks


def test_language_inventory_ownership_and_smoke_fixtures():
    inventory = yaml.safe_load((ROOT / "scripts/tool_inventory.yml").read_text(encoding="utf-8"))
    by_module = {name: set() for name in ("rust", "go", "java", "dotnet")}
    for tool in inventory["tools"]:
        for module in tool.get("modules", []):
            if module in by_module:
                by_module[module].add(tool["name"])
    assert by_module["rust"] >= {"rustup", "rustc", "cargo", "rustfmt", "clippy", "rust-analyzer"}
    assert by_module["go"] >= {"go", "gopls", "dlv", "staticcheck", "gofumpt"}
    assert by_module["java"] == {"java", "javac", "mvn", "gradle"}
    assert by_module["dotnet"] >= {"dotnet", "dotnet-info", "dotnet-sdks"}
    for name in ("rust", "go", "java", "dotnet"):
        assert (ROOT / "examples/languages" / f"{name}-hello" / "LICENSE").exists()


def test_global_forbidden_language_install_patterns():
    text = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "roles").rglob("*.yml"))
    assert "curl | sh" not in text and "curl | bash" not in text
    assert "@latest" not in text
    lowered = text.lower().replace("sdkmanager", "")
    assert "sdkman" not in lowered
