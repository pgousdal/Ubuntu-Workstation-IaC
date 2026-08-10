from pathlib import Path
import json
import subprocess
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load = lambda p: yaml.safe_load((ROOT / p).read_text())

def test_architecture_and_profile_are_deterministic_identity_first():
    expected = {
        "retro-debugging": ["core", "mise-runtime", "toolchains", "debugging", "java", "reverse-engineering", "retro-debugging"],
        "amiga-dev": ["core", "mise-runtime", "toolchains", "debugging", "java", "reverse-engineering", "retro-debugging", "amiga-dev"],
        "c64-dev": ["core", "mise-runtime", "toolchains", "debugging", "java", "reverse-engineering", "retro-debugging", "c64-dev"],
    }
    for name, modules in expected.items():
        raw = subprocess.check_output(["python3", str(ROOT / "scripts/workstation_arch.py"), "plan", "module", name, "--json"], text=True)
        assert json.loads(raw)["modules"] == modules
        assert json.loads(raw)["roles"][0] == "identity"
    plan = json.loads(subprocess.check_output(["python3", str(ROOT / "scripts/workstation_arch.py"), "plan", "profile", "retro-developer", "--json"], text=True))
    assert plan["roles"][0] == "identity" and {"amiga-dev", "c64-dev", "retro-debugging"} <= set(plan["modules"])
    assert load("config/architecture.yml")["profiles"]["retro"]["modules"] == []

def test_amiga_provenance_and_restricted_defaults():
    gv = load("group_vars/all.yml")
    amiga = gv["retro_development"]["amiga"]
    assert amiga["primary_toolchain"] == "gcc" and amiga["default_cpu"] == "68000"
    assert len(amiga["gcc"]["revision"]) == 40 and amiga["gcc"]["upstream"].startswith("https://codeberg.org/bebbo/")
    assert amiga["vbcc"]["channel"] == amiga["vasm_vlink"]["channel"] == "local-artifact"
    assert all(not a["enabled"] and not a["required"] and not a["filename"] for a in gv["retro_local_artifacts"])

def test_examples_templates_and_licenses():
    for target, names in {"amiga": ("c-hello", "assembly-hello", "screen-demo"), "c64": ("cc65-hello", "ca65-hello", "64tass-hello", "sprite-or-screen-demo")}.items():
        for name in names:
            base = ROOT / "examples" / target / name
            assert all((base / f).is_file() for f in ("Makefile", "README.md", "LICENSE"))
    assert (ROOT / "templates/amiga/cmake/m68k-amigaos-toolchain.cmake").is_file()
    assert (ROOT / "templates/c64/Makefile").is_file()

def test_asset_conversion_and_prg_inspection(tmp_path):
    from scripts import c64_assets
    assert c64_assets.screen_codes("ABC 123") == bytes([1, 2, 3, 32, 49, 50, 51])
    assert len(c64_assets.sprite(["#" + "." * 23] * 21)) == 64
    prg = tmp_path / "x.prg"; prg.write_bytes(b"\x01\x08\x60")
    out = subprocess.check_output([str(ROOT / "roles/retro_debugging/files/retro-prg-info"), str(prg)], text=True)
    assert "load_address=0x0801" in out

def test_emulator_policy_and_no_restricted_binary_content():
    runner = (ROOT / "scripts/retro-emulator.sh").read_text()
    assert "mktemp -d" in runner and "timeout --signal=TERM" in runner
    assert "x64sc" in runner and "x64" in runner
    forbidden = {".rom", ".adf", ".hdf", ".d64", ".crt"}
    assert not [p for p in ROOT.rglob("*") if p.is_file() and p.suffix.lower() in forbidden]
    roles = "\n".join(p.read_text().lower() for p in (ROOT / "roles").glob("*/tasks/*.yml"))
    assert "fs-uae" not in (ROOT / "roles/amiga_dev/tasks/main.yml").read_text().lower()
    assert "x64sc" not in (ROOT / "roles/c64_dev/tasks/main.yml").read_text().lower()
    assert "fs-uae --config" not in roles and "x64sc -" not in roles
