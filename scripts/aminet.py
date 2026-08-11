#!/usr/bin/env python3
"""Generate and validate Aminet readme metadata without network access."""

from __future__ import annotations

import argparse
import json
import re
import struct
from pathlib import Path

FIELDS = ("Short", "Uploader", "Author", "Type", "Version", "Architecture")
OPTIONAL_FIELDS = ("Requires", "Replaces", "Distribution")
ARCHITECTURES = {
    "m68k-amigaos", "ppc-amigaos", "ppc-morphos", "i386-aros", "generic"
}
FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")
TYPE_RE = re.compile(r"^[a-z0-9][a-z0-9+_-]*/[a-z0-9][a-z0-9+_-]*$")


class AminetError(ValueError):
    pass


def validate_filename(name: str, *, readme: bool = False) -> None:
    if len(name) > 30:
        raise AminetError(f"filename exceeds 30 characters: {name}")
    if not FILENAME_RE.fullmatch(name) or "/" in name or "\\" in name:
        raise AminetError(f"invalid Aminet filename: {name}")
    suffix = Path(name).suffix.lower()
    allowed = {".readme"} if readme else {".lha", ".zip", ".run", ".adf", ".adz"}
    if suffix not in allowed:
        raise AminetError(f"unsupported Aminet suffix: {suffix or '<none>'}")
    if suffix == ".dms":
        raise AminetError("DMS images are not accepted")


def parse_readme(path: Path) -> tuple[dict[str, str], str]:
    raw = path.read_bytes()
    if b"\r" in raw:
        raise AminetError("readme must use LF line endings")
    text = raw.decode("utf-8")
    lines = text.splitlines()
    if any(len(line) > 78 for line in lines):
        raise AminetError("readme contains a line longer than 78 characters")
    try:
        boundary = lines.index("")
    except ValueError as exc:
        raise AminetError("readme needs a blank line before its body") from exc
    metadata: dict[str, str] = {}
    for line in lines[:boundary]:
        match = re.fullmatch(r"([A-Za-z]+):[ \t]+(.+)", line)
        if not match:
            raise AminetError(f"invalid header line: {line!r}")
        key, value = match.groups()
        if key not in FIELDS + OPTIONAL_FIELDS:
            raise AminetError(f"unknown readme field: {key}")
        if key in metadata:
            raise AminetError(f"duplicate readme field: {key}")
        metadata[key] = value.strip()
    missing = [key for key in FIELDS if not metadata.get(key)]
    if missing:
        raise AminetError("missing required fields: " + ", ".join(missing))
    if metadata["Architecture"] not in ARCHITECTURES:
        raise AminetError(f"unsupported Architecture: {metadata['Architecture']}")
    if not TYPE_RE.fullmatch(metadata["Type"]):
        raise AminetError("Type must be an explicit Aminet category path")
    return metadata, "\n".join(lines[boundary + 1 :]).rstrip() + "\n"


def validate_pair(archive: Path, readme: Path) -> dict[str, str]:
    validate_filename(archive.name)
    validate_filename(readme.name, readme=True)
    if archive.stem != readme.stem:
        raise AminetError("archive and readme basenames must match exactly")
    metadata, _ = parse_readme(readme)
    return metadata


def generate(args: argparse.Namespace) -> None:
    values = {
        "Short": args.short, "Uploader": args.uploader, "Author": args.author,
        "Type": args.type, "Version": args.version,
        "Architecture": args.architecture,
    }
    for key, value in (("Requires", args.requires), ("Replaces", args.replaces),
                       ("Distribution", args.distribution)):
        if value:
            values[key] = value
    lines = [f"{key}: {values[key]}" for key in FIELDS + OPTIONAL_FIELDS if key in values]
    lines.extend(("", args.body.rstrip(), ""))
    output = Path(args.output)
    validate_filename(output.name, readme=True)
    output.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    parse_readme(output)


def crc16(data: bytes) -> int:
    value = 0
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ (0xA001 if value & 1 else 0)
    return value


def generate_archive(source: Path, output: Path) -> None:
    """Create a minimal level-0 stored LhA fixture without system Python packages."""
    data = source.read_bytes()
    name = source.name.encode("ascii")
    if len(name) > 200 or b"/" in name or b"\\" in name:
        raise AminetError("archive member must be a short basename")
    header_data = (b"-lh0-" + struct.pack("<II", len(data), len(data)) +
                   struct.pack("<I", 0) + b"\x20\x00" + bytes([len(name)]) +
                   name + struct.pack("<H", crc16(data)))
    header = bytes([len(header_data), sum(header_data) & 0xFF]) + header_data
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(header + data + b"\x00")


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate")
    validate.add_argument("readme", type=Path)
    validate.add_argument("--archive", type=Path)
    inspect = sub.add_parser("inspect")
    inspect.add_argument("readme", type=Path)
    generate_parser = sub.add_parser("generate")
    for option in ("short", "uploader", "author", "type", "version", "architecture", "body", "output"):
        generate_parser.add_argument(f"--{option}", required=True)
    for option in ("requires", "replaces", "distribution"):
        generate_parser.add_argument(f"--{option}", default="")
    archive = sub.add_parser("archive")
    archive.add_argument("--source", type=Path, required=True)
    archive.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "generate":
            generate(args)
        elif args.command == "archive":
            generate_archive(args.source, args.output)
        else:
            metadata, _ = parse_readme(args.readme)
            validate_filename(args.readme.name, readme=True)
            if args.command == "validate" and args.archive:
                metadata = validate_pair(args.archive, args.readme)
            print(json.dumps(metadata, sort_keys=True))
    except (AminetError, OSError, UnicodeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
