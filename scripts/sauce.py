#!/usr/bin/env python3
"""Bounded, read-only SAUCE00 metadata inspector."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

RECORD_SIZE = 128
MAX_FILE_SIZE = 64 * 1024 * 1024


class SauceError(ValueError):
    pass


def _text(value: bytes) -> str:
    return value.decode("cp437", errors="strict").rstrip(" \x00\r\n")


def read_record(path: Path) -> dict[str, object] | None:
    size = path.stat().st_size
    if size > MAX_FILE_SIZE:
        raise SauceError(f"file exceeds bounded parser limit ({MAX_FILE_SIZE} bytes)")
    if size < RECORD_SIZE:
        return None
    with path.open("rb") as stream:
        stream.seek(-RECORD_SIZE, 2)
        record = stream.read(RECORD_SIZE)
    if record[:7] != b"SAUCE00":
        return None
    if len(record) != RECORD_SIZE:
        raise SauceError("truncated SAUCE record")
    return {
        "id": "SAUCE",
        "version": "00",
        "title": _text(record[7:42]),
        "author": _text(record[42:62]),
        "group": _text(record[62:82]),
        "date": record[82:90].decode("ascii", errors="strict"),
        "file_size": int.from_bytes(record[90:94], "little"),
        "data_type": record[94],
        "file_type": record[95],
        "tinfo1": int.from_bytes(record[96:98], "little"),
        "tinfo2": int.from_bytes(record[98:100], "little"),
        "tinfo3": int.from_bytes(record[100:102], "little"),
        "tinfo4": int.from_bytes(record[102:104], "little"),
        "comments": record[104],
        "flags": record[105],
        "tinfos": _text(record[106:128]),
    }


def validate(path: Path) -> dict[str, object]:
    record = read_record(path)
    if record is None:
        raise SauceError("SAUCE00 record absent")
    if record["date"] and (len(record["date"]) != 8 or not str(record["date"]).isdigit()):
        raise SauceError("invalid SAUCE date; expected YYYYMMDD")
    payload_size = path.stat().st_size - RECORD_SIZE
    declared = int(record["file_size"])
    if declared > payload_size:
        raise SauceError("declared file size exceeds bytes before SAUCE record")
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("info", "validate"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result = validate(args.file) if args.operation == "validate" else read_record(args.file)
        if result is None:
            raise SauceError("SAUCE00 record absent")
    except (OSError, UnicodeError, SauceError) as exc:
        if args.json:
            print(json.dumps({"valid": False, "error": str(exc)}, sort_keys=True))
        else:
            print(f"ERROR: {exc}")
        return 1
    output = {"valid": True, **result}
    print(json.dumps(output, sort_keys=True) if args.json else "\n".join(f"{k}={output[k]}" for k in sorted(output)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
