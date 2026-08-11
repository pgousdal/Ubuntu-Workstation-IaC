import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import aminet  # noqa: E402
import release  # noqa: E402


def test_architecture_and_inventory_are_owned():
    arch = yaml.safe_load((ROOT / "config/architecture.yml").read_text())
    module = arch["modules"]["release-engineering"]
    assert module["status"] == "implemented"
    assert module["modules"] == ["core"]
    assert module["roles"] == ["release_engineering"]
    inventory = yaml.safe_load((ROOT / "scripts/tool_inventory.yml").read_text())
    names = {item["name"] for item in inventory["tools"] if "release-engineering" in item.get("modules", [])}
    assert {"release-helper", "aminet-readme", "lha-release", "butler"} <= names


def test_example_plans_are_deterministic_and_share_version():
    argv = [sys.executable, "scripts/release.py", "--project", "amiga", "plan"]
    first = subprocess.run(argv, cwd=ROOT, text=True, capture_output=True, check=True).stdout
    second = subprocess.run(argv, cwd=ROOT, text=True, capture_output=True, check=True).stdout
    assert first == second
    assert "VERSION=1.2.0" in first and "tag=v1.2.0" in first
    assert "archive=example.lha" in first and "architecture=m68k-amigaos" in first


def test_aminet_readme_and_filename_rules(tmp_path):
    readme = ROOT / "examples/release/amiga/example.readme"
    metadata, body = aminet.parse_readme(readme)
    assert metadata["Version"] == "1.2.0" and metadata["Type"] == "game/misc"
    assert "proprietary" in body
    for bad in ("x" * 27 + ".lha", "bad name.lha", "disk.dms", "../bad.lha"):
        with pytest.raises(aminet.AminetError):
            aminet.validate_filename(bad)
    crlf = tmp_path / "bad.readme"
    crlf.write_bytes(readme.read_bytes().replace(b"\n", b"\r\n"))
    with pytest.raises(aminet.AminetError, match="LF"):
        aminet.parse_readme(crlf)


def test_aminet_archive_is_original_and_readable(tmp_path):
    archive = tmp_path / "example.lha"
    aminet.generate_archive(ROOT / "examples/release/amiga/src/example.txt", archive)
    result = subprocess.run(["lha", "l", str(archive)], text=True, capture_output=True)
    if result.returncode == 0:
        assert "example.txt" in result.stdout
    assert aminet.validate_pair(archive, ROOT / "examples/release/amiga/example.readme")["Architecture"] == "m68k-amigaos"


