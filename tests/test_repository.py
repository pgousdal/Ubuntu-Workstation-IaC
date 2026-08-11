from pathlib import Path
import json
import shutil
import subprocess
import yaml

import pytest

ROOT = Path(__file__).resolve().parents[1]
GROUP_VARS = ROOT / "group_vars/all.yml"
PLAYBOOKS = [
    ROOT / "playbooks/workstation.yml",
    ROOT / "playbooks/profile.yml",
    ROOT / "playbooks/profile_plan.yml",
    ROOT / "playbooks/module.yml",
    ROOT / "playbooks/module_plan.yml",
    ROOT / "playbooks/verify.yml",
]
COMPOSE_DIRS = ["ai", "databases", "documentation", "testing", "web"]
TOOL_INVENTORY = ROOT / "scripts/tool_inventory.yml"

EXPECTED_PROFILES = [
    "base", "developer", "ai", "gamedev", "graphics", "pixelart", "audio",
    "video", "content_creator", "retro", "embedded", "documentation",
    "networking", "docker", "office", "retro-developer", "bbs-developer",
]


def vars_data():
    return yaml.safe_load(GROUP_VARS.read_text(encoding="utf-8"))


def tool_inventory_data():
    return yaml.safe_load(TOOL_INVENTORY.read_text(encoding="utf-8"))


def all_text():
    lines = []
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if ".git" in p.parts or p.suffix in {".pyc", ".pyo", ".retry"}:
            continue
        if "tests" in p.parts:
            continue
        try:
            lines.append(p.read_text(encoding="utf-8"))
        except (UnicodeDecodeError, IsADirectoryError):
            continue
    return "\n".join(lines)


def code_text(*dirs):
    """Code-only content (no docs, no comments) used for policy guards."""
    lines = []
    for d in dirs:
        for p in (ROOT / d).rglob("*"):
            if not p.is_file() or p.suffix not in {".yml", ".yaml", ".sh", ".cfg"}:
                continue
            for raw in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                if raw.strip().startswith("#"):
                    continue
                lines.append(raw)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Parsing / syntax
