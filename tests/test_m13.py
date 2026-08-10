from pathlib import Path
import json
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return yaml.safe_load((ROOT / path).read_text())


def test_m13_architecture_and_dependencies():
    modules = load("config/architecture.yml")["modules"]
    assert modules["android"]["modules"] == ["java"]
    assert modules["kubernetes"]["modules"] == ["core"]
    assert modules["iac"]["modules"] == ["core"]
    assert modules["devcontainers"]["modules"] == ["docker-runtime", "mise-runtime"]
    assert modules["docker-runtime"]["roles"] == ["docker"]
    assert all(modules[name]["status"] == "implemented" for name in
               ["android", "kubernetes", "iac", "devcontainers", "docker-runtime"])


def test_android_defaults_and_safety():
    gv = load("group_vars/all.yml")
    assert gv["android_enabled"] is True
    assert gv["android_accept_licenses"] is False
    assert gv["android_install_emulator"] is False
    assert gv["android_install_studio"] is False
    assert gv["android_create_avd"] is False
    assert gv["android_sdk_root"].startswith("{{ workstation_home }}/")
    meta = gv["platform_cloud_tools"]["android"]
    assert meta["commandline_tools_url"].startswith("https://dl.google.com/android/repository/")
    source = (ROOT / "roles/android/tasks/main.yml").read_text()
    assert "yes |" not in source and "avdmanager create" not in source
    assert "udev" not in source.lower()


def test_kubernetes_is_client_only_and_preserves_kubeconfig():
    gv = load("group_vars/all.yml")
    assert gv["kubernetes_install_kind"] is False
    assert gv["kubernetes_install_minikube"] is False
    source = (ROOT / "roles/kubernetes/tasks/main.yml").read_text().lower()
    assert ".kube/config" not in source
    assert "cluster create" not in source and "kind create" not in source


def test_iac_defaults_are_safe_and_commands_distinct():
    gv = load("group_vars/all.yml")
    assert gv["install_opentofu"] is True
    assert gv["install_terraform"] is False
    assert gv["install_packer"] is False
    tools = {x["name"]: x for x in gv["platform_cloud_tools"]["iac"]["tools"]}
    assert tools["opentofu"]["command"] == "tofu"
    assert tools["terraform"]["command"] == "terraform"
    source = (ROOT / "roles/iac/tasks/main.yml").read_text().lower()
    assert " apply" not in source and " init" not in source
    assert "credential" not in source


def test_devcontainers_is_pinned_user_scoped_and_examples_exist():
    gv = load("group_vars/all.yml")
    meta = gv["platform_cloud_tools"]["devcontainers"]
    assert meta["package"] == "@devcontainers/cli"
    assert meta["version"] and meta["version"] != "latest"
    source = (ROOT / "roles/devcontainers/tasks/main.yml").read_text()
    assert "become_user: \"{{ workstation_user }}\"" in source
    assert "devcontainer build" not in source and "@latest" not in source
    for name in ["python", "node", "rust", "generic-ubuntu"]:
        assert (ROOT / "examples/devcontainers" / name / ".devcontainer/devcontainer.json").is_file()


def test_inventory_owns_all_m13_commands():
    tools = load("scripts/tool_inventory.yml")["tools"]
    owners = {(x["name"], tuple(x.get("modules", []))) for x in tools}
    expected = {
        "android": ["adb", "fastboot", "sdkmanager", "avdmanager"],
        "kubernetes": ["kubectl", "helm", "k9s", "kubectx", "kubens", "stern", "kind", "minikube"],
        "iac": ["tofu", "terraform", "packer", "tflint", "terraform-docs", "terragrunt", "checkov"],
        "devcontainers": ["devcontainer"],
    }
    for module, names in expected.items():
        assert all((name, (module,)) in owners for name in names)


def test_m13_plans_are_deterministic_and_state_records_closure(tmp_path):
    script = ROOT / "scripts/workstation_arch.py"
    expected = {
        "android": ["core", "mise-runtime", "java", "android"],
        "kubernetes": ["core", "kubernetes"],
        "iac": ["core", "iac"],
        "devcontainers": ["core", "docker-runtime", "mise-runtime", "devcontainers"],
    }
    state = tmp_path / "state.yml"
    legacy = tmp_path / "profiles.yml"
    for module, closure in expected.items():
        args = ["python3", str(script), "plan", "module", module, "--json"]
        first = subprocess.check_output(args, text=True)
        assert first == subprocess.check_output(args, text=True)
        assert json.loads(first)["modules"] == closure
        for item in closure:
            subprocess.check_call(["python3", str(script), "state", "--state", str(state),
                                   "--legacy", str(legacy), "--write", f"--add-module={item}"],
                                  stdout=subprocess.DEVNULL)
    applied = json.loads(subprocess.check_output(
        ["python3", str(script), "state", "--state", str(state), "--legacy", str(legacy)], text=True))
    assert applied["modules"] == sorted({x for closure in expected.values() for x in closure})
