from pathlib import Path
import json
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load = lambda name: yaml.safe_load((ROOT / name).read_text())


def plan(kind, name):
    out = subprocess.check_output(["python3", str(ROOT / "scripts/workstation_arch.py"), "plan", kind, name, "--json"], text=True)
    return json.loads(out)


def test_architecture_profiles_and_boundaries():
    arch = load("config/architecture.yml")
    assert arch["modules"]["bbs-terminal"]["status"] == "implemented"
    assert arch["modules"]["bbs-art"]["status"] == "implemented"
    assert arch["profiles"]["bbs-developer"]["status"] == "implemented"
    assert plan("module", "bbs-terminal")["roles"][0] == "identity"
    assert plan("module", "bbs-art")["roles"][0] == "identity"
    profile = plan("profile", "bbs-developer")
    assert profile["roles"][0] == "identity"
    assert {"bbs-terminal", "bbs-art", "retro-debugging"} <= set(profile["modules"])
    assert not {"bbs-terminal", "bbs-art"} & set(plan("profile", "retro")["modules"])
    assert not {"bbs-terminal", "bbs-art"} & set(plan("profile", "retro-developer")["modules"])


def test_sources_pins_integrity_and_configuration_policy():
    gv = load("group_vars/all.yml")
    sync = gv["bbs_tools"]["syncterm"]
    assert sync["version"] != "latest" and "latest" not in sync["source_url"].lower()
    assert sync["upstream"] == "https://gitlab.synchro.net/main/sbbs"
    assert len(sync["revision"]) == 40
    assert sync["config_policy"] == "preserve"
    net = gv["bbs_tools"]["netrunner"]
    assert net["channel"] == "local-artifact" and not net["enabled"] and net["blocker"]
    for tool in gv["bbs_art_tools"].values():
        assert tool["version"] and tool["upstream"].startswith("https://")
        assert tool["config_policy"] == "preserve"
    assert gv["bbs_art_tools"]["moebius"]["upstream"] == "https://github.com/blocktronics/moebius"
    assert gv["bbs_art_tools"]["pablodraw"]["runtime_owner"] == "dotnet"
    assert gv["bbs_art_tools"]["durdraw"]["channel"] == "uv-tool"
    roles = "\n".join(p.read_text().lower() for p in (ROOT / "roles").glob("bbs_*/tasks/*.yml"))
    for forbidden in ("pip install", "curl |", "/dev/tty", "telnet ", "ssh ", "rlogin "):
        assert forbidden not in roles


def test_cp437_strict_roundtrip_and_replacement():
    from scripts.textmode import convert
    raw = bytes([0xB3, 0xC4, 0xDA, 0xBF, 0xDB, 0xDC, 0xDF, 0xB0, 0xB1, 0xB2])
    assert convert(convert(raw, "cp437", "utf-8", "strict"), "utf-8", "cp437", "strict") == raw
    with pytest.raises(UnicodeEncodeError):
        convert("🙂".encode(), "utf-8", "cp437", "strict")
    assert convert("🙂".encode(), "utf-8", "cp437", "replace") == b"?"


def test_sauce_valid_absent_malformed_and_bounded(tmp_path):
    from scripts.sauce import MAX_FILE_SIZE, SauceError, read_record, validate
    fixture = ROOT / "examples/bbs/sauce/metadata-example.ans"
    assert validate(fixture)["tinfo1"] == 80 and validate(fixture)["tinfo2"] == 25
    absent = tmp_path / "absent.ans"; absent.write_bytes(b"plain")
    assert read_record(absent) is None
    malformed = tmp_path / "bad.ans"; malformed.write_bytes(b"x" * 10 + b"SAUCE00" + b" " * 121)
    with pytest.raises(SauceError):
        validate(malformed)
    huge = tmp_path / "huge.ans"
    with huge.open("wb") as stream:
        stream.truncate(MAX_FILE_SIZE + 1)
    with pytest.raises(SauceError):
        read_record(huge)


def test_original_fixtures_and_capability_metadata():
    subprocess.run(["python3", str(ROOT / "scripts/bbs_fixtures.py")], check=True)
    for name in ("hello-80x25.ans", "colors.ans", "cp437-boxes.ans"):
        subprocess.run(["python3", str(ROOT / "scripts/textmode.py"), "ansi-info", str(ROOT / "examples/bbs/ansi" / name)], check=True)
    caps = load("group_vars/all.yml")["bbs_capabilities"]
    assert caps["formats"]["SyncTERM"]["PETSCII"] and caps["formats"]["SyncTERM"]["ATASCII"]
    assert caps["formats"]["PabloDraw"]["RIP"]
    assert caps["transfers"]["SyncTERM"] == {"XModem": True, "YModem": True, "ZModem": True}
    assert caps["dimensions"] == ["80x25", "80x50", "40-column"]