# ---------------------------------------------------------------------------
def test_yaml_files_parse():
    for path in ROOT.rglob("*.yml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert data is not None
    assert isinstance(vars_data(), dict)


def test_shell_scripts_parse():
    for path in (ROOT / "scripts").glob("*.sh"):
        result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
        assert result.returncode == 0, f"{path.name}: {result.stderr}"


@pytest.mark.skipif(shutil.which("ansible-playbook") is None, reason="ansible-playbook not available")
@pytest.mark.parametrize("playbook", [str(p) for p in PLAYBOOKS])
def test_playbook_syntax(playbook):
    result = subprocess.run(
        ["ansible-playbook", "--syntax-check", "-i", str(ROOT / "inventory/localhost.yml"), playbook],
        capture_output=True, text=True)
    assert result.returncode == 0, f"Syntax check failed for {playbook}:\n{result.stdout}\n{result.stderr}"


def test_all_yaml_files_end_with_newline():
    for path in ROOT.rglob("*.yml"):
        if ".git" in path.parts:
            continue
        text = path.read_bytes()
        assert text.endswith(b"\n"), f"{path} does not end with a newline"
        # no trailing blank line(s)
        assert not text.endswith(b"\n\n"), f"{path} has trailing blank lines"


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------
def test_all_profiles_selectable():
    assert set(EXPECTED_PROFILES) == set(vars_data()["profile_roles"].keys())


def test_profile_prerequisites_resolve():
    roles_dir = ROOT / "roles"
    profiles = vars_data()["profile_roles"]
    for profile, roles in profiles.items():
        assert roles, f"profile {profile} has no roles"
        assert roles[-1] == profile, f"expected terminal role {profile} in {roles}"
        for role in roles:
            assert (roles_dir / role / "tasks").is_dir(), f"missing role dir for {role} (needed by {profile})"


def test_profile_dependency_model_complete():
    for profile, roles in vars_data()["profile_roles"].items():
        assert "base" in roles, f"profile {profile} does not depend on base"


def test_profile_roles_have_no_duplicates():
    for profile, roles in vars_data()["profile_roles"].items():
        dupes = [r for r in set(roles) if roles.count(r) > 1]
        assert not dupes, f"profile {profile} contains duplicate roles: {dupes}"


def test_every_profile_starts_with_identity():
    for profile, roles in vars_data()["profile_roles"].items():
        assert roles[0] == "identity", f"profile {profile} must start with the identity role"


def test_profile_plan_playbook_exists():
    assert (ROOT / "playbooks/profile_plan.yml").exists()


# ---------------------------------------------------------------------------
# Identity / platform
# ---------------------------------------------------------------------------
def test_identity_role_resolves_home_from_account_db():
    role = (ROOT / "roles/identity/tasks/main.yml").read_text(encoding="utf-8")
    assert "getent" in role, "identity must resolve home via the account database"
    assert "workstation_user_override" in role, "identity must support an explicit override"
    assert "Refuse to provision as root" in role, "identity must guard against root"


def test_platform_variables_are_configured():
    data = vars_data()
    assert data["supported_distributions"] == ["Ubuntu"]
    assert data["supported_architectures"] == ["x86_64"]
    assert data["allow_unsupported_arch"] is False
    assert data["allow_unsupported_release"] is False
    assert data["supported_releases"] == ["24.04", "26.04"]


def test_playbooks_load_group_vars_explicitly():
    for pb in ["workstation.yml", "profile.yml", "profile_plan.yml", "module.yml", "module_plan.yml", "verify.yml"]:
        text = (ROOT / "playbooks" / pb).read_text(encoding="utf-8")
        assert "group_vars/all.yml" in text, f"{pb} must load group_vars/all.yml explicitly"


# ---------------------------------------------------------------------------
# Policy guards
# ---------------------------------------------------------------------------
def test_sdr_is_excluded():
    src = code_text("roles", "scripts", "playbooks", "group_vars", "compose").lower()
    for bad in ["sdr", "gqrx", "rtl-sdr", "hackrf", "gnuradio", "sdrangel"]:
        assert bad not in src, f"forbidden SDR reference detected: {bad}"


def test_no_native_database_servers():
    src = code_text("roles", "group_vars").lower()
    forbidden = ["postgresql-server", "mariadb-server", "mysql-server", "redis-server"]
    for item in forbidden:
        assert item not in src, f"native database server reference detected: {item}"


def test_no_sudo_global_npm():
    src = code_text("roles", "scripts", "playbooks", "group_vars")
    assert "sudo npm install -g" not in src


def test_compound_no_curl_pipe_sh():
    src = "\n".join(
        p.read_text(encoding="utf-8").split("\n---")[0]
        for p in (ROOT / "roles").rglob("main.yml")
    ) + "\n" + "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "scripts").glob("*.sh"))
    for forbidden in ["curl | sh", "curl | bash", "curl -sSL", "curl -fsSL", "install.sh |"]:
        assert forbidden not in src, f"unguarded curl|sh detected: {forbidden}"


def test_uv_installer_no_unguarded_curl():
    src = (ROOT / "roles/toolchains/tasks/main.yml").read_text(encoding="utf-8")
    assert "get_url" in src
    assert "curl" not in src


def test_external_installers_use_get_url():
    for role in ["mise_runtime", "toolchains", "embedded"]:
        src = (ROOT / f"roles/{role}/tasks/main.yml").read_text(encoding="utf-8")
        assert "get_url" in src, f"{role} external installers must use get_url"
        assert "curl" not in src, f"{role} must not use curl"


# ---------------------------------------------------------------------------
# Flatpak (typed model + LDtk)
# ---------------------------------------------------------------------------
def _all_flatpak_apps():
    data = vars_data()
    return data["gamedev_flatpak_apps"] + data["pixelart_flatpak_apps"]


def test_flatpak_apps_are_typed():
    for app in _all_flatpak_apps():
        assert "id" in app and app["id"], f"flatpak app missing id: {app}"
        assert "required" in app and isinstance(app["required"], bool), f"flatpak app {app.get('id')} missing required bool"


def test_ldtk_id_typo_is_fixed():
    ids = [a["id"] for a in _all_flatpak_apps()]
    assert "io.ldtk.LDtktk" not in ids, "LDtk ID typo still present"
    assert "io.ldtk.LDtk" in ids, "correct LDtk ID io.ldtk.LDtk must be present"
    ldtk = next(a for a in _all_flatpak_apps() if a["id"] == "io.ldtk.LDtk")
    assert ldtk["required"] is False, "LDtk is not on Flathub yet; it must be optional"
    assert "ldtk" in ldtk["fallback"].lower(), "LDtk must document its fallback"


def test_verify_flatpak_apps_derived():
    data = vars_data()
    assert "verify_flatpak_apps" in data, "verify_flatpak_apps must be defined"
    expr = data["verify_flatpak_apps"]
    assert isinstance(expr, str), "verify_flatpak_apps is a Jinja expression over the typed lists"
    assert "gamedev_flatpak_apps" in expr and "pixelart_flatpak_apps" in expr
    # verify_flatpak_apps is now the enriched canonical structure (concatenation
    # of the typed lists), not a projection of ids only.
    assert "map(attribute='id')" not in expr, \
        "verify_flatpak_apps must preserve full Flatpak metadata (not collapse to ids)"


# ---------------------------------------------------------------------------
# apt_mgmt / flatpak_mgmt shared roles
# ---------------------------------------------------------------------------
def test_package_roles_use_shared_mechanism():
    apt_roles = ["base", "developer", "graphics", "audio", "video",
                 "content_creator", "retro", "embedded", "documentation",
                 "networking", "gamedev", "pixelart"]
    for role in apt_roles:
        src = (ROOT / f"roles/{role}/tasks/main.yml").read_text(encoding="utf-8")
        assert "apt_mgmt" in src, f"{role} must use the shared apt_mgmt mechanism"


def test_apt_mgmt_has_required_fail_and_optional_warn():
    src = (ROOT / "roles/apt_mgmt/tasks/main.yml").read_text(encoding="utf-8")
    assert "pm_required" in src and "pm_optional" in src
    assert "fail" in src, "apt_mgmt must fail on unavailable required packages"


def test_flatpak_roles_use_shared_mechanism():
    for role in ["gamedev", "pixelart"]:
        src = (ROOT / f"roles/{role}/tasks/main.yml").read_text(encoding="utf-8")
        assert "flatpak_mgmt" in src, f"{role} must use the shared flatpak_mgmt mechanism"
        assert "flatpak_install_optional" in src


def test_flatpak_var_name_is_consistent():
    data = vars_data()
    assert "flatpak_install_optional" in data
    assert data["flatpak_install_optional"] is True
    assert "flatpak_optional_install" not in data, "old variable name must be gone"


def test_package_lists_have_no_duplicates():
    data = vars_data()
    keys = ["base_packages", "developer_packages", "graphics_packages",
            "audio_packages", "retro_packages", "documentation_packages",
            "networking_packages", "video_packages", "content_creator_packages",
            "gamedev_apt_packages", "pixelart_apt_packages", "embedded_packages"]
    for key in keys:
        if isinstance(data.get(key), list):
            dupes = [x for x in set(data[key]) if data[key].count(x) > 1]
            assert not dupes, f"{key} contains duplicates: {dupes}"


# ---------------------------------------------------------------------------
# External tool version policy
# ---------------------------------------------------------------------------
def test_pinned_versions_are_configured():
    data = vars_data()
    for key in ["uv_version", "mise_version", "mise_node_version", "uv_python_versions",
                "arduino_cli_version"]:
        assert data.get(key), f"{key} must be set"
    for pkg, cfg in data["node_cli_packages"].items():
        assert cfg.get("version"), f"{pkg} missing pinned version"
    assert data["uv_tools_update"] == []
    assert data["node_cli_force_update"] == []


def test_optional_installers_default_to_off():
    data = vars_data()
    assert data["install_arduino_cli"] is False, "arduino-cli must default off (opt-in)"
    assert data["embedded_serial_udev"] is False, "serial udev must default off (opt-in)"
    assert data["docker_log_limit"] is True


def test_embedded_supports_required_targets():
    data = vars_data()
    pkgs = data["embedded_packages"]
    for tool in ["avrdude", "gcc-avr", "gcc-arm-none-eabi", "openocd", "dfu-util", "picocom"]:
        assert tool in pkgs, f"embedded missing {tool}"
    assert "arduino_cli_install_url" in data
    assert "v{{ arduino_cli_version }}" in data["arduino_cli_install_url"]


# ---------------------------------------------------------------------------
# OBS / content-creator contracts
# ---------------------------------------------------------------------------
def test_obs_plugins_have_full_contracts():
    data = vars_data()
    assert data["obs_plugins_enabled"] is False
    for plugin in data["obs_plugins"]:
        for key in ["version", "checksum_sha256", "destination", "uninstall", "available_on_flathub"]:
            assert key in plugin, f"obs plugin {plugin['name']} missing contract key {key}"


# ---------------------------------------------------------------------------
# Compose
# ---------------------------------------------------------------------------
def _compose_yaml():
    return {d.name: d / "compose.yml" for d in sorted((ROOT / "compose").iterdir()) if d.is_dir()}


@pytest.mark.skipif(shutil.which("docker") is None, reason="docker not available")
@pytest.mark.parametrize("compose_name", COMPOSE_DIRS)
def test_compose_config(compose_name):
    result = subprocess.run(
        ["docker", "compose", "-f", str(ROOT / "compose" / compose_name / "compose.yml"), "config"],
        capture_output=True, text=True)
    assert result.returncode == 0, f"{compose_name}: {result.stderr}"


def test_every_compose_dir_has_env_example():
    for name, compose in _compose_yaml().items():
        assert compose.exists()
        assert (compose.parent / ".env.example").exists(), f"missing .env.example for {name}"


def test_compose_binds_to_localhost():
    for compose in _compose_yaml().values():
        data = yaml.safe_load(compose.read_text(encoding="utf-8"))
        for svc, cfg in data.get("services", {}).items():
            for port in cfg.get("ports", []):
                assert str(port).startswith("127.0.0.1:"), \
                    f"port not bound to localhost in {compose.name}/{svc}: {port}"


def test_compose_has_project_name_and_restart():
    for compose in _compose_yaml().values():
        data = yaml.safe_load(compose.read_text(encoding="utf-8"))
        assert "name" in data, f"missing project name in {compose.name}"
        for svc in data.get("services", {}).values():
            assert "restart" in svc, f"missing restart policy in {compose.name}/{svc}"


# ---------------------------------------------------------------------------
# Makefile targets
# ---------------------------------------------------------------------------
def test_makefile_has_required_targets():
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    for target in ["profile-plan", "doctor-json", "compose-reset", "compose-logs",
                   "compose-config", "integration-test", "check", "verify"]:
        assert target in makefile, f"Makefile missing target {target}"


def test_makefile_compose_guard_rejects_unknown_profiles():
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "VALID_PROFILE" in makefile, "Makefile must validate PROFILE for compose targets"
    assert "_compose_guard" in makefile


# ---------------------------------------------------------------------------
# Doctor / verify shared inventory
# ---------------------------------------------------------------------------
def test_tool_inventory_parses_and_is_valid():
    inv = tool_inventory_data()
    assert "tools" in inv and inv["tools"], "tool_inventory.yml must define tools"
    for t in inv["tools"]:
        assert t["name"] and t["category"] in {"required", "optional"}, f"bad tool entry: {t}"
        assert t["command"], f"tool {t['name']} missing command"


def test_doctor_tools_match_inventory():
    doctor = (ROOT / "scripts/doctor.sh").read_text(encoding="utf-8")
    helper = subprocess.run(["bash", "-n", str(ROOT / "scripts/doctor.sh")], capture_output=True)
    assert helper.returncode == 0
    inv_names = [t["name"] for t in tool_inventory_data()["tools"]]
    # doctor.sh must not hardcode a divergent tool list; it reads the inventory
    assert "tool_inventory.yml" in doctor, "doctor.sh must consume tool_inventory.yml"
    assert "python3" in doctor, "doctor.sh must parse the inventory"


def test_verify_role_uses_shared_inventory():
    verify = (ROOT / "roles/verify/tasks/main.yml").read_text(encoding="utf-8")
    assert "tool_inventory.yml" in verify, "verify role must consume tool_inventory.yml"


def test_doctor_json_is_valid_and_deterministic():
    script = ROOT / "scripts/doctor.sh"
    subprocess.run(["bash", "-n", str(script)], check=True)
    first = subprocess.run(["bash", str(script), "--json"], capture_output=True, text=True)
    second = subprocess.run(["bash", str(script), "--json"], capture_output=True, text=True)
    assert first.returncode == second.returncode
    assert first.stdout == second.stdout, "doctor --json output must be deterministic"
    import json
    payload = json.loads(first.stdout)
    assert "system" in payload and "checks" in payload and "summary" in payload
    assert payload["summary"]["missing_required"] >= 0


def test_doctor_returns_nonzero_on_required_missing():
    doctor = (ROOT / "scripts/doctor.sh").read_text(encoding="utf-8")
    assert "missing_required" in doctor, "doctor must track missing required tools"
    assert "tool_inventory.yml" in doctor


# ---------------------------------------------------------------------------
# Required files / documentation
# ---------------------------------------------------------------------------
def test_required_files_and_docs_exist():
    required = [
        ROOT / "README.md", ROOT / "CHANGELOG.md", ROOT / "AGENTS.md",
        ROOT / "docs/architecture.md", ROOT / "docs/packages.md",
        ROOT / "docs/flatpak.md", ROOT / "docs/external-tools.md",
        ROOT / "docs/embedded.md", ROOT / "docs/testing.md",
        ROOT / "docs/release-checklist.md",
        ROOT / "docs/profiles.md", ROOT / "docs/docker.md",
        ROOT / "files/local-apps/README.md", ROOT / "files/godot-addons/README.md",
        ROOT / "Makefile", ROOT / "inventory/localhost.yml",
        ROOT / "scripts/bootstrap.sh", ROOT / "scripts/doctor.sh",
        ROOT / "scripts/integration-test.sh", TOOL_INVENTORY,
        ROOT / "roles/identity/tasks/main.yml",
        ROOT / "roles/apt_mgmt/tasks/main.yml",
        ROOT / "roles/flatpak_mgmt/tasks/main.yml",
    ]
    for path in required:
        assert path.exists(), f"missing required file {path}"
    assert (ROOT / ".github/workflows").is_dir()


# ---------------------------------------------------------------------------
# Package / variable hygiene
# ---------------------------------------------------------------------------
def test_selectable_profiles_var_matches_map():
    data = vars_data()
    assert "selectable_profiles" in data
    assert set(EXPECTED_PROFILES) == set(data["profile_roles"].keys())


def test_representative_variable_types():
    data = vars_data()
    assert isinstance(data["profile_roles"], dict)
    assert isinstance(data["uv_tools"], dict)
    assert isinstance(data["node_cli_packages"], dict)
    assert all(isinstance(v, str) for v in data["uv_tools"].values())
    assert isinstance(data["uv_python_versions"], list)
    assert all(isinstance(p, str) for p in data["uv_python_versions"])
    assert isinstance(data["docker_add_user_to_group"], bool)
    assert isinstance(data["install_claude_code"], bool)
    assert isinstance(data["flatpak_install_optional"], bool)


def test_local_artifact_config_is_conservative():
    data = vars_data()
    assert data["pinokio_deb_filename"] == "", "pinokio deb must default to empty (opt-in)"
    assert data["dialogic_archive"] == "", "dialogic archive must default empty"
    assert data["dialogic_install"] is False, "dialogic must default off"
    assert data["install_losslesscut"] is False, "losslesscut must default off (opt-in)"
    assert data["obs_plugins_enabled"] is False, "OBS plugins must default off"


def test_no_secrets_committed():
    src = all_text()
    for token in ["sk-", "ghp_", "password:", "api_key:", "secret:"]:
        assert token not in src, f"suspicious secret-like token found: {token}"


def test_compose_env_example_has_no_real_secrets():
    for example in (ROOT / "compose").rglob(".env.example"):
        text = example.read_text(encoding="utf-8")
        for line in text.splitlines():
            if line.startswith("#") or not line.strip():
                continue
            key, _, value = line.partition("=")
            if any(s in key.lower() for s in ["password", "secret", "key"]):
                assert value.strip().lower() in {"", "devonly", "changeme", "postgres"}, \
                    f"env example {example} may contain a real secret: {key}={value}"


# ---------------------------------------------------------------------------
# M0.2.1: Flatpak enrichment (name / enabled / license_sensitive), Aseprite opt-in
# ---------------------------------------------------------------------------
def test_flatpak_entries_are_enriched():
    for app in _all_flatpak_apps():
        assert "name" in app and app["name"], f"flatpak {app.get('id')} missing name"
        assert "profile" in app, f"flatpak {app.get('id')} missing profile"
        assert isinstance(app["enabled"], bool), f"flatpak {app.get('id')} enabled must be bool"
        assert isinstance(app["license_sensitive"], bool), f"flatpak {app.get('id')} license_sensitive must be bool"
        assert isinstance(app["required"], bool)


def test_aseprite_is_disabled_opt_in_and_license_sensitive():
    aseprite = next(a for a in _all_flatpak_apps() if a["id"] == "org.aseprite.Aseprite")
    assert aseprite["enabled"] is False, "Aseprite must be disabled by default (commercial)"
    assert aseprite["required"] is False, "disabled apps must not be required"
    assert aseprite["license_sensitive"] is True, "Aseprite is commercial and license-sensitive"
    assert "libresprite" in aseprite["fallback"].lower() and "pixelorama" in aseprite["fallback"].lower(), \
        "Aseprite fallback must point at the free alternatives"


def test_no_disabled_app_is_required():
    for app in _all_flatpak_apps():
        if not app["enabled"]:
            assert app["required"] is False, f"disabled app {app.get('id')} must not be required"


def test_godotsharp_is_experimental_and_optional():
    godotsharp = next(a for a in _all_flatpak_apps() if a["id"] == "org.godotengine.GodotSharp")
    assert godotsharp["required"] is False, "GodotSharp is community-maintained; must stay optional"
    assert "community" in godotsharp["fallback"].lower(), "GodotSharp must be documented as community-maintained"


def test_flatpak_mgmt_skips_disabled_apps():
    src = (ROOT / "roles/flatpak_mgmt/tasks/main.yml").read_text(encoding="utf-8")
    assert "selectattr('enabled', 'default', true)" in src, "flatpak_mgmt must restrict to enabled apps"
    assert "fm_disabled_apps" in src


def test_tool_inventory_flatpaks_match_group_vars():
    inv = tool_inventory_data()
    inv_apps = inv["flatpaks"]
    assert len(inv_apps) == len(_all_flatpak_apps())
    expected_by_id = {a["id"]: a for a in _all_flatpak_apps()}
    for e in inv_apps:
        g = expected_by_id[e["id"]]
        for key in ["name", "profile", "enabled", "required", "license_sensitive", "fallback"]:
            assert e.get(key) == g.get(key), \
                f"tool_inventory flatpak {e['id']} field {key} out of sync with group_vars"
        assert set(e) >= {"id", "name", "profile", "enabled", "required", "license_sensitive"}


def test_verify_flatpak_apps_matches_tool_inventory_flatpaks():
    inv = tool_inventory_data()
    expr = vars_data()["verify_flatpak_apps"]
    assert "gamedev_flatpak_apps + pixelart_flatpak_apps" in expr
    inv_ids = [f["id"] for f in inv["flatpaks"]]
    gv_ids = [a["id"] for a in _all_flatpak_apps()]
    assert sorted(inv_ids) == sorted(gv_ids)


# ---------------------------------------------------------------------------
# M0.2.1: shared platform policy + doctor/verify classifications
# ---------------------------------------------------------------------------
def test_tool_inventory_has_platform_policy():
    pl = tool_inventory_data().get("platform")
    assert pl, "tool_inventory must declare platform policy"
    data = vars_data()
    assert pl["supported_distributions"] == data["supported_distributions"]
    assert pl["supported_releases"] == data["supported_releases"]
    assert pl["supported_architectures"] == data["supported_architectures"]


def test_versioned_routes_are_pinned_and_match():
    data = vars_data()
    expected = {"uv": data["uv_version"], "mise": data["mise_version"],
                "node": data["mise_node_version"], "arduino-cli": data["arduino_cli_version"],
                "go": data["language_runtimes"]["go"]["version"],
                "java": data["language_runtimes"]["java"]["expected_major"],
                "mvn": data["language_runtimes"]["java"]["maven_version"],
                "gradle": data["language_runtimes"]["java"]["gradle_version"],
                "dotnet": data["language_runtimes"]["dotnet"]["sdk_line"],
                "rust-toolchain": data["language_runtimes"]["rust"]["toolchain"]}
    for owner in ("kubernetes", "iac"):
        for tool in data["platform_cloud_tools"][owner]["tools"]:
            expected[tool["command"]] = tool["version"]
    expected["devcontainer"] = data["platform_cloud_tools"]["devcontainers"]["version"]
    expected["scikit-rf"] = data["engineering_tools"]["rf-design"]["scikit_rf_version"]
    expected["debugpy"] = data["analysis_tools"]["debugging"]["debugpy_version"]
    expected["markdownlint"] = data["analysis_tools"]["quality"]["markdownlint_version"]
    expected["semgrep"] = data["analysis_tools"]["security-dev"]["semgrep_version"]
    expected["m68k-amigaos-gcc"] = data["retro_development"]["amiga"]["gcc"]["gcc_version"]
    expected["syncterm"] = data["bbs_tools"]["syncterm"]["version"]
    expected["netrunner"] = data["bbs_tools"]["netrunner"]["version"].split("-")[0]
    expected["durdraw"] = data["bbs_art_tools"]["durdraw"]["version"]
    expected["butler"] = data["butler_version"]
    for owner in ("quality", "security-dev"):
        for tool in data["analysis_tools"][owner]["tools"]:
            expected[tool["command"]] = tool["version"]
    for t in tool_inventory_data()["tools"]:
        if "expected_version" in t:
            assert t["name"] in expected, f"versioned tool {t['name']} has no pin in group_vars"
            assert t["expected_version"] == expected[t["name"]], \
                f"tool_inventory pin for {t['name']} differs from group_vars"
            assert t.get("version_match"), f"versioned tool {t['name']} needs version_match"


def test_doctor_has_all_versioned_classifications():
    doctor = (ROOT / "scripts/doctor.sh").read_text(encoding="utf-8")
    for c in ["matching", "older", "newer", "unknown", "update_checked"]:
        assert c in doctor, f"doctor.sh must classify versioned tools as {c}"


def test_doctor_has_flatpak_classifications():
    doctor = (ROOT / "scripts/doctor.sh").read_text(encoding="utf-8")
    for c in ["installed_required", "installed_optional", "missing_required",
              "missing_optional", "disabled", "unavailable_on_remote",
              "unsupported_on_platform", "license_sensitive_opt_in"]:
        assert c in doctor, f"doctor.sh missing flatpak classification {c}"


def test_verify_role_has_flatpak_classifications():
    verify = (ROOT / "roles/verify/tasks/main.yml").read_text(encoding="utf-8")
    for c in ["installed_required", "installed_optional", "missing_required",
              "missing_optional", "disabled", "unavailable_on_remote",
              "unsupported_on_platform", "license_sensitive_opt_in"]:
        assert c in verify, f"verify role missing flatpak classification {c}"


def test_verify_and_doctor_share_flatpak_source():
    inv = tool_inventory_data()
    assert "flatpaks" in inv and inv["flatpaks"], "tool_inventory must carry flatpaks"
    doctor = (ROOT / "scripts/doctor.sh").read_text(encoding="utf-8")
    verify = (ROOT / "roles/verify/tasks/main.yml").read_text(encoding="utf-8")
    assert "flatpaks" in doctor and "tool_inventory['flatpaks']" in verify


def test_doctor_platform_policy_reads_inventory():
    doctor = (ROOT / "scripts/doctor.sh").read_text(encoding="utf-8")
    assert "PLATFORM" in doctor, "doctor.sh must read platform policy from the inventory"
    assert "supported_releases" in doctor


# ---------------------------------------------------------------------------
# M0.2.1: version + checksum policy
# ---------------------------------------------------------------------------
def test_version_mode_and_checksum_policy_configured():
    data = vars_data()
    assert data["external_tool_version_mode"] in ["present", "pinned", "upgrade"]
    assert data["external_tool_version_mode"] == "present", "default must be present (no reconcile)"
    assert data["checksum_policy"] in ["dev-warn", "release-warn", "strict-fail"]
    assert isinstance(data["external_checksums_required"], bool)
    assert data["external_checksums_required"] is False, "strict checksums must default off"


def test_checksum_policy_role_exists_and_is_used():
    assert (ROOT / "roles/checksum_policy/tasks/main.yml").exists()
    for role in ["mise_runtime", "toolchains", "embedded"]:
        src = (ROOT / f"roles/{role}/tasks/main.yml").read_text(encoding="utf-8")
        assert "checksum_policy" in src, f"{role} must apply the checksum policy"
        assert "cp_checksums" in src, f"{role} must consume normalized cp_checksums"
    policy = (ROOT / "roles/checksum_policy/tasks/main.yml").read_text(encoding="utf-8")
    assert "cp_enforce" in policy, "policy must compute an enforcement flag"
    assert "never invent" in policy, "policy must forbid inventing checksums"


def test_no_invented_checksums():
    data = vars_data()
    checksums = {key: data[key] for key in ["uv_checksum", "mise_checksum", "arduino_cli_checksum"]}
    checksums["rustup_init_checksum"] = data["language_runtimes"]["rust"]["installer_checksum"]
    for key, v in checksums.items():
        assert v == "" or len(v) == 64 or (":" in v and len(v.split(":")[1]) == 64), \
            f"{key} must be empty or a full sha256:hex"


def test_version_modes_guarded_in_roles():
    for role in ["mise_runtime", "toolchains", "embedded"]:
        src = (ROOT / f"roles/{role}/tasks/main.yml").read_text(encoding="utf-8")
        assert "external_tool_version_mode" in src, f"{role} must honor the version mode"


def test_present_mode_does_not_reconcile_versions():
    for role in ["mise_runtime", "toolchains", "embedded"]:
        src = (ROOT / f"roles/{role}/tasks/main.yml").read_text(encoding="utf-8")
        assert "in ['pinned', 'upgrade']" in src, \
            f"{role} must only reconcile on version mismatch in pinned/upgrade mode"


# ---------------------------------------------------------------------------
# M0.2.1: unsupported platform policy
# ---------------------------------------------------------------------------
def test_base_role_fails_on_unsupported_release():
    base = (ROOT / "roles/base/tasks/main.yml").read_text(encoding="utf-8")
    assert "allow_unsupported_release" in base, "base must guard unsupported releases"
    assert "Assert supported release" in base
    assert "Warn prominently" in base


def test_allow_unsupported_vars_are_false_by_default():
    data = vars_data()
    assert data["allow_unsupported_arch"] is False
    assert data["allow_unsupported_release"] is False


# ---------------------------------------------------------------------------
# M0.2.1: package availability audit
# ---------------------------------------------------------------------------
def test_raw_apt_only_in_classified_layers():
    # Shared mechanism + documented exceptions: docker (official repo, not in
    # the Ubuntu archive) and ai (local DEB artifact). base may only refresh
    # the apt cache; every actual install goes through apt_mgmt.
    allowed_roles = {"apt_mgmt", "docker", "ai", "base"}
    offenders = []
    for role_dir in (ROOT / "roles").iterdir():
        task = role_dir / "tasks" / "main.yml"
        if not task.exists():
            continue
        text = task.read_text(encoding="utf-8")
        if "ansible.builtin.apt" in text or "ansible.builtin.apt_repository" in text:
            if role_dir.name not in allowed_roles:
                offenders.append(role_dir.name)
    assert not offenders, f"raw apt usage outside classified roles: {offenders}"
    # base role may only refresh the apt cache through its task; real installs
    # go through apt_mgmt
    base = (ROOT / "roles/base/tasks/main.yml").read_text(encoding="utf-8")
    assert "include_role" in base and "apt_mgmt" in base


def test_every_package_role_uses_apt_mgmt():
    for role in ["base", "developer", "graphics", "audio", "video", "content_creator",
                 "retro", "embedded", "documentation", "networking", "gamedev", "pixelart"]:
        src = (ROOT / f"roles/{role}/tasks/main.yml").read_text(encoding="utf-8")
        assert "apt_mgmt" in src, f"{role} must route packages through apt_mgmt"


# ---------------------------------------------------------------------------
# M0.2.1: preflight + release-readiness
# ---------------------------------------------------------------------------
def test_preflight_and_release_readiness_exist_and_parse():
    for script in ["preflight.sh", "release-readiness.sh"]:
        path = ROOT / "scripts" / script
        assert path.exists(), f"missing scripts/{script}"
        assert path.stat().st_mode & 0o111, f"scripts/{script} must be executable"
        result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
        assert result.returncode == 0, f"{script}: {result.stderr}"


def test_preflight_is_non_destructive():
    preflight = (ROOT / "scripts/preflight.sh").read_text(encoding="utf-8")
    assert "--syntax-check" in preflight
    assert "profile_plan.yml" in preflight
    # preflight must never run a provisioning playbook
    for forbidden in ["playbooks/workstation.yml", "playbooks/profile.yml",
                      "playbooks/verify.yml", " ansible-playbook apply"]:
        assert forbidden not in preflight, f"preflight must not run {forbidden}"


def test_preflight_checks_external_policy():
    preflight = (ROOT / "scripts/preflight.sh").read_text(encoding="utf-8")
    assert "checksum_policy" in preflight
    assert "github.com" in preflight


def test_release_readiness_does_not_gate_on_disabled_aseprite_or_ldtk():
    rr = (ROOT / "scripts/release-readiness.sh").read_text(encoding="utf-8")
    assert "disabled_commercial" in rr
    assert "informational" in rr.lower() or "not a gate" in rr.lower()
    result = subprocess.run(["bash", "-n", str(ROOT / "scripts/release-readiness.sh")],
                            capture_output=True, text=True)
    assert result.returncode == 0


def test_release_readiness_json_is_valid():
    script = ROOT / "scripts/release-readiness.sh"
    result = subprocess.run(["bash", str(script), "--json"], capture_output=True, text=True)
    payload = json.loads(result.stdout)
    for key in ["platform", "required_missing", "optional_missing", "disabled_commercial",
                "checksum_policy", "version_drift", "ci", "compose", "git",
                "local_artifacts_missing", "requires_new_login", "auth_pending",
                "release_ready", "blockers"]:
        assert key in payload, f"release-readiness JSON missing {key}"
    assert result.returncode == (0 if payload["release_ready"] else 1), (
        f"exit code {result.returncode} must reflect release_ready={payload['release_ready']}"
    )


def test_makefile_has_preflight_and_release_readiness_targets():
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "preflight:" in makefile
    assert "release-readiness:" in makefile
    assert "scripts/preflight.sh" in makefile
    assert "scripts/release-readiness.sh" in makefile


# ---------------------------------------------------------------------------
# M0.2.1: CI / status visibility
# ---------------------------------------------------------------------------
def test_ci_has_named_job_and_playbook_coverage():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "name: Static validation" in ci, "CI job must be named"
    for pb in ["workstation.yml", "profile.yml", "profile_plan.yml", "verify.yml"]:
        assert pb in ci, f"CI must cover {pb}"
    assert "Newline-at-EOF" in ci, "CI must include a newline-at-EOF check"
    assert "preflight.sh" in ci


def test_readme_has_ci_badge():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "actions/workflows/ci.yml/badge.svg" in readme, "README must show the CI badge"


def test_all_text_files_end_with_single_newline():
    bad = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or ".git" in p.parts or ".pytest_cache" in p.parts or ".venv" in p.parts or p.suffix in {".pyc", ".pyo", ".retry"}:
            continue
        try:
            b = p.read_bytes()
        except (OSError, UnicodeDecodeError):
            continue
        if b and not b.endswith(b"\n"):
            bad.append(f"{p}: no trailing newline")
        elif b.endswith(b"\n\n"):
            bad.append(f"{p}: trailing blank lines")
    assert not bad, "files must end with exactly one newline: " + "; ".join(bad[:5])


# ---------------------------------------------------------------------------
# M0.2.2: LibreOffice (office profile) + identity model + profile-scoped verify
# ---------------------------------------------------------------------------
def test_office_profile_in_map_selectable_and_identity_first():
    data = vars_data()
    assert "office" in data["profile_roles"]
    assert data["profile_roles"]["office"][0] == "identity"
    assert data["profile_roles"]["office"][-1] == "office"
    assert "profile_roles" in data["selectable_profiles"], "selectable_profiles must derive from profile_roles"


def test_office_package_lists_are_typed_and_unique():
    data = vars_data()
    req = data["office_packages"]
    opt = data["office_packages_optional"]
    assert req and isinstance(req, list), "office_packages must be a non-empty list"
    assert isinstance(opt, list), "office_packages_optional must be a list"
    assert all(isinstance(x, str) for x in req + opt)
    all_pkgs = req + opt
    assert len(all_pkgs) == len(set(all_pkgs)), "office package lists must not duplicate an entry"


def test_base_does_not_depend_on_office():
    base = (ROOT / "roles/base/tasks/main.yml").read_text(encoding="utf-8")
    base_pkgs = " ".join(vars_data()["base_packages"])
    assert "office" not in base and "libreoffice" not in base
    assert "libreoffice" not in base_pkgs


def test_office_role_uses_official_ubuntu_archive_only():
    office = (ROOT / "roles/office/tasks/main.yml").read_text(encoding="utf-8")
    assert "apt_mgmt" in office, "office must reuse the shared apt mechanism"
    assert "pm_required" in office and "pm_optional" in office
    assert "office_packages" in office
    for forbidden in ("ppa", "apt_repository", "apt_repository_url", "get_url"):
        assert forbidden not in office, f"office must not add a third-party source ({forbidden})"


def test_tool_inventory_has_libreoffice_scoped_to_office():
    inv = tool_inventory_data()
    lo = next(t for t in inv["tools"] if t["name"] == "libreoffice")
    assert lo["category"] == "required"
    assert "office" in lo.get("profiles", [])
    assert lo["command"], "libreoffice must have a verification command"
    known_profiles = set(vars_data()["profile_roles"].keys())
    for t in inv["tools"]:
        if t.get("profiles"):
            assert t["category"] in {"required", "optional"}
            for p in t["profiles"]:
                assert p in known_profiles, f"{t['name']} references unknown profile {p}"


def test_doctor_supports_profile_scoping():
    doctor = (ROOT / "scripts/doctor.sh").read_text(encoding="utf-8")
    for token in ("--profile", "resolve_scopes", "profile_in_scope", "not_in_scope", "profiles.yml"):
        assert token in doctor, f"doctor.sh missing {token}"


def test_doctor_profile_flag_emits_valid_scoped_json():
    first = subprocess.run(
        ["bash", str(ROOT / "scripts/doctor.sh"), "--json", "--profile", "office"],
        capture_output=True, text=True)
    payload = json.loads(first.stdout)
    assert "office" in payload["policy"]["profile_scope"], payload["policy"]["profile_scope"]
    assert payload["summary"]["missing_required"] >= 0


def test_verify_role_is_profile_scoped():
    verify = (ROOT / "roles/verify/tasks/main.yml").read_text(encoding="utf-8")
    for token in ("verify_expected_profiles", "verify_scope_profiles", "verify_not_in_scope",
                  "verify_selected_profiles", "verify_profiled_flags", "legacy_profile_state_file"):
        assert token in verify, f"verify role missing {token}"
    assert "select('in', item.profiles | default([]))" in verify, "verify must test profile membership with `in`"


def test_profile_state_role_exists_and_is_wired():
    ps = (ROOT / "roles/profile_state/tasks/main.yml").read_text(encoding="utf-8")
    for token in ("workstation_arch.py", "state", "0600", "module_state_targets"):
        assert token in ps, f"profile_state missing {token}"
    wp = (ROOT / "playbooks/workstation.yml").read_text(encoding="utf-8")
    pp = (ROOT / "playbooks/profile.yml").read_text(encoding="utf-8")
    assert "profile_state" in wp and "profile_state_targets" in wp
    assert "profile_state" in pp and "profile_state_targets" in pp


def test_identity_fallback_model_configured():
    data = vars_data()
    assert data["workstation_user_override"] == ""
    assert "workstation_provisional_user" in data
    assert data["workstation_user"] == ""
    assert data["workstation_home"] == ""
    role = (ROOT / "roles/identity/tasks/main.yml").read_text(encoding="utf-8")
    assert "workstation_provisional_user" in role
    assert "workstation_user_override" in role


def test_no_functional_home_literal_in_code():
    code = code_text("roles", "playbooks", "scripts")
    assert '"/home/' not in code, "/home/ must never be hardcoded as a functional path"
    assert "home-entry" not in code


def test_makefile_has_verify_profile_target():
    m = (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "verify-profile:" in m
    assert "PROFILE" in m
    assert "verify_scope_profiles" in m or "PROFILE=" in m


def test_preflight_and_integration_cover_office():
    pre = (ROOT / "scripts/preflight.sh").read_text(encoding="utf-8")
    it = (ROOT / "scripts/integration-test.sh").read_text(encoding="utf-8")
    assert "office" in pre and "managed packages" in it
    assert "profile_roles" in it or "profiles" in it


def test_release_readiness_parses_ci_job_and_reports_checksum_policy():
    rr = (ROOT / "scripts/release-readiness.sh").read_text(encoding="utf-8")
    assert "static-validation:" in rr
    assert "external_checksums_required" in rr
    assert "strict-fail" in rr
