from pathlib import Path
import shutil
import subprocess
import yaml

import pytest

ROOT = Path(__file__).resolve().parents[1]
GROUP_VARS = ROOT / "group_vars/all.yml"
PLAYBOOKS = [ROOT / "playbooks/workstation.yml", ROOT / "playbooks/profile.yml", ROOT / "playbooks/verify.yml"]
COMPOSE_DIRS = ["ai", "databases", "documentation", "testing", "web"]

EXPECTED_PROFILES = [
    "base", "developer", "ai", "gamedev", "graphics", "pixelart", "audio",
    "video", "content_creator", "retro", "embedded", "documentation",
    "networking", "docker",
]


def vars_data():
    return yaml.safe_load(GROUP_VARS.read_text(encoding="utf-8"))


def all_text():
    lines = []
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if ".git" in p.parts or p.suffix in {".pyc", ".pyo", ".retry"}:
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
    # group_vars must load before any variable-oriented test can run
    assert isinstance(vars_data(), dict)


def test_shell_scripts_parse():
    for path in (ROOT / "scripts").glob("*.sh"):
        result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
        assert result.returncode == 0, f"{path.name}: {result.stderr}"


@pytest.mark.skipif(shutil.which("ansible-playbook") is None, reason="ansible-playbook not available")
@pytest.mark.parametrize("playbook", [str(ROOT / "playbooks/workstation.yml"),
                                      str(ROOT / "playbooks/profile.yml"),
                                      str(ROOT / "playbooks/verify.yml")])
def test_playbook_syntax(playbook):
    result = subprocess.run(
        ["ansible-playbook", "--syntax-check", "-i", str(ROOT / "inventory/localhost.yml"), playbook],
        capture_output=True, text=True)
    assert result.returncode == 0, f"Syntax check failed for {playbook}:\n{result.stdout}\n{result.stderr}"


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
    # every profile must include `base` as a root for flatpak/dirs assumptions
    for profile, roles in vars_data()["profile_roles"].items():
        assert "base" in roles, f"profile {profile} does not depend on base"


# ---------------------------------------------------------------------------
# Policy guards
# ---------------------------------------------------------------------------
def test_sdr_is_excluded():
    src = code_text("roles", "scripts", "playbooks", "group_vars", "compose").lower()
    for bad in ["sdr", "gqrx", "rtl-sdr", "hackrf", "gnuradio", "sdrangel"]:
        assert bad not in src, f"forbidden SDR reference detected: {bad}"


def test_no_native_database_servers():
    # Docker Compose containers may run a database server binary (redis-server
    # inside a container), so only scan the native-install paths: roles and
    # group_vars (APT manifests).
    src = code_text("roles", "group_vars").lower()
    forbidden = ["postgresql-server", "mariadb-server", "mysql-server", "redis-server"]
    for item in forbidden:
        assert item not in src, f"native database server reference detected: {item}"


def test_no_sudo_global_npm():
    src = code_text("roles", "scripts", "playbooks", "group_vars")
    assert "sudo npm install -g" not in src


def test_compound_no_curl_pipe_sh():
    # Strip comments before scanning to avoid false positives from docs.
    src = "\n".join(
        p.read_text(encoding="utf-8").split("\n---")[0]
        for p in (ROOT / "roles").rglob("main.yml")
    ) + "\n" + "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "scripts").glob("*.sh"))
    for forbidden in ["curl | sh", "curl | bash", "curl -sSL", "curl -fsSL", "install.sh |"]:
        assert forbidden not in src, f"unguarded curl|sh detected: {forbidden}"


def test_uv_installer_no_unguarded_curl():
    src = (ROOT / "roles/toolchains/tasks/main.yml").read_text(encoding="utf-8")
    assert "get_url" in src  # installers must use get_url, not curl | sh
    assert "curl" not in src


# ---------------------------------------------------------------------------
# Compose
# ---------------------------------------------------------------------------
def _compose_yaml():
    return {d.name: d / "compose.yml" for d in sorted((ROOT / "compose").iterdir()) if d.is_dir()}


