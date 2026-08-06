#!/usr/bin/env bash
#
# doctor.sh - health check for the provisioned workstation.
#
# Exit code is non-zero when any *required* component is missing or only
# reachable after a new login. Optional tools are reported but never fatal.
set -uo pipefail

export HOME_BIN="$HOME/.local/bin"
export MISE_SHIMS="$HOME/.local/share/mise/shims"
export NODE_BIN="$HOME/.local/share/mise/installs/node/22.23.2/bin"
export PATH="$HOME_BIN:$MISE_SHIMS:$NODE_BIN:/usr/bin:/bin"

missing_required=0
missing_optional=0
needs_login=0
status_rows=()

# name:category:command
checks=(
  "git:required:git --version"
  "git-lfs:required:git lfs version"
  "gh:required:gh --version"
  "rg:required:rg --version"
  "uv:required:uv --version"
  "mise:required:mise --version"
  "node:required:node --version"
  "npm:required:npm --version"
  "pnpm:required:pnpm --version"
  "docker:required:docker --version"
  "docker-compose:required:docker compose version"
  "cmake:required:cmake --version"
  "clang:required:clang --version"
  "openocd:required:openocd --version"
  "ffmpeg:required:ffmpeg -version"
  "blender:required:blender --version"
  "obs:required:obs --version"
  "HandBrakeCLI:required:HandBrakeCLI --version"
  "avrdude:required:command -v avrdude"
  "fdfind:required:command -v fdfind"
  "codex:optional:codex --version"
  "claude:optional:claude --version"
  "gemini:optional:gemini --version"
  "opencode:optional:opencode --version"
  "aider:optional:aider --version"
  "mmdc:optional:mmdc --version"
  "pinokio:optional:command -v pinokio"
)

# known locations for each tool, used to detect "requires new login".
known_paths() {
  case "$1" in
    uv|mise|ruff|mypy|pytest|pre-commit|basedpyright|ipython|aider|mkdocs|sphinx-build|pio|esptool)
      printf '%s\n' "$HOME_BIN/$1";;
    codex|claude|gemini|opencode|mmdc|inkjs|pnpm|node|npm)
      printf '%s\n' "$NODE_BIN/$1" "$MISE_SHIMS/$1";;
  esac
}

release="$(grep -oP 'VERSION_ID="\K[^"]+' /etc/os-release 2>/dev/null || echo unknown)"
if [[ ! -r /etc/os-release ]] || ! grep -qi '^ID=ubuntu' /etc/os-release; then
  printf 'Unsupported system: not Ubuntu.\n'
  exit 1
fi
if [[ "$release" != "24.04" && "$release" != "26.04" ]]; then
  printf '[warn] Ubuntu %s is not in the supported release list (24.04).\n' "$release"
fi

for entry in "${checks[@]}"; do
  name="${entry%%:*}"; rest="${entry#*:}"; category="${rest%%:*}"; cmd="${rest#*:}"
  if out=$(bash -lc "$cmd" 2>/dev/null); then
    printf '%-22s installed    %s\n' "$name" "$(head -n1 <<<"$out")"
    status_rows+=("installed:${name}")
    continue
  fi
  login=0
  for p in $(known_paths "$name"); do
    if [[ -x "$p" ]]; then login=1; break; fi
  done
  if [[ "$login" -eq 1 ]]; then
    printf '%-22s requires-new-login\n' "$name"
    status_rows+=("requires_new_login:${name}")
    needs_login=$((needs_login+1))
    continue
  fi
  if [[ "$category" == "required" ]]; then
    printf '%-22s MISSING-REQUIRED\n' "$name"
    status_rows+=("missing_required:${name}")
    missing_required=$((missing_required+1))
  else
    printf '%-22s missing-optional\n' "$name"
    status_rows+=("missing_optional:${name}")
    missing_optional=$((missing_optional+1))
  fi
done

# authentication checks (informational, never fatal)
if command -v gh >/dev/null 2>&1; then
  if gh auth status >/dev/null 2>&1; then
    printf '%-22s authenticated\n' "gh"
  else
    printf '%-22s configured-not-authenticated (run: gh auth login)\n' "gh"
  fi
fi
if [[ -d "$HOME/.claude" ]] || [[ -d "$HOME/.config/claude-code" ]]; then
  printf '%-22s configured (claude)\n' "claude-auth"
fi
if [[ -f "$HOME/.codex/auth.json" ]]; then
  printf '%-22s configured (codex)\n' "codex-auth"
fi

printf '\nSummary: %d missing required, %d missing optional, %d require new login.\n' \
  "$missing_required" "$missing_optional" "$needs_login"

[[ "$missing_required" -eq 0 && "$needs_login" -eq 0 ]]