#!/usr/bin/env python3
"""Deterministic, non-mutating M1.10 consistency and provenance report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

from external_integrity import validate_ledger

ROOT = Path(__file__).resolve().parents[1]


def load(relative: str) -> dict:
    return yaml.safe_load((ROOT / relative).read_text(encoding="utf-8"))


def report() -> dict:
    architecture = load("config/architecture.yml")
    platform = load("config/platform.yml")
    inventory = load("scripts/tool_inventory.yml")
    ledger = load("config/external_artifacts.yml")
    ledger_errors = validate_ledger(ledger)
    modules = architecture["modules"]
    profiles = architecture["profiles"]
    artifacts = sorted(ledger["artifacts"], key=lambda item: item["name"])
    counts = {status: 0 for status in ledger["checksum_statuses"]}
    for artifact in artifacts:
        counts[artifact["checksum_status"]] += 1
    strict_blockers = sorted({
        artifact["name"] for artifact in artifacts
        if artifact["enabled"] and artifact["required"]
        and (artifact["strict_source_release"] != "ready" or artifact["name"] in ledger_errors)
    })
    implemented = sorted(name for name, cfg in modules.items() if cfg["status"] == "implemented")
    role_backed = sorted(name for name in implemented if modules[name].get("roles"))
    composed = sorted(name for name in implemented if not modules[name].get("roles"))
    tool_names = [tool["name"] for tool in inventory["tools"]]
    duplicate_tools = sorted({name for name in tool_names if tool_names.count(name) > 1})
    return {
        "schema_version": 1,
        "architecture": {
            "implemented_modules": implemented,
            "implemented_profiles": sorted(name for name, cfg in profiles.items() if cfg["status"] == "implemented"),
            "role_backed_modules": role_backed,
            "intentionally_composed_modules": composed,
            "duplicate_tool_names": duplicate_tools,
        },
        "platform": {
            "supported_releases": sorted(platform["platforms"]),
            "package_classification": platform["package_audit"]["classification"],
            "unavailable": platform["package_audit"]["unavailable"],
            "renamed": platform["package_audit"]["renamed"],
        },
        "external_artifacts": {
            "counts": counts,
            "strict_required_blockers": strict_blockers,
            "ledger_errors": ledger_errors,
            "records": artifacts,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true", help="fail when required strict checksum blockers remain")
    args = parser.parse_args()
    payload = report()
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 1 if args.strict and payload["external_artifacts"]["strict_required_blockers"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
