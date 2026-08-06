from pathlib import Path
import subprocess
import yaml

ROOT = Path(__file__).resolve().parents[1]

def test_yaml_files_parse():
    for path in ROOT.rglob("*.yml"):
        yaml.safe_load(path.read_text(encoding="utf-8"))

def test_shell_scripts_parse():
    for path in (ROOT / "scripts").glob("*.sh"):
        result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr

def test_sdr_is_excluded():
    workstation = (ROOT / "playbooks/workstation.yml").read_text(encoding="utf-8").lower()
    assert "sdr" not in workstation

def test_no_native_database_servers():
    vars_text = (ROOT / "group_vars/all.yml").read_text(encoding="utf-8")
    forbidden = ["postgresql-server", "mariadb-server", "redis-server"]
    for item in forbidden:
        assert item not in vars_text

def test_no_sudo_global_npm():
    text = "\n".join(p.read_text(encoding="utf-8") for p in ROOT.rglob("*") if p.is_file())
    assert "sudo npm install -g" not in text
