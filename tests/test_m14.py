from pathlib import Path
import json
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return yaml.safe_load((ROOT / path).read_text())


def test_m14_architecture_and_deterministic_plans():
    modules = load("config/architecture.yml")["modules"]
    expected = {
        "cad": ["core", "cad"],
        "electronics": ["core", "electronics"],
        "fpga": ["core", "fpga"],
        "rf-design": ["core", "electronics", "mise-runtime", "toolchains", "rf-design"],
    }
    for name, closure in expected.items():
        assert modules[name]["status"] == "implemented"
        args = ["python3", str(ROOT / "scripts/workstation_arch.py"), "plan", "module", name, "--json"]
        first = subprocess.check_output(args, text=True)
        assert first == subprocess.check_output(args, text=True)
        assert json.loads(first)["modules"] == closure


def test_sources_packages_and_single_fpga_strategy():
    gv = load("group_vars/all.yml")
    eng = gv["engineering_tools"]
    assert eng["cad"]["provenance"] == "ubuntu-official-archive"
    assert {"freecad", "openscad"} <= set(gv["cad_packages"])
    assert "solvespace" in gv["cad_packages_optional"]
    assert {"kicad", "kicad-libraries", "ngspice"} <= set(gv["electronics_packages"])
    assert eng["electronics"]["qucs_s"]["enabled"] is False
    assert eng["fpga"]["distribution"] == "ubuntu-archive"
    assert {"yosys", "nextpnr-ice40", "nextpnr-ecp5", "iverilog", "verilator", "gtkwave", "ghdl"} <= set(gv["fpga_packages"])
    text = "\n".join((ROOT / "roles" / name / "tasks/main.yml").read_text() for name in ("cad", "electronics", "fpga"))
    assert "ppa:" not in text.lower() and "oss cad suite" not in text.lower()


def test_rf_python_is_isolated_and_no_sdr_payload():
    gv = load("group_vars/all.yml")
    rf = gv["engineering_tools"]["rf-design"]
    assert rf["environment"].startswith("{{ workstation_home }}/")
    role = (ROOT / "roles/rf_design/tasks/main.yml").read_text().lower()
    assert "uv\", pip" in role
    assert "system-site-packages" not in role and "python3 -m pip" not in role
    managed = "\n".join([
        (ROOT / "group_vars/all.yml").read_text(),
        (ROOT / "config/architecture.yml").read_text(),
        *[p.read_text() for p in (ROOT / "roles").glob("*/tasks/*.yml")],
    ]).lower()
    forbidden = ["gnuradio", "gqrx", "sdrpp", "cubicsdr", "rtl-sdr", "rtl_433",
                 "soapysdr", "hackrf", "airspy", "dump1090", "readsb", "openwebrx"]
    assert not any(word in managed for word in forbidden)


def test_fpga_has_no_hardware_actions_and_fixtures_exist():
    role = (ROOT / "roles/fpga/tasks/main.yml").read_text().lower()
    for forbidden in ("udev", "jtag", "flash", "program", "lsusb"):
        assert forbidden not in role
    for path in ("examples/electronics/ngspice/divider.cir",
                 "examples/fpga/verilog/counter.v", "examples/fpga/verilog/counter_tb.v",
                 "examples/fpga/vhdl/counter.vhd", "examples/fpga/vhdl/counter_tb.vhd",
                 "examples/rf/scikit-rf/example.py"):
        assert (ROOT / path).is_file()


def test_m14_inventory_ownership():
    tools = load("scripts/tool_inventory.yml")["tools"]
    owned = {(t["name"], tuple(t.get("modules", []))) for t in tools}
    for module, names in {
        "cad": ["freecad", "openscad"],
        "electronics": ["kicad", "ngspice", "kicad-libraries"],
        "fpga": ["yosys", "nextpnr-ice40", "nextpnr-ecp5", "iverilog", "verilator", "gtkwave", "ghdl"],
        "rf-design": ["scikit-rf"],
    }.items():
        assert all((name, (module,)) in owned for name in names)
