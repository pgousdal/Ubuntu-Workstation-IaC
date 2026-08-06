#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$HOME/.local/share/mise/shims:$PATH"
commands=(
"git --version" "git lfs version" "gh --version" "rg --version"
"uv --version" "ruff --version" "mypy --version" "pytest --version"
"mise --version" "node --version" "npm --version" "pnpm --version"
"docker --version" "docker compose version" "codex --version"
"claude --version" "gemini --version" "opencode --version" "aider --version"
"clang --version" "cmake --version" "avrdude -?" "openocd --version"
"obs --version" "HandBrakeCLI --version" "ffmpeg -version"
"blender --version"
)
missing=0
for cmd in "${commands[@]}"; do
  if out=$(bash -lc "$cmd" 2>&1); then
    printf "%-32s OK  %s\n" "$cmd" "$(head -n1 <<<"$out")"
  else
    printf "%-32s MISSING\n" "$cmd"
    missing=$((missing+1))
  fi
done
exit "$missing"
