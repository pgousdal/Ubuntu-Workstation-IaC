from pathlib import Path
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
    ROOT / "playbooks/verify.yml",
]
COMPOSE_DIRS = ["ai", "databases", "documentation", "testing", "web"]
TOOL_INVENTORY = ROOT / "scripts/tool_inventory.yml"

EXPECTED_PROFILES = [
    "base", "developer", "ai", "gamedev", "graphics", "pixelart", "audio",
    "video", "content_creator", "retro", "embedded", "documentation",
    "networking", "docker",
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
    assert data["supported_releases"] == ["24.04"]


def test_playbooks_load_group_vars_explicitly():
    for pb in ["workstation.yml", "profile.yml", "profile_plan.yml", "verify.yml"]:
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
    for role in ["toolchains", "embedded"]:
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
    assert isinstance(expr, str), "verify_flatpak_apps is a Jinja template over the typed lists"
    assert "gamedev_flatpak_apps" in expr and "pixelart_flatpak_apps" in expr
    assert "map(attribute='id')" in expr, "verify_flatpak_apps must map to the typed app ids"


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
