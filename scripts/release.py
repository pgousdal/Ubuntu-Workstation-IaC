#!/usr/bin/env python3
"""Controlled, configuration-driven release staging and publishing."""

from __future__ import annotations

import argparse
import datetime as dt
import ftplib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from aminet import AminetError, parse_readme, validate_pair

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config/release_projects.yml"
SECRET_NAMES = {".env", ".netrc", "id_rsa", "id_ed25519", "credentials", "secrets.yml"}
FORBIDDEN_PARTS = {".git", ".hg", ".svn", "__pycache__", "node_modules", ".cache"}
PROPRIETARY_PATTERNS = ("kickstart", "workbench", "amigaos-rom", ".rom")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
VERSION_RE = re.compile(r"^[0-9]+(?:\.[0-9]+){1,3}(?:[-+][0-9A-Za-z.-]+)?$")
ITCH_RE = re.compile(r"^[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9-]*$")
CHANNEL_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SECRET_KEYS = {"token", "password", "secret", "api_key", "gh_token", "butler_api_key"}


class ReleaseError(RuntimeError):
    pass


def load_config(path: Path) -> dict[str, Any]:
    # JSON is a strict YAML subset and avoids modifying system Python.
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ReleaseError(f"invalid release configuration: {exc}") from exc
    if data.get("schema_version") != 1 or not isinstance(data.get("release_projects"), list):
        raise ReleaseError("release config requires schema_version 1 and release_projects list")
    return data


def project_by_id(data: dict[str, Any], project_id: str) -> dict[str, Any]:
    if not ID_RE.fullmatch(project_id):
        raise ReleaseError("invalid project ID")
    matches = [p for p in data["release_projects"] if p.get("id") == project_id]
    if len(matches) != 1:
        raise ReleaseError(f"project must exist exactly once: {project_id}")
    project = matches[0]
    def reject_secret_keys(value: Any) -> None:
        if isinstance(value, dict):
            for key, child in value.items():
                if str(key).lower() in SECRET_KEYS:
                    raise ReleaseError(f"credential field is forbidden in release config: {key}")
                reject_secret_keys(child)
        elif isinstance(value, list):
            for child in value:
                reject_secret_keys(child)
    reject_secret_keys(project)
    if not project.get("enabled", False):
        raise ReleaseError(f"project is disabled: {project_id}")
    return project


def contained(root: Path, candidate: Path) -> Path:
    root_resolved = root.resolve()
    candidate_resolved = candidate.resolve(strict=False)
    if candidate_resolved != root_resolved and root_resolved not in candidate_resolved.parents:
        raise ReleaseError(f"path escapes configured root: {candidate}")
    return candidate_resolved


def version_for(project: dict[str, Any], override: str | None) -> str:
    source = project.get("version", {})
    kind = source.get("source")
    if override:
        if kind != "override":
            raise ReleaseError("VERSION override is not enabled for this project")
        version = override
    elif kind == "file":
        path = contained(ROOT, ROOT / source.get("path", ""))
        version = path.read_text(encoding="utf-8").strip()
    elif kind == "git_tag":
        result = run(["git", "describe", "--tags", "--exact-match"], capture=True)
        prefix = source.get("prefix", "v")
        if not result.startswith(prefix):
            raise ReleaseError("Git tag does not use configured prefix")
        version = result[len(prefix):]
    elif kind == "explicit":
        version = str(source.get("value", ""))
    else:
        raise ReleaseError("version.source must be file, git_tag, explicit, or override")
    if not VERSION_RE.fullmatch(version):
        raise ReleaseError(f"invalid canonical version: {version!r}")
    return version


def source_commit() -> str:
    try:
        return run(["git", "rev-parse", "HEAD"], capture=True)
    except ReleaseError:
        return "unknown"


def run(argv: list[str], *, capture: bool = False, env: dict[str, str] | None = None) -> str:
    try:
        result = subprocess.run(argv, check=True, text=True,
                                stdout=subprocess.PIPE if capture else None,
                                stderr=subprocess.PIPE if capture else None, env=env)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ReleaseError(f"command failed: {argv[0]}") from exc
    return result.stdout.strip() if capture else ""


