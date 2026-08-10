#!/usr/bin/env python3
"""Deterministic, dependency-free C64 asset conversion helpers."""
import argparse
from pathlib import Path

def screen_codes(text: str) -> bytes:
    out = bytearray()
    for char in text.upper():
        code = ord(char)
        if 64 <= code <= 95:
            out.append(code - 64)
        elif 32 <= code <= 63:
            out.append(code)
        else:
            raise ValueError(f"unsupported character: {char!r}")
    return bytes(out)

def sprite(lines: list[str]) -> bytes:
    if len(lines) != 21 or any(len(line) != 24 or set(line) - {".", "#"} for line in lines):
        raise ValueError("sprite input must contain 21 lines of 24 '.'/'#' pixels")
    return bytes(int(line.replace(".", "0").replace("#", "1")[i:i+8], 2)
                 for line in lines for i in range(0, 24, 8)) + b"\0"

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("screen", "sprite"))
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = screen_codes(args.source.read_text().rstrip("\n")) if args.mode == "screen" else sprite(args.source.read_text().splitlines())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)

if __name__ == "__main__":
    main()
