#!/usr/bin/env python3
"""Allowlist-only export of repository-managed workstation state."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import subprocess
import tarfile
import tempfile

SCHEMA = 1
PREFIX = "home/"
ALLOWLIST = (
    ("applied-state", ".local/state/ubuntu-workstation-iac/state.yml", "state", True),
    ("legacy-state", ".local/state/ubuntu-workstation-iac/profiles.yml", "state", False),
    ("managed-shell", ".config/ubuntu-workstation-iac/shell.sh", "configuration", False),
)
FORBIDDEN = (".ssh", ".gnupg", ".aws", ".azure", ".config/gcloud", ".kube", ".docker", "VirtualBox VMs", "Downloads")

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def safe_relative(value: str) -> PurePosixPath:
    p = PurePosixPath(value)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError(f"unsafe logical path: {value}")
    if any(value == f or value.startswith(f + "/") for f in FORBIDDEN):
        raise ValueError(f"forbidden backup path: {value}")
    return p

def git_commit(repo: Path) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                              text=True, capture_output=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None

def state_export(home: Path, repo: Path) -> dict:
    state_path = home / ".local/state/ubuntu-workstation-iac/state.yml"
    profiles: list[str] = []
    modules: list[str] = []
    state_schema = None
    if state_path.is_file() and not state_path.is_symlink():
        try:
            import yaml
            state = yaml.safe_load(state_path.read_text()) or {}
            state_schema = state.get("schema_version")
            profiles = sorted(set(state.get("profiles", [])))
            modules = sorted(set(state.get("modules", [])))
        except (ImportError, OSError, ValueError):
            pass
    return {"schema_version": 1, "created_by": "ubuntu-workstation-iac",
            "state_schema_version": state_schema, "profiles": profiles, "modules": modules,
            "platform": {"system": platform.system(), "machine": platform.machine()},
            "repository_commit": git_commit(repo)}

def plan(home: Path) -> dict:
    entries = []
    root = home.resolve()
    for logical, rel, classification, required in ALLOWLIST:
        safe_relative(rel)
        source = home / rel
        if source.is_symlink():
            raise ValueError(f"symlink entries are forbidden: ~/{rel}")
        exists = source.is_file()
        safe = False
        size = None
        sha = None
        if exists:
            resolved = source.resolve()
            if root not in resolved.parents:
                raise ValueError(f"entry escapes home: ~/{rel}")
            safe = True
            data = source.read_bytes()
            size, sha = len(data), digest(data)
        entries.append({"logical_name": logical, "source": f"~/{rel}", "archive_path": PREFIX + rel,
                        "classification": classification, "required": required, "exists": exists,
                        "safe": safe, "size": size, "sha256": sha})
    return {"schema_version": SCHEMA, "created_by": "ubuntu-workstation-iac", "entries": entries}

def canonical(value: dict) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()

def add_bytes(tar: tarfile.TarFile, name: str, data: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size, info.mode, info.mtime, info.uid, info.gid = len(data), 0o600, 0, 0, 0
    info.uname = info.gname = ""
    tar.addfile(info, io.BytesIO(data))

def create(home: Path, repo: Path, dest: Path) -> dict:
    if dest.exists():
        raise FileExistsError(f"destination already exists: {dest}")
    sidecar = dest.with_suffix(dest.suffix + ".sha256")
    if sidecar.exists():
        raise FileExistsError(f"checksum destination already exists: {sidecar}")
    manifest = plan(home)
    missing = [e["logical_name"] for e in manifest["entries"] if e["required"] and not e["exists"]]
    if missing:
        raise FileNotFoundError("required managed state missing: " + ", ".join(missing))
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".workstation-backup-", suffix=".tar.gz", dir=dest.parent)
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        with tmp.open("wb") as raw:
            import gzip
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
                with tarfile.open(fileobj=gz, mode="w") as tar:
                    add_bytes(tar, "manifest.json", canonical(manifest))
                    add_bytes(tar, "state-export.json", canonical(state_export(home, repo)))
                    for entry in sorted((e for e in manifest["entries"] if e["exists"]), key=lambda x: x["archive_path"]):
                        add_bytes(tar, entry["archive_path"], (home / entry["source"][2:]).read_bytes())
        os.replace(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)
    sidecar_tmp = sidecar.with_name("." + sidecar.name + ".tmp")
    sidecar_tmp.write_text(f"{digest(dest.read_bytes())}  {dest.name}\n")
    os.replace(sidecar_tmp, sidecar)
    return {"archive": str(dest), "sha256": digest(dest.read_bytes()), "manifest": manifest}

def verify(archive: Path) -> dict:
    if not archive.is_file(): raise FileNotFoundError(archive)
    sidecar = archive.with_suffix(archive.suffix + ".sha256")
    if not sidecar.is_file() or sidecar.read_text().split()[0] != digest(archive.read_bytes()):
        raise ValueError("archive checksum mismatch or sidecar missing")
    with tarfile.open(archive, "r:gz") as tar:
        members = tar.getmembers()
        names = [m.name for m in members]
        if len(names) != len(set(names)) or any(m.isdir() or m.issym() or m.islnk() or safe_relative(m.name) is None for m in members):
            raise ValueError("unsafe archive member")
        manifest = json.load(tar.extractfile("manifest.json"))
        if manifest.get("schema_version") != SCHEMA: raise ValueError("unsupported manifest schema")
        expected = {"manifest.json", "state-export.json"} | {e["archive_path"] for e in manifest["entries"] if e["exists"]}
        if set(names) != expected: raise ValueError("unexpected or missing archive entries")
        for entry in manifest["entries"]:
            safe_relative(entry["archive_path"])
            if entry["exists"] and digest(tar.extractfile(entry["archive_path"]).read()) != entry["sha256"]:
                raise ValueError(f"entry checksum mismatch: {entry['logical_name']}")
    return {"valid": True, "schema_version": SCHEMA, "entries": sorted(names), "sha256": digest(archive.read_bytes())}

def restore_plan(archive: Path, home: Path) -> dict:
    verified = verify(archive)
    with tarfile.open(archive, "r:gz") as tar:
        manifest = json.load(tar.extractfile("manifest.json"))
    changes = []
    for entry in manifest["entries"]:
        if not entry["exists"]: continue
        rel = entry["archive_path"][len(PREFIX):]
        safe_relative(rel)
        target = home / rel
        changes.append({"logical_name": entry["logical_name"], "destination": f"~/{rel}",
                        "action": "conflict" if target.exists() else "create", "would_overwrite": target.exists()})
    return {"dry_run": True, "archive_valid": verified["valid"], "changes": changes,
            "conflicts": sum(c["would_overwrite"] for c in changes)}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("plan")
    export = sub.add_parser("state-export"); export.add_argument("--output", type=Path)
    backup = sub.add_parser("backup"); backup.add_argument("--dest", required=True, type=Path)
    check = sub.add_parser("verify"); check.add_argument("--backup", required=True, type=Path)
    restore = sub.add_parser("restore-plan"); restore.add_argument("--backup", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "plan": result = plan(args.home)
    elif args.command == "state-export":
        result = state_export(args.home, args.repo)
        if args.output:
            if args.output.exists(): raise FileExistsError(args.output)
            args.output.write_bytes(canonical(result)); return 0
    elif args.command == "backup": result = create(args.home, args.repo, args.dest)
    elif args.command == "verify": result = verify(args.backup)
    else: result = restore_plan(args.backup, args.home)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0

if __name__ == "__main__":
    try: raise SystemExit(main())
    except (OSError, ValueError, KeyError, tarfile.TarError) as exc:
        print(f"workstation-backup: {exc}", file=os.sys.stderr); raise SystemExit(2)
