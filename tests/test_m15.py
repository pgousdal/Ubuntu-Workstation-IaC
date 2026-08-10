from pathlib import Path
import json
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return yaml.safe_load((ROOT / path).read_text())


def test_m15_plans_are_deterministic_and_identity_first():
    expected = {
        "debugging": ["core", "mise-runtime", "toolchains", "debugging"],
        "profiling": ["core", "mise-runtime", "toolchains", "debugging", "profiling"],
        "quality": ["core", "mise-runtime", "toolchains", "quality"],
        "security-dev": ["core", "mise-runtime", "toolchains", "security-dev"],
        "reverse-engineering": ["core", "mise-runtime", "toolchains", "debugging", "java", "reverse-engineering"],
    }
    for module, closure in expected.items():
        cmd = ["python3", str(ROOT / "scripts/workstation_arch.py"), "plan", "module", module, "--json"]
        first = subprocess.check_output(cmd, text=True)
        assert first == subprocess.check_output(cmd, text=True)
        plan = json.loads(first)
        assert plan["modules"] == closure and plan["roles"][0] == "identity"


def test_canonical_ownership_and_uv_isolation():
    gv = load("group_vars/all.yml")
    assert not {"gdb", "lldb", "valgrind"} & set(gv["developer_packages"])
    assert {"gdb", "lldb", "gdb-multiarch", "valgrind"} <= set(gv["analysis_tools"]["debugging"]["packages"]["required"])
    assert gv["analysis_tools"]["security-dev"]["environment"] != gv["analysis_tools"]["reverse-engineering"]["environment"]
    inventory = load("scripts/tool_inventory.yml")["tools"]
    for name in ("gdb", "lldb", "valgrind"):
        owners = [t["modules"] for t in inventory if t["name"] == name]
        assert owners == [["debugging"]]


def test_safety_boundaries_and_optional_proprietary_tools():
    text = "\n".join(p.read_text().lower() for p in (ROOT / "roles").glob("*/tasks/*.yml"))
    forbidden = ("perf_event_paranoid=", "sysctl -w", "ptrace(", "gitleaks detect", "trivy image", "trivy fs", "grype db update", "cosign sign", "cosign generate-key-pair", "binfmt", "metasploit", "john the ripper", "hashcat")
    assert not any(item in text for item in forbidden)
    re_meta = load("group_vars/all.yml")["analysis_tools"]["reverse-engineering"]
    assert re_meta["proprietary_tools"] == {"binary_ninja": False, "ida_free": False}
    assert re_meta["frida"]["enabled"] is False and re_meta["angr"]["enabled"] is False


def test_sources_pins_and_strict_checksum_precheck():
    gv = load("group_vars/all.yml")
    for owner in ("quality", "security-dev"):
        for tool in gv["analysis_tools"][owner]["tools"]:
            assert tool["version"] and "latest" not in tool["url"].lower()
            assert tool["url"].startswith("https://github.com/")
    checksum_role = (ROOT / "roles/checksum_policy/tasks/main.yml").read_text()
    external_role = (ROOT / "roles/external_binary/tasks/main.yml").read_text()
    assert external_role.index("Apply checksum policy") < external_role.index("Download pinned official")
    assert "strict-fail" in checksum_role


def test_fixtures_and_docs_present():
    paths = [
        "examples/debugging/c-debug/main.c", "examples/debugging/sanitizer/main.c",
        "examples/profiling/cpu-demo/main.c", "examples/quality/cpp/main.cpp",
        "examples/security/fake-secret/example.env", "examples/security/semgrep/example.py",
        "examples/reverse-engineering/tiny-elf/main.c", "docs/debugging.md",
        "docs/profiling.md", "docs/quality.md", "docs/security-development.md",
        "docs/reverse-engineering.md",
    ]
    assert all((ROOT / path).is_file() for path in paths)
