#!/usr/bin/env python3
"""Validate and query the deterministic Ubuntu support/package policy."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load():
    return (yaml.safe_load((ROOT / "group_vars/all.yml").read_text()),
            yaml.safe_load((ROOT / "config/platform.yml").read_text()))


def managed_packages(gv):
    return {p for key, values in gv.items()
            if isinstance(values, list) and ("packages" in key or key.endswith("_apt_packages"))
            for p in values if isinstance(p, str)}


def classify(distribution, release, architecture, allow_release=False, allow_arch=False):
    gv, _ = load()
    if distribution not in gv["supported_distributions"] or release not in gv["supported_releases"]:
        return "best_effort_override" if allow_release else "unsupported_release"
    if architecture not in gv["supported_architectures"]:
        return "best_effort_override" if allow_arch else "unsupported_architecture"
    override = gv["apt_package_overrides"][release]
    return "supported_with_package_override" if any(override.values()) else "supported"


def validate():
    gv, platform = load()
    releases = set(gv["supported_releases"])
    if releases != set(platform["platforms"]):
        raise ValueError("supported release matrix differs from config/platform.yml")
    if releases != set(gv["apt_package_overrides"]):
        raise ValueError("every supported release needs exactly one package override entry")
    audited = {p for values in platform["package_audit"]["components"].values() for p in values}
    managed = managed_packages(gv)
    if audited != managed:
        raise ValueError(f"package audit mismatch: missing={sorted(managed-audited)} extra={sorted(audited-managed)}")
    for release, override in gv["apt_package_overrides"].items():
        if set(override) != {"remove", "replace"}:
            raise ValueError(f"invalid override keys for {release}")
        refs = set(override["remove"]) | set(override["replace"])
        unknown = refs - managed
        if unknown:
            raise ValueError(f"override for {release} references unknown packages: {sorted(unknown)}")
    if set(gv["required_ubuntu_components"]) != set(platform["package_audit"]["components"]):
        raise ValueError("required Ubuntu components differ from the package audit")
    docker = gv["external_apt_repositories"]["docker"]
    if releases != set(docker["releases"]):
        raise ValueError("Docker repository lacks a supported-release declaration")
    return {"supported_releases": sorted(releases), "managed_packages": len(managed),
            "components": gv["required_ubuntu_components"], "external_repositories": ["docker"]}


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    c = sub.add_parser("classify")
    c.add_argument("distribution"); c.add_argument("release"); c.add_argument("architecture")
    c.add_argument("--allow-release", action="store_true"); c.add_argument("--allow-arch", action="store_true")
    args = parser.parse_args()
    try:
        result = validate() if args.command == "validate" else {
            "distribution": args.distribution, "release": args.release,
            "architecture": args.architecture,
            "status": classify(args.distribution, args.release, args.architecture,
                               args.allow_release, args.allow_arch)}
    except (KeyError, TypeError, ValueError) as exc:
        print(f"platform policy error: {exc}", file=sys.stderr); return 1
    print(json.dumps(result, sort_keys=True)); return 0


if __name__ == "__main__":
    raise SystemExit(main())
