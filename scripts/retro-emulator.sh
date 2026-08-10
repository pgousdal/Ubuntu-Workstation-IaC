#!/usr/bin/env bash
set -euo pipefail
target=${1:-}; artifact=${2:-}; timeout_seconds=${RETRO_EMULATOR_TIMEOUT:-15}
[[ "$timeout_seconds" =~ ^[1-9][0-9]*$ ]] || { echo "ERROR: invalid timeout" >&2; exit 2; }
[[ -f "$artifact" ]] || { echo "ERROR: artifact not found: $artifact" >&2; exit 2; }
runtime_dir=$(mktemp -d "${TMPDIR:-/tmp}/ubuntu-workstation-iac-retro.XXXXXX")
trap 'rm -rf "$runtime_dir"' EXIT
case "$target" in
  c64|c64-monitor)
    command_name=$(command -v x64sc || command -v x64 || true)
    [[ -n "$command_name" ]] || { echo "SKIPPED: emulator runtime unavailable" >&2; exit 3; }
    args=(-default -config "$runtime_dir/vice.ini" -autostart "$artifact")
    [[ "$target" == c64-monitor ]] && args=(-default -config "$runtime_dir/vice.ini" -moncommands "${VICE_MONITOR_SCRIPT:-/dev/null}" -autostart "$artifact")
    timeout --signal=TERM "$timeout_seconds" "$command_name" "${args[@]}"
    ;;
  amiga)
    command -v fs-uae >/dev/null || { echo "SKIPPED: emulator runtime unavailable" >&2; exit 3; }
    [[ -n "${AMIGA_KICKSTART_PATH:-}" && -f "${AMIGA_KICKSTART_PATH:-}" ]] || { echo "ERROR: legally obtained AMIGA_KICKSTART_PATH is required" >&2; exit 4; }
    mkdir -p "$runtime_dir/volume"
    cp "$artifact" "$runtime_dir/volume/program"
    timeout --signal=TERM "$timeout_seconds" fs-uae --config:base_dir="$runtime_dir" --kickstart_file="$AMIGA_KICKSTART_PATH" --hard_drive_0="$runtime_dir/volume"
    ;;
  *) echo "usage: retro-emulator.sh {amiga|c64|c64-monitor} ARTIFACT" >&2; exit 2 ;;
esac