def test_containment_symlink_and_secret_rejection(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    (root / "ok.txt").write_text("ok")
    (root / "link").symlink_to(tmp_path / "outside")
    with pytest.raises(release.ReleaseError, match="symlink|escapes"):
        release.safe_files(root)
    (root / "link").unlink()
    (root / ".env").write_text("TOKEN=fake")
    with pytest.raises(release.ReleaseError, match="secret"):
        release.safe_files(root)
    with pytest.raises(release.ReleaseError, match="escapes"):
        release.contained(root, root / ".." / "outside")


def test_itch_syntax_and_html5_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(release, "ROOT", tmp_path)
    (tmp_path / "VERSION").write_text("1.2.0")
    source = tmp_path / "web"
    source.mkdir()
    (source / "asset.js").write_text("safe")
    project = {"id": "game", "enabled": True, "version": {"source": "file", "path": "VERSION"},
               "source_root": "web",
               "staging_root": "dist/releases", "targets": {
                   "github": {"enabled": False}, "aminet": {"enabled": False},
                   "itchio": {"enabled": True, "target": "fake/game", "project_page_exists": True,
                              "channels": {"html5": {"source": "web", "html5": True}}}}}
    version = release.version_for(project, None)
    release.stage(project, version)
    with pytest.raises(release.ReleaseError, match="index.html"):
        release.validate_staging(project, version, "itchio")
    project["targets"]["itchio"]["target"] = "Invalid Target"
    with pytest.raises(release.ReleaseError, match="target"):
        release.validate_config(project, version)


def test_butler_command_is_exact_and_record_only_after_success(tmp_path, monkeypatch):
    project = json.loads((ROOT / "config/release_projects.yml").read_text())["release_projects"][2]
    version = "1.2.0"
    monkeypatch.setenv("RELEASE_RECORD_ROOT", str(tmp_path / "records"))
    with mock.patch.object(release, "validate_staging", return_value=tmp_path / "stage"), \
         mock.patch.object(release, "run", side_effect=release.ReleaseError("push failed")) as runner:
        with pytest.raises(release.ReleaseError):
            release.publish_itchio(project, version, "linux-amd64")
        assert runner.call_args.args[0][-2:] == ["--userversion", version]
    assert not (tmp_path / "records").exists()


def test_github_publish_requires_tag_and_never_forces_or_overwrites(tmp_path, monkeypatch):
    project = json.loads((ROOT / "config/release_projects.yml").read_text())["release_projects"][0]
    staged = tmp_path / "stage"
    (staged / "github").mkdir(parents=True)
    (staged / "github/example-tool.txt").write_text("safe")
    (staged / "SHA256SUMS").write_text("hash  example-tool.txt\n")
    monkeypatch.setattr(release, "validate_staging", mock.Mock(return_value=staged))
    monkeypatch.setattr(release.subprocess, "run", mock.Mock(return_value=mock.Mock(returncode=1)))
    monkeypatch.setattr(release, "record", mock.Mock())
    calls = []
    def fake_run(argv, **kwargs):
        calls.append(argv)
        return "gh version 2" if argv[:2] == ["gh", "--version"] else "tag-object"
    monkeypatch.setattr(release, "run", fake_run)
    release.publish_github(project, "1.2.0")
    create = next(argv for argv in calls if argv[:3] == ["gh", "release", "create"])
    assert create[:7] == ["gh", "release", "create", "v1.2.0", "--repo", "example/example-tool", "--title"]
    assert "--force" not in create and "--target" not in create
    assert ["git", "rev-parse", "--verify", "refs/tags/v1.2.0"] in calls

    monkeypatch.setattr(release.subprocess, "run", mock.Mock(return_value=mock.Mock(returncode=0)))
    with pytest.raises(release.ReleaseError, match="already exists"):
        release.publish_github(project, "1.2.0")


def test_mock_ftp_uses_no_password_command_line_and_records_after_pair(tmp_path, monkeypatch):
    project = json.loads((ROOT / "config/release_projects.yml").read_text())["release_projects"][1]
    staged = tmp_path / "stage"
    (staged / "aminet").mkdir(parents=True)
    for name in ("example.lha", "example.readme"):
        (staged / "aminet" / name).write_bytes(b"fixture")
    ftp = mock.Mock()
    monkeypatch.setattr(release.ftplib, "FTP", mock.Mock(return_value=ftp))
    monkeypatch.setattr(release, "validate_staging", mock.Mock(return_value=staged))
    monkeypatch.setattr(release, "record", mock.Mock())
    release.publish_aminet(project, "1.2.0")
    ftp.login.assert_called_once_with("anonymous", "uploader@example.invalid")
    ftp.cwd.assert_called_once_with("/new")
    assert [call.args[0] for call in ftp.storbinary.call_args_list] == ["STOR example.lha", "STOR example.readme"]
    release.record.assert_called_once()


def test_no_implicit_release_target_or_real_publish_in_ci():
    makefile = (ROOT / "Makefile").read_text()
    assert "\nrelease:\n" not in makefile
    workflows = "\n".join(p.read_text() for p in (ROOT / ".github/workflows").glob("*.yml"))
    assert "release-aminet-publish" not in workflows
    assert "release-itch-publish" not in workflows
    assert "release-github-publish" not in workflows


def test_publication_record_schema_excludes_credentials(tmp_path, monkeypatch):
    monkeypatch.setattr(release, "ROOT", tmp_path)
    monkeypatch.setenv("RELEASE_RECORD_ROOT", str(tmp_path / "records"))
    project = {"id": "demo", "staging_root": "dist/releases"}
    stage = tmp_path / "dist/releases/demo/1.2.0"
    stage.mkdir(parents=True)
    (stage / "release-manifest.json").write_text(json.dumps({"source_commit": "abc", "artifacts": []}))
    release.record(project, "1.2.0", "github", "release", "gh 1")
    payload = next((tmp_path / "records").glob("*.json")).read_text()
    assert "password" not in payload.lower() and "token" not in payload.lower()
    assert json.loads(payload)["result"] == "success"
