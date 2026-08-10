#!/usr/bin/env python3
"""Deterministic profile/module resolver and applied-state v2 helper."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import tempfile
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "config" / "architecture.yml"
STATE_SCHEMA = 2


class ArchitectureError(ValueError):
    pass


def load_registry(path: Path = DEFAULT_REGISTRY) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ArchitectureError("architecture registry must use schema_version: 1")
    for kind in ("profiles", "modules"):
        entries = data.get(kind)
        if not isinstance(entries, dict) or not entries:
            raise ArchitectureError(f"architecture registry needs a non-empty {kind} map")
        for name, item in entries.items():
            if not isinstance(name, str) or not name or not isinstance(item, dict):
                raise ArchitectureError(f"invalid {kind} entry: {name!r}")
            if item.get("status") not in {"implemented", "planned", "disabled"}:
                raise ArchitectureError(f"{kind[:-1]} {name!r} has invalid status")
            for key in (("profiles", "modules", "roles") if kind == "profiles" else ("modules", "roles")):
                if not isinstance(item.get(key, []), list):
                    raise ArchitectureError(f"{kind[:-1]} {name!r} field {key} must be a list")
    validate_registry(data)
    return data


def validate_registry(data: dict[str, Any]) -> None:
    profiles, modules = data["profiles"], data["modules"]
    for name, item in profiles.items():
        for dep in item.get("profiles", []):
            if dep not in profiles:
                raise ArchitectureError(f"profile {name!r} references unknown profile {dep!r}")
        for dep in item.get("modules", []):
            if dep not in modules:
                raise ArchitectureError(f"profile {name!r} references unknown module {dep!r}")
    for name, item in modules.items():
        for dep in item.get("modules", []):
            if dep not in modules:
                raise ArchitectureError(f"module {name!r} references unknown module {dep!r}")
    # Resolve every entry to validate both graphs, including disconnected cycles.
    for name in profiles:
        resolve(data, "profile", name, allow_unavailable=True)
    for name in modules:
        resolve(data, "module", name, allow_unavailable=True)


def validate_repository(data: dict[str, Any]) -> None:
    """Validate registry mappings that cross repository file boundaries."""
    roles_dir = ROOT / "roles"
    referenced_roles = {data.get("identity_role", "identity")}
    for collection in (data["profiles"], data["modules"]):
        for item in collection.values():
            referenced_roles.update(item.get("roles", []))
    missing = sorted(role for role in referenced_roles if not (roles_dir / role / "tasks" / "main.yml").exists())
    if missing:
        raise ArchitectureError("registry references missing roles: " + ", ".join(missing))

    group_vars = yaml.safe_load((ROOT / "group_vars" / "all.yml").read_text(encoding="utf-8"))
    legacy_map = group_vars.get("profile_roles", {})
    if set(legacy_map) != set(data["profiles"]):
        raise ArchitectureError("profile_roles keys differ from canonical profile registry")
    for profile, roles in legacy_map.items():
        if resolve(data, "profile", profile, allow_unavailable=True)["roles"] != roles:
            raise ArchitectureError(f"profile_roles[{profile!r}] differs from canonical plan")

    inventory = yaml.safe_load((ROOT / "scripts" / "tool_inventory.yml").read_text(encoding="utf-8"))
    for tool in inventory.get("tools", []):
        for profile in tool.get("profiles", []):
            if profile not in data["profiles"]:
                raise ArchitectureError(f"tool {tool['name']!r} owns unknown profile {profile!r}")
        for module in tool.get("modules", []):
            if module not in data["modules"]:
                raise ArchitectureError(f"tool {tool['name']!r} owns unknown module {module!r}")

    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    for target in ("profile-plan:", "profile:", "module-plan:", "module:", "verify-profile:", "verify-module:"):
        if target not in makefile:
            raise ArchitectureError(f"Makefile is missing {target}")
    for playbook in ("profile.yml", "profile_plan.yml", "module.yml", "module_plan.yml", "verify.yml"):
        if not (ROOT / "playbooks" / playbook).exists():
            raise ArchitectureError(f"missing playbook mapping: {playbook}")


def resolve(data: dict[str, Any], kind: str, name: str, *, allow_unavailable: bool = False) -> dict[str, Any]:
    collection = data["profiles" if kind == "profile" else "modules"]
    if name not in collection:
        raise ArchitectureError(f"unknown {kind} {name!r}; valid: {', '.join(sorted(collection))}")
    visiting: list[str] = []
    seen_profiles: set[str] = set()
    seen_modules: set[str] = set()
    profile_order: list[str] = []
    module_order: list[str] = []
    roles: list[str] = [data.get("identity_role", "identity")]

    def add_role(role: str) -> None:
        if role not in roles:
            roles.append(role)

    def visit_module(module: str) -> None:
        key = f"module:{module}"
        if module in seen_modules:
            return
        if key in visiting:
            raise ArchitectureError("dependency cycle: " + " -> ".join(visiting + [key]))
        visiting.append(key)
        item = data["modules"][module]
        for dep in item.get("modules", []):
            visit_module(dep)
        visiting.pop()
        seen_modules.add(module)
        module_order.append(module)
        for role in item.get("roles", []):
            add_role(role)

    def visit_profile(profile: str) -> None:
        key = f"profile:{profile}"
        if profile in seen_profiles:
            return
        if key in visiting:
            raise ArchitectureError("dependency cycle: " + " -> ".join(visiting + [key]))
        visiting.append(key)
        item = data["profiles"][profile]
        for dep in item.get("profiles", []):
            visit_profile(dep)
        for module in item.get("modules", []):
            visit_module(module)
        visiting.pop()
        seen_profiles.add(profile)
        profile_order.append(profile)
        for role in item.get("roles", []):
            add_role(role)

    (visit_profile if kind == "profile" else visit_module)(name)
    unavailable = [m for m in module_order if data["modules"][m]["status"] != "implemented"]
    if kind == "profile" and collection[name]["status"] != "implemented":
        unavailable.append(f"profile:{name}")
    status = collection[name]["status"]
    result = {"kind": kind, "name": name, "status": status,
              "profiles": profile_order, "modules": module_order,
              "roles": roles, "unavailable": unavailable}
    if unavailable and not allow_unavailable:
        raise ArchitectureError("unavailable dependencies: " + ", ".join(unavailable))
    return result


def read_state(state_path: Path, legacy_path: Path | None = None) -> dict[str, Any]:
    if state_path.exists():
        raw = yaml.safe_load(state_path.read_text(encoding="utf-8")) or {}
        if raw.get("schema_version") != STATE_SCHEMA:
            raise ArchitectureError(f"unsupported state schema in {state_path}")
        profiles, modules = raw.get("profiles", []), raw.get("modules", [])
        if not isinstance(profiles, list) or not isinstance(modules, list):
            raise ArchitectureError("state profiles/modules must be lists")
        return {"schema_version": STATE_SCHEMA, "profiles": sorted(set(profiles)), "modules": sorted(set(modules))}
    if legacy_path and legacy_path.exists():
        raw = yaml.safe_load(legacy_path.read_text(encoding="utf-8")) or {}
        profiles = raw.get("profiles", [])
        if raw.get("version", 1) != 1 or not isinstance(profiles, list):
            raise ArchitectureError(f"invalid legacy state in {legacy_path}")
        return {"schema_version": STATE_SCHEMA, "profiles": sorted(set(profiles)), "modules": []}
    return {"schema_version": STATE_SCHEMA, "profiles": [], "modules": []}


def write_state_atomic(path: Path, state: dict[str, Any]) -> None:
    normalized = {"schema_version": STATE_SCHEMA,
                  "profiles": sorted(set(state.get("profiles", []))),
                  "modules": sorted(set(state.get("modules", [])))}
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    content = yaml.safe_dump(normalized, sort_keys=False)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def update_state(path: Path, legacy: Path | None, profiles: list[str], modules: list[str]) -> dict[str, Any]:
    state = read_state(path, legacy)
    state["profiles"] = sorted(set(state["profiles"] + profiles))
    state["modules"] = sorted(set(state["modules"] + modules))
    write_state_atomic(path, state)
    return state


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan")
    plan.add_argument("kind", choices=["profile", "module"])
    plan.add_argument("name")
    plan.add_argument("--json", action="store_true")
    plan.add_argument("--allow-unavailable", action="store_true")
    validate = sub.add_parser("validate")
    validate.add_argument("--json", action="store_true")
    state = sub.add_parser("state")
    state.add_argument("--state", type=Path, required=True)
    state.add_argument("--legacy", type=Path)
    state.add_argument("--add-profile", action="append", default=[])
    state.add_argument("--add-module", action="append", default=[])
    state.add_argument("--write", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "validate":
            data = load_registry(args.registry)
            if args.registry.resolve() == DEFAULT_REGISTRY.resolve():
                validate_repository(data)
            result = {"valid": True, "profiles": sorted(data["profiles"]), "modules": sorted(data["modules"])}
        elif args.command == "plan":
            result = resolve(load_registry(args.registry), args.kind, args.name,
                             allow_unavailable=args.allow_unavailable)
        else:
            result = (update_state(args.state, args.legacy, args.add_profile, args.add_module)
                      if args.write else read_state(args.state, args.legacy))
        if getattr(args, "json", False) or args.command == "state":
            print(json.dumps(result, sort_keys=True, separators=(",", ":")))
        else:
            print(f"{result['kind'].upper()}={result['name']} STATUS={result['status']}")
            print("PROFILES=" + ",".join(result["profiles"]))
            print("MODULES=" + ",".join(result["modules"]))
            print("ROLES=" + ",".join(result["roles"]))
            print("UNAVAILABLE=" + ",".join(result["unavailable"]))
        return 0
    except (ArchitectureError, OSError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=os.sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