def staging_dir(project: dict[str, Any], version: str) -> Path:
    root = contained(ROOT, ROOT / project["staging_root"])
    if root == ROOT:
        raise ReleaseError("staging_root may not be the repository root")
    return contained(root, root / project["id"] / version)


def safe_files(root: Path) -> list[Path]:
    if not root.is_dir():
        raise ReleaseError(f"source directory missing: {root}")
    result: list[Path] = []
    for path in sorted(root.rglob("*"), key=lambda p: p.as_posix()):
        rel = path.relative_to(root)
        lower_parts = {part.lower() for part in rel.parts}
        if lower_parts & FORBIDDEN_PARTS:
            continue
        if path.is_symlink():
            contained(root, path)
            raise ReleaseError(f"staging symlinks are forbidden: {rel}")
        if path.is_dir():
            continue
        lower = path.name.lower()
        if lower in SECRET_NAMES or lower.endswith((".key", ".pem", ".p12")):
            raise ReleaseError(f"secret-like path rejected: {rel}")
        if any(token in rel.as_posix().lower() for token in PROPRIETARY_PATTERNS):
            raise ReleaseError(f"restricted retro artifact rejected: {rel}")
        result.append(path)
    return result


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def stage(project: dict[str, Any], version: str) -> Path:
    destination = staging_dir(project, version)
    targets = project.get("targets", {})
    expected = {"release-manifest.json", "SHA256SUMS"}
    for target_name in ("github", "aminet"):
        target = targets.get(target_name, {})
        if target.get("enabled", False):
            expected.update(f"{target_name}/{Path(item).name}" for item in target.get("assets", []))
    itchio = targets.get("itchio", {})
    if itchio.get("enabled", False):
        for channel, cfg in itchio.get("channels", {}).items():
            source = contained(ROOT, ROOT / cfg["source"])
            expected.update(f"itchio/{channel}/{path.relative_to(source).as_posix()}" for path in safe_files(source))
    if destination.exists():
        extras = [path.relative_to(destination).as_posix() for path in safe_files(destination)
                  if path.relative_to(destination).as_posix() not in expected]
        if extras:
            raise ReleaseError("dirty staging contains unconfigured files: " + ", ".join(extras))
    destination.mkdir(parents=True, exist_ok=True)
    for target_name in ("github", "aminet", "itchio"):
        target = targets.get(target_name, {})
        if not target.get("enabled", False):
            continue
        if target_name == "itchio":
            for channel, channel_cfg in sorted(target.get("channels", {}).items()):
                copy_tree(ROOT / channel_cfg["source"], destination / "itchio" / channel)
        else:
            target_dir = destination / target_name
            target_dir.mkdir(parents=True, exist_ok=True)
            for item in target.get("assets", []):
                src = contained(ROOT, ROOT / item)
                if not src.is_file() or src.is_symlink():
                    raise ReleaseError(f"asset must be a regular file: {item}")
                copy_file_checked(src, target_dir / src.name)
    write_metadata(destination, project, version)
    return destination


def copy_tree(source: Path, destination: Path) -> None:
    source = contained(ROOT, source)
    files = safe_files(source)
    destination.mkdir(parents=True, exist_ok=True)
    for path in files:
        copy_file_checked(path, destination / path.relative_to(source))


def copy_file_checked(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination, follow_symlinks=False)


def write_metadata(destination: Path, project: dict[str, Any], version: str) -> None:
    artifacts = []
    for path in safe_files(destination):
        if path.name in {"release-manifest.json", "SHA256SUMS"}:
            continue
        artifacts.append({"path": path.relative_to(destination).as_posix(),
                          "size": path.stat().st_size, "sha256": digest(path)})
    sums = "".join(f"{item['sha256']}  {item['path']}\n" for item in artifacts)
    (destination / "SHA256SUMS").write_text(sums, encoding="ascii", newline="\n")
    manifest = {"schema_version": 1, "project": project["id"], "version": version,
                "source_commit": source_commit(),
                "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "artifacts": artifacts,
                "targets": {name: {"enabled": bool(cfg.get("enabled", False))}
                            for name, cfg in sorted(project.get("targets", {}).items())}}
    atomic_json(destination / "release-manifest.json", manifest)


