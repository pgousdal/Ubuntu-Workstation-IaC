#!/usr/bin/env python3
"""Offline ledger validation and optional read-only upstream metadata checks."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SHA256 = re.compile(r"^sha256:([0-9a-f]{64})$")
REVISION = re.compile(r"^[0-9a-f]{40}$")
M1101_ARTIFACTS = {"actionlint", "cosign", "gitleaks", "grype", "hadolint", "k9s",
                   "kubectl", "kubectx-kubens", "mise", "opentofu", "rustup-init",
                   "syft", "terraform-docs", "tflint", "trivy", "uv"}


def load_ledger() -> dict:
    return yaml.safe_load((ROOT / "config/external_artifacts.yml").read_text(encoding="utf-8"))


def parse_checksum_manifest(text: str, artifact: str) -> str:
    matches = []
    for line in text.splitlines():
        match = re.match(r"^([0-9a-fA-F]{64})\s+(?:\*)?(.+?)\s*$", line)
        if match and match.group(2).removeprefix("./") == artifact:
            matches.append(match.group(1).lower())
    if len(matches) != 1:
        raise ValueError(f"expected exactly one checksum for {artifact}, found {len(matches)}")
    return matches[0]


def validate_record(record: dict, methods: set[str]) -> list[str]:
    errors = []
    required = {"name", "owner", "version", "source_type", "source", "artifact",
                "architectures", "url", "integrity_method", "integrity",
                "authoritative_source", "checksum_status", "required", "enabled",
                "strict_source_release", "license"}
    missing = sorted(required - record.keys())
    if missing:
        return [f"missing fields: {', '.join(missing)}"]
    method = record["integrity_method"]
    if method not in methods:
        errors.append(f"unknown integrity method {method!r}")
    if record["required"] and record["enabled"]:
        if record["strict_source_release"] != "ready":
            errors.append("required enabled artifact is not strict-ready")
        if method in {"sha256", "signed-checksum"}:
            if not SHA256.fullmatch(record["integrity"]):
                errors.append("binary integrity is not sha256:<64 lowercase hex>")
            if not record["authoritative_source"]:
                errors.append("binary integrity has no authoritative source")
            if method == "signed-checksum":
                if not record.get("signature"):
                    errors.append("signed checksum has no signature metadata")
                if not SHA256.fullmatch(record.get("metadata_integrity", "")):
                    errors.append("signed checksum manifest lacks authenticated metadata digest")
        elif method == "immutable-source-build":
            revision = record.get("immutable_revision", "")
            if not REVISION.fullmatch(revision) or record["integrity"] != f"git:{revision}":
                errors.append("source provenance is not an exact 40-hex revision")
        elif method == "signed-apt-repository":
            for field in ("repository", "repository_key", "repository_key_fingerprint"):
                if not record.get(field):
                    errors.append(f"signed repository is missing {field}")
    joined = " ".join(str(record.get(k, "")) for k in ("version", "url", "immutable_revision"))
    if re.search(r"(?:refs/heads/(?:main|master)|/(?:HEAD|latest)(?:/|$))", joined, re.I):
        errors.append("moving version or branch selector")
    return errors


def validate_ledger(ledger: dict) -> dict[str, list[str]]:
    methods = set(ledger["integrity_methods"])
    names = [record["name"] for record in ledger["artifacts"]]
    errors: dict[str, list[str]] = {}
    if len(names) != len(set(names)):
        errors["ledger"] = ["duplicate artifact name"]
    for record in ledger["artifacts"]:
        record_errors = validate_record(record, methods)
        if record_errors:
            errors[record["name"]] = record_errors
    return errors


def fetch_text(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "ubuntu-workstation-iac-integrity-audit/1"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read(2_000_000).decode("utf-8")


def verify_live(record: dict) -> dict:
    method = record["integrity_method"]
    text = fetch_text(record["authoritative_source"])
    if method in {"sha256", "signed-checksum"}:
        configured = SHA256.fullmatch(record["integrity"]).group(1)
        if re.fullmatch(r"[0-9a-fA-F]{64}(?:\s+\*?\.?/?[^\s]+)?\s*", text):
            upstream = text.split()[0].lower()
        else:
            upstream = parse_checksum_manifest(text, record["artifact"])
        if upstream != configured:
            raise ValueError(f"configured checksum differs from official metadata for {record['artifact']}")
    elif method == "immutable-source-build":
        upstream = json.loads(text).get("object", {}).get("sha", "")
        if upstream != record["immutable_revision"]:
            raise ValueError("configured revision differs from official tag reference")
    else:
        raise ValueError(f"live verification unsupported for {method}")
    return {"name": record["name"], "verified": True, "method": method,
            "source": record["authoritative_source"], "artifact": record["artifact"]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("validate", "verify", "verify-all"))
    parser.add_argument("name", nargs="?")
    args = parser.parse_args()
    ledger = load_ledger()
    errors = validate_ledger(ledger)
    if errors:
        print(json.dumps({"valid": False, "errors": errors}, indent=2, sort_keys=True))
        return 1
    if args.command == "validate":
        print(json.dumps({"valid": True, "artifacts": len(ledger["artifacts"])}, sort_keys=True))
        return 0
    records = ([record for record in ledger["artifacts"] if record["name"] == args.name]
               if args.command == "verify" else
               [record for record in ledger["artifacts"] if record["name"] in M1101_ARTIFACTS])
    if args.command == "verify" and (not args.name or not records):
        parser.error("verify requires a known artifact name")
    results, failures = [], []
    for record in records:
        try:
            results.append(verify_live(record))
        except Exception as exc:
            failures.append({"name": record["name"], "error": str(exc)})
    print(json.dumps({"verified": results, "failures": failures}, indent=2, sort_keys=True))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