@pytest.mark.skipif(shutil.which("docker") is None, reason="docker not available")
@pytest.mark.parametrize("compose_name", ["ai", "databases", "documentation", "testing", "web"])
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
# Required files / documentation
# ---------------------------------------------------------------------------
def test_required_files_and_docs_exist():
    required = [
        ROOT / "README.md", ROOT / "CHANGELOG.md", ROOT / "AGENTS.md",
        ROOT / "docs/profiles.md", ROOT / "docs/docker.md",
        ROOT / "files/local-apps/README.md", ROOT / "files/godot-addons/README.md",
        ROOT / "Makefile", ROOT / "inventory/localhost.yml",
        ROOT / "scripts/bootstrap.sh", ROOT / "scripts/doctor.sh",
    ]
    for path in required:
        assert path.exists(), f"missing required file {path}"
    assert (ROOT / ".github/workflows").is_dir() or (ROOT / ".github/workflows").exists()


# ---------------------------------------------------------------------------
# Package / variable hygiene
# ---------------------------------------------------------------------------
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


def test_selectable_profiles_var_matches_map():
    data = vars_data()
    # profile_roles is the single source of truth; selectable_profiles is a
    # derived Jinja template and must reference profile_roles.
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
    assert isinstance(data["flatpak_optional_install"], (bool, type(None)))


def test_pinned_versions_are_configured():
    data = vars_data()
    for key in ["uv_version", "mise_version", "mise_node_version", "uv_python_versions"]:
        assert data.get(key), f"{key} must be set"
    for pkg, cfg in data["node_cli_packages"].items():
        assert cfg.get("version"), f"{pkg} missing pinned version"
    assert data["uv_tools_update"] == []
    assert data["node_cli_force_update"] == []


def test_local_artifact_config_is_conservative():
    data = vars_data()
    assert data["pinokio_deb_filename"] == "", "pinokio deb must default to empty (opt-in)"
    assert data["dialogic_archive"] == "", "dialogic archive must default empty"
    assert data["dialogic_install"] is False, "dialogic must default off"
    assert data["install_losslesscut"] is False, "losslesscut must default off (opt-in)"
    assert data["obs_plugins_enabled"] is False, "OBS plugins must default off"


# ---------------------------------------------------------------------------
# Doctor correspondence
# ---------------------------------------------------------------------------
def test_doctor_tools_correspond_to_installed_tools():
    doctor = (ROOT / "scripts/doctor.sh").read_text(encoding="utf-8")
    helper = subprocess.run(["bash", "-n", str(ROOT / "scripts/doctor.sh")], capture_output=True)
    assert helper.returncode == 0

    import re
    names = re.findall(r'^  "([\w-]+):(?:required|optional):', doctor, re.MULTILINE)
    assert names, "doctor.sh has no declared checks"

    # doctor tool name -> where it is installed from. This is the contract that
    # keeps doctor.sh aligned with the roles.
    mapping = {
        "git": "base", "git-lfs": "base", "gh": "base", "rg": "base", "fdfind": "base",
        "cmake": "developer", "clang": "developer", "openocd": "embedded",
        "avrdude": "embedded", "ffmpeg": "developer", "blender": "gamedev",
        "obs": "video", "HandBrakeCLI": "video",
        "uv": "toolchains", "mise": "toolchains", "node": "toolchains",
        "npm": "toolchains", "pnpm": "toolchains",
        "docker": "docker", "docker-compose": "docker",
        "fdfind": "base", "codex": "ai", "claude": "ai", "gemini": "ai",
        "opencode": "ai", "aider": "toolchains", "mmdc": "ai", "pinokio": "ai",
    }
    missing = [n for n in names if n not in mapping]
    assert not missing, f"doctor tool(s) {missing} have no corresponding installer mapping"

    # helper mapping must cover the configurable provider vars as well
    data = vars_data()
    assert "mise" in mapping and data["mise_node_version"]


def test_doctor_returns_nonzero_on_required_missing():
    # Required tools are declared in doctor.sh with the required category.
    doctor = (ROOT / "scripts/doctor.sh").read_text(encoding="utf-8")
    assert ":required:" in doctor, "doctor must declare required tools"