def validate_config(project: dict[str, Any], version: str) -> None:
    if not ID_RE.fullmatch(project["id"]):
        raise ReleaseError("invalid project ID")
    staging_dir(project, version)
    source_root = contained(ROOT, ROOT / project.get("source_root", ""))
    if source_root == ROOT or not source_root.is_dir():
        raise ReleaseError("source_root must be an existing contained project directory")
    targets = project.get("targets", {})
    if not targets or not any(v.get("enabled") for v in targets.values()):
        raise ReleaseError("at least one release target must be enabled")
    unknown = set(targets) - {"github", "aminet", "itchio"}
    if unknown:
        raise ReleaseError("unsupported publishing targets: " + ", ".join(sorted(unknown)))
    github = targets.get("github", {})
    if github.get("enabled"):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", github.get("repository", "")):
            raise ReleaseError("invalid GitHub repository")
        tag = github.get("tag_prefix", "v") + version
        if github.get("tag", tag) != tag:
            raise ReleaseError("GitHub tag must map to the canonical version")
        if github.get("create_tag", False):
            raise ReleaseError("automatic Git tag creation is disabled in M1.9")
    aminet = targets.get("aminet", {})
    if aminet.get("enabled"):
        if not aminet.get("uploader") or "@" not in aminet["uploader"]:
            raise ReleaseError("Aminet uploader email is required")
        if not aminet.get("assets") or len(aminet["assets"]) != 2:
            raise ReleaseError("Aminet needs exactly an archive/readme asset pair")
        allowed_types = {line.strip() for line in (ROOT / "config/aminet_types.txt").read_text().splitlines()
                         if line.strip() and not line.startswith("#")}
        if aminet.get("type") not in allowed_types:
            raise ReleaseError("Aminet Type is not in config/aminet_types.txt")
    itchio = targets.get("itchio", {})
    if itchio.get("enabled"):
        if not ITCH_RE.fullmatch(itchio.get("target", "")):
            raise ReleaseError("invalid itch.io target")
        if not itchio.get("project_page_exists", False):
            raise ReleaseError("itch.io project page must already exist")
        for channel in itchio.get("channels", {}):
            if not CHANNEL_RE.fullmatch(channel):
                raise ReleaseError(f"invalid itch.io channel: {channel}")


def validate_staging(project: dict[str, Any], version: str, target_filter: str | None = None) -> Path:
    validate_config(project, version)
    destination = staging_dir(project, version)
    manifest_path = destination / "release-manifest.json"
    if not manifest_path.is_file():
        raise ReleaseError("staging is absent; run release-stage first")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("project") != project["id"] or manifest.get("version") != version:
        raise ReleaseError("manifest project/version mismatch")
    for artifact in manifest.get("artifacts", []):
        path = contained(destination, destination / artifact["path"])
        if digest(path) != artifact["sha256"]:
            raise ReleaseError(f"artifact checksum mismatch: {artifact['path']}")
    targets = project["targets"]
    if (not target_filter or target_filter == "aminet") and targets.get("aminet", {}).get("enabled"):
        cfg = targets["aminet"]
        archive = destination / "aminet" / Path(cfg["assets"][0]).name
        readme = destination / "aminet" / Path(cfg["assets"][1]).name
        metadata = validate_pair(archive, readme)
        if metadata["Version"] != version:
            raise ReleaseError("Aminet Version differs from canonical version")
        for key, field in (("Type", "type"), ("Architecture", "architecture")):
            if metadata[key] != cfg[field]:
                raise ReleaseError(f"Aminet {key} differs from configuration")
        inspect_lha(archive)
    if (not target_filter or target_filter == "itchio") and targets.get("itchio", {}).get("enabled"):
        for channel, cfg in sorted(targets["itchio"].get("channels", {}).items()):
            root = destination / "itchio" / channel
            safe_files(root)
            entrypoint = cfg.get("entrypoint")
            if entrypoint and not contained(root, root / entrypoint).is_file():
                raise ReleaseError(f"missing entrypoint for {channel}: {entrypoint}")
            if cfg.get("html5", False) and not (root / "index.html").is_file():
                raise ReleaseError(f"HTML5 channel {channel} requires index.html")
    return destination


def inspect_lha(path: Path) -> None:
    if path.suffix.lower() != ".lha":
        return
    if shutil.which("lha") is None:
        raise ReleaseError("lha is required to inspect .lha archives")
    listing = run(["lha", "l", str(path)], capture=True).lower()
    if any(token in listing for token in PROPRIETARY_PATTERNS) or any(line.lstrip().startswith("/") for line in listing.splitlines()):
        raise ReleaseError("LhA contains forbidden proprietary or absolute paths")


def plan(project: dict[str, Any], version: str, target_filter: str | None = None) -> None:
    validate_config(project, version)
    commit = source_commit()
    print(f"PROJECT={project['id']}\nVERSION={version}\nSOURCE_COMMIT={commit}")
    for name in ("github", "aminet", "itchio"):
        if target_filter and name != target_filter:
            continue
        cfg = project["targets"].get(name, {})
        print(f"\n{name.upper()}:")
        if not cfg.get("enabled"):
            print("  disabled")
            continue
        print("  enabled")
        if name == "github":
            print(f"  repository={cfg['repository']}\n  tag={cfg.get('tag_prefix', 'v')}{version}")
            print(f"  title={cfg.get('title', project['id'] + ' ' + version)}")
            print(f"  draft={str(bool(cfg.get('draft'))).lower()}\n  prerelease={str(bool(cfg.get('prerelease'))).lower()}")
            print(f"  notes={cfg.get('notes_file') or ('github-generated' if cfg.get('generate_notes') else 'none')}")
            print("  assets=" + ",".join(sorted(Path(item).name for item in cfg.get("assets", []))))
        elif name == "aminet":
            print(f"  archive={Path(cfg['assets'][0]).name}\n  readme={Path(cfg['assets'][1]).name}")
            print(f"  type={cfg['type']}\n  architecture={cfg['architecture']}\n  mode={cfg.get('mode', 'new upload')}")
            print("  remote=main.aminet.net/new")
        else:
            print(f"  target={cfg['target']}\n  channels={','.join(sorted(cfg['channels']))}\n  userversion={version}")


def record(project: dict[str, Any], version: str, target: str, detail: str, tool_version: str) -> None:
    root = Path(os.environ.get("RELEASE_RECORD_ROOT", Path.home() / ".local/state/ubuntu-workstation-iac/releases"))
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    manifest = json.loads((staging_dir(project, version) / "release-manifest.json").read_text())
    payload = {"schema_version": 1, "project": project["id"], "version": version,
               "target": target, "detail": detail, "source_commit": manifest["source_commit"],
               "artifact_hashes": {a["path"]: a["sha256"] for a in manifest["artifacts"]},
               "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
               "tool_version": tool_version, "result": "success"}
    atomic_json(root / f"{project['id']}-{version}-{target}-{detail.replace('/', '_')}.json", payload)


def atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def publish_github(project: dict[str, Any], version: str) -> None:
    destination = validate_staging(project, version, "github")
    cfg = project["targets"]["github"]
    tag = cfg.get("tag_prefix", "v") + version
    # Existing releases fail. Existing tags are required because create_tag is false.
    check = subprocess.run(["gh", "release", "view", tag, "--repo", cfg["repository"]],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if check.returncode == 0:
        raise ReleaseError("GitHub release already exists; refusing overwrite")
    run(["git", "rev-parse", "--verify", f"refs/tags/{tag}"], capture=True)
    assets = [str(p) for p in sorted((destination / "github").iterdir()) if p.is_file()]
    assets.append(str(destination / "SHA256SUMS"))
    argv = ["gh", "release", "create", tag, "--repo", cfg["repository"], "--title", cfg.get("title", f"{project['id']} {version}")]
    if cfg.get("notes_file"):
        argv += ["--notes-file", str(contained(ROOT, ROOT / cfg["notes_file"]))]
    elif cfg.get("generate_notes"):
        argv.append("--generate-notes")
    if cfg.get("draft"): argv.append("--draft")
    if cfg.get("prerelease"): argv.append("--prerelease")
    run(argv + assets)
    record(project, version, "github", "release", run(["gh", "--version"], capture=True).splitlines()[0])


def publish_aminet(project: dict[str, Any], version: str) -> None:
    destination = validate_staging(project, version, "aminet")
    cfg = project["targets"]["aminet"]
    files = [destination / "aminet" / Path(item).name for item in cfg["assets"]]
    ftp = ftplib.FTP("main.aminet.net", timeout=30)
    try:
        ftp.login("anonymous", cfg["uploader"])
        ftp.cwd("/new")
        for path in files:
            with path.open("rb") as handle:
                ftp.storbinary(f"STOR {path.name}", handle)
    finally:
        try: ftp.quit()
        except Exception: ftp.close()
    record(project, version, "aminet", cfg.get("mode", "new-upload"), "python-ftplib")


def publish_itchio(project: dict[str, Any], version: str, channel: str) -> None:
    destination = validate_staging(project, version, "itchio")
    cfg = project["targets"]["itchio"]
    if channel not in cfg["channels"]:
        raise ReleaseError(f"unconfigured itch.io channel: {channel}")
    run(["butler", "push", str(destination / "itchio" / channel),
         f"{cfg['target']}:{channel}", "--userversion", version])
    record(project, version, "itchio", channel, run(["butler", "version"], capture=True).splitlines()[0])


def list_records(project_id: str) -> None:
    root = Path(os.environ.get("RELEASE_RECORD_ROOT", Path.home() / ".local/state/ubuntu-workstation-iac/releases"))
    for path in sorted(root.glob(f"{project_id}-*.json")) if root.exists() else []:
        print(path)


def generate_sbom(project: dict[str, Any], version: str, output_format: str) -> None:
    destination = validate_staging(project, version)
    source = contained(ROOT, ROOT / project["source_root"])
    suffix = "spdx.json" if output_format == "spdx-json" else "cyclonedx.json"
    output = destination / f"{project['id']}-{version}.{suffix}"
    run(["syft", "scan", f"dir:{source}", "-o", f"{output_format}={output}"])
    write_metadata(destination, project, version)
    print(output)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--project", required=True)
    parser.add_argument("--version")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("plan", "stage", "validate", "records"):
        item = sub.add_parser(command)
        item.add_argument("--target", choices=("github", "aminet", "itchio"))
    sbom = sub.add_parser("sbom")
    sbom.add_argument("--format", choices=("spdx-json", "cyclonedx-json"), required=True)
    publish = sub.add_parser("publish")
    publish.add_argument("--target", required=True, choices=("github", "aminet", "itchio"))
    publish.add_argument("--channel")
    publish.add_argument("--approve", required=True, choices=("yes",))
    args = parser.parse_args()
    try:
        data = load_config(args.config)
        project = project_by_id(data, args.project)
        version = version_for(project, args.version)
        if args.command == "plan": plan(project, version, args.target)
        elif args.command == "stage": print(stage(project, version))
        elif args.command == "validate":
            validate_staging(project, version, args.target)
            print("structurally_ready")
        elif args.command == "records": list_records(project["id"])
        elif args.command == "sbom": generate_sbom(project, version, args.format)
        elif args.target == "github": publish_github(project, version)
        elif args.target == "aminet": publish_aminet(project, version)
        elif args.target == "itchio":
            if not args.channel: raise ReleaseError("--channel is required")
            publish_itchio(project, version, args.channel)
    except (ReleaseError, AminetError, OSError, KeyError, ValueError) as exc:
        print(f"release error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
