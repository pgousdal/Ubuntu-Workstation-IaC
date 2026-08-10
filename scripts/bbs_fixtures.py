#!/usr/bin/env python3
"""Regenerate the small original binary M1.7 fixtures deterministically."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "examples" / "bbs"


def sauce_record(payload_size: int) -> bytes:
    def field(value: str, size: int, encoding: str = "cp437") -> bytes:
        return value.encode(encoding).ljust(size, b" ")

    return b"".join(
        (
            b"SAUCE00",
            field("Metadata fixture", 35),
            field("IaC contributors", 20),
            field("CC0 test data", 20),
            b"20260811",
            payload_size.to_bytes(4, "little"),
            bytes((1, 1)),
            (80).to_bytes(2, "little"),
            (25).to_bytes(2, "little"),
            b"\0\0\0\0",
            bytes((0, 0)),
            field("IBM VGA", 21) + b"\n",
        )
    )


def main() -> None:
    boxes = "┌────────┐\r\n│▓▒░ █▄▀│\r\n└────────┘\r\n".encode("cp437")
    (ROOT / "ansi/cp437-boxes.ans").write_bytes(boxes)
    payload = b"\x1b[1;33mOriginal SAUCE metadata fixture\x1b[0m\r\n"
    (ROOT / "sauce/metadata-example.ans").write_bytes(payload + sauce_record(len(payload)))


if __name__ == "__main__":
    main()
