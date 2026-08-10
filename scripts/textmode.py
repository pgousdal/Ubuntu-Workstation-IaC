#!/usr/bin/env python3
"""Non-destructive CP437/UTF-8 conversion and lightweight ANSI validation."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    from scripts.sauce import RECORD_SIZE, read_record
except ModuleNotFoundError:  # direct `python3 scripts/textmode.py` execution
    from sauce import RECORD_SIZE, read_record

CSI = re.compile(rb"\x1b\[[0-?]*[ -/]*[@-~]")


def convert(data: bytes, source: str, target: str, errors: str) -> bytes:
    return data.decode(source, errors=errors).encode(target, errors=errors)


def ansi_info(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    sauce = read_record(path)
    if sauce is not None:
        data = data[:-RECORD_SIZE]
    stripped = CSI.sub(b"", data)
    if b"\x1b" in stripped:
        raise ValueError("incomplete or unsupported escape sequence")
    lines = stripped.replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n")
    for line in lines:
        line.decode("cp437", errors="strict")
    return {"bytes": len(data), "lines": len(lines), "max_width": max(map(len, lines), default=0), "sauce": sauce is not None}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    for name in ("cp437-to-utf8", "utf8-to-cp437"):
        command = sub.add_parser(name)
        command.add_argument("file", type=Path)
        command.add_argument("--output", type=Path)
        command.add_argument("--errors", choices=("strict", "replace"), default="strict")
    check = sub.add_parser("ansi-info")
    check.add_argument("file", type=Path)
    check.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.operation == "ansi-info":
            info = ansi_info(args.file)
            print(json.dumps(info, sort_keys=True) if args.json else "\n".join(f"{k}={info[k]}" for k in sorted(info)))
            return 0
        source, target = (("cp437", "utf-8") if args.operation == "cp437-to-utf8" else ("utf-8", "cp437"))
        output = convert(args.file.read_bytes(), source, target, args.errors)
        if args.output:
            if args.output.resolve() == args.file.resolve():
                raise ValueError("refusing to overwrite the source file")
            args.output.write_bytes(output)
        else:
            sys.stdout.buffer.write(output)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
