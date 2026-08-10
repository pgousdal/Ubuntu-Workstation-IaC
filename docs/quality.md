# Quality

`quality` composes `toolchains` to reuse Ruff, mypy, basedpyright, and pre-commit, while base continues to own ShellCheck and shfmt. It owns clang-tidy, cppcheck, yamllint, ansible-lint, pinned actionlint/hadolint artifacts, and a user-scoped pinned markdownlint CLI. IWYU is optional because archive availability varies.

`make quality` is a broad best-effort local check; it does not change the mandatory `make check` gate.
