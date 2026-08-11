import hashlib
import importlib.util
import json
from pathlib import Path
import tarfile

import pytest
import yaml

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location("workstation_backup", ROOT / "scripts/workstation_backup.py")
backup = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(backup)

def fake_home(tmp_path):
    home = tmp_path / "home"
    state = home / ".local/state/ubuntu-workstation-iac/state.yml"
    state.parent.mkdir(parents=True)
    state.write_text("schema_version: 2\nprofiles: [documentation]\nmodules: [latex]\n")
    return home

def test_architecture_and_profile():
    arch = yaml.safe_load((ROOT / "config/architecture.yml").read_text())
    gv = yaml.safe_load((ROOT / "group_vars/all.yml").read_text())
    for name in ("virtualization", "latex", "workstation-backup"):
        assert arch["modules"][name]["status"] == "implemented"
        assert arch["modules"][name]["modules"] == ["core"]
    assert arch["profiles"]["documentation"]["modules"] == ["latex"]
    assert gv["profile_roles"]["documentation"] == ["identity", "base", "latex", "documentation"]

def test_virtualbox_and_latex_policy():
    gv = yaml.safe_load((ROOT / "group_vars/all.yml").read_text())
    role = (ROOT / "roles/virtualization/tasks/main.yml").read_text()
    assert gv["virtualbox_channel"] == "ubuntu"
    assert gv["virtualbox_extension_pack_enabled"] is False
    assert gv["virtualbox_platform_policy"]["24.04"]["channel"] == "ubuntu-official-archive"
    assert gv["virtualbox_platform_policy"]["26.04"]["channel"] == "ubuntu-official-archive"
    for unsafe in ("list vms", "createvm", "startvm", "unregistervm", "extpack install", "mokutil --import", "disable secure"):
        assert unsafe not in role.lower()
    assert "texlive-full" not in gv["latex_packages"] and gv["latex_install_full"] is False
    assert {"texlive", "texlive-latex-extra", "texlive-fonts-recommended", "texlive-bibtex-extra", "biber", "latexmk"} <= set(gv["latex_packages"])
    assert "tlmgr" not in (ROOT / "roles/latex/tasks/main.yml").read_text()

def test_deterministic_plan_and_state_export(tmp_path):
    home = fake_home(tmp_path)
    assert backup.plan(home) == backup.plan(home)
    state = backup.state_export(home, ROOT)
    assert state["profiles"] == ["documentation"] and state["modules"] == ["latex"]
    assert "environment" not in json.dumps(state).lower()

def test_archive_verify_and_restore_conflict(tmp_path):
    home = fake_home(tmp_path); archive = tmp_path / "backup.tar.gz"
    result = backup.create(home, ROOT, archive)
    assert result["sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()
    assert backup.verify(archive)["valid"]
    plan = backup.restore_plan(archive, home)
    assert plan["dry_run"] and plan["conflicts"] == 1
    with pytest.raises(FileExistsError): backup.create(home, ROOT, archive)

def test_forbidden_traversal_symlink_and_unexpected_archive(tmp_path):
    for path in ("../escape", ".ssh/id_ed25519", ".kube/config", "VirtualBox VMs/a.vdi"):
        with pytest.raises(ValueError): backup.safe_relative(path)
    home = fake_home(tmp_path)
    state = home / ".local/state/ubuntu-workstation-iac/state.yml"
    state.unlink(); state.symlink_to(tmp_path / "outside")
    with pytest.raises(ValueError): backup.plan(home)
    home = fake_home(tmp_path / "fresh"); archive = tmp_path / "ok.tar.gz"
    backup.create(home, ROOT, archive)
    with tarfile.open(archive, "r:gz") as tf:
        assert all(".ssh" not in n and ".kube" not in n and ".vdi" not in n for n in tf.getnames())

def test_example_and_inventory():
    example = ROOT / "examples/latex/basic-document"
    assert all((example / name).is_file() for name in ("README.md", "main.tex", "references.bib", "Makefile"))
    assert "build/document.pdf" in (example / "README.md").read_text()
    inv = yaml.safe_load((ROOT / "scripts/tool_inventory.yml").read_text())
    names = {x["name"] for x in inv["tools"]}
    assert {"virtualbox_installed", "virtualbox_kernel_modules_present", "secure_boot_enabled", "manual_module_signing_may_be_required", "VirtualBox", "pdflatex", "xelatex", "lualatex", "latexmk", "bibtex", "biber", "pandoc", "workstation-backup"} <= names
