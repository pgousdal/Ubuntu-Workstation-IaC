SHELL := /usr/bin/env bash
INVENTORY ?= inventory/localhost.yml
PROFILE ?= base
MODULE ?= core
DEST ?=
BACKUP ?=
BACKUP_HOME ?= $(HOME)
PROJECT ?= generic
VERSION ?=
CHANNEL ?=
APPROVE ?= no
FORMAT ?= spdx-json
RELEASE_ARGS = --project "$(PROJECT)" $(if $(VERSION),--version "$(VERSION)",)
PYTEST_CMD = UV_CACHE_DIR="$${TMPDIR:-/tmp}/ubuntu-workstation-uv-cache" UV_TOOL_DIR="$${TMPDIR:-/tmp}/ubuntu-workstation-uv-tools" uvx --from pytest --with pyyaml pytest

COMPOSE_PROFILES := ai databases documentation testing web

# Validate PROFILE against the known sets before dereferencing paths.
VALID_PROFILE := $(filter $(PROFILE),$(COMPOSE_PROFILES))

.PHONY: help bootstrap check check-compose apply dry-run verify verify-profile verify-module doctor doctor-json lint quality security-check \
        profile profile-plan module module-plan compose compose-down compose-reset compose-logs \
        compose-config syntax test integration-test preflight m110-audit m110-audit-strict external-integrity release-readiness bbs-art-check bbs-art-info \
        workstation-backup-plan workstation-backup workstation-backup-verify workstation-restore-plan state-export \
        release-plan release-stage release-validate release-github-plan release-github-validate release-github-publish \
        release-aminet-plan release-aminet-validate release-aminet-publish release-itch-plan release-itch-validate \
        release-itch-publish release-itch-publish-all release-records release-sbom

AMIGA_PROJECT ?= examples/amiga/c-hello
C64_PROJECT ?= examples/c64/cc65-hello

## help: list documented Make targets
help:
	@awk '/^## / {line=substr($$0,4); split(line,a,":"); printf "%-30s %s\n", a[1], substr(line,length(a[1])+3)}' $(MAKEFILE_LIST)

## bootstrap: install minimum host dependencies (prepare only)
bootstrap:
	./scripts/bootstrap.sh --prepare-only

## syntax: ansible syntax checks for all playbooks
syntax:
	ansible-playbook --syntax-check -i $(INVENTORY) playbooks/workstation.yml
	ansible-playbook --syntax-check -i $(INVENTORY) playbooks/profile.yml
	ansible-playbook --syntax-check -i $(INVENTORY) playbooks/profile_plan.yml
	ansible-playbook --syntax-check -i $(INVENTORY) playbooks/module.yml
	ansible-playbook --syntax-check -i $(INVENTORY) playbooks/module_plan.yml
	ansible-playbook --syntax-check -i $(INVENTORY) playbooks/verify.yml

## check-compose: validate all Compose files with docker compose config
check-compose:
	@set -e; for d in $(COMPOSE_PROFILES); do \
	  echo "== compose/$$d"; \
	  docker compose -f compose/$$d/compose.yml config >/dev/null || exit 1; \
	done
	@echo "Compose files OK."

## check: full static validation (tests + syntax + compose + diff)
check: syntax
	$(PYTEST_CMD) -q
	@bash -n scripts/*.sh
	@git diff --check
	@command -v docker >/dev/null 2>&1 && $(MAKE) check-compose || echo "docker unavailable; skipping compose validation"

## apply: run the full workstation playbook
apply:
	ansible-playbook --diff -K -i $(INVENTORY) playbooks/workstation.yml

## dry-run: check-mode run, no changes
dry-run:
	ansible-playbook --check --diff -K -i $(INVENTORY) playbooks/workstation.yml

## profile: apply a single profile (dependency-aware)
profile:
	ansible-playbook --diff -K -i $(INVENTORY) playbooks/profile.yml -e selected_profile=$(PROFILE)

## profile-plan: print the resolved role plan for a profile (no changes)
profile-plan:
	ansible-playbook -i $(INVENTORY) playbooks/profile_plan.yml -e selected_profile=$(PROFILE)

## module: apply one implemented module and its dependencies
module:
	ansible-playbook --diff -K -i $(INVENTORY) playbooks/module.yml -e selected_module=$(MODULE)

## module-plan: resolve a module without changing the workstation
module-plan:
	ansible-playbook -i $(INVENTORY) playbooks/module_plan.yml -e selected_module=$(MODULE)

## verify: run verification role (non-zero when expected required components are missing).
## Scope comes from the profile state manifest (all applied profiles) unless overridden
## via verify-profile PROFILE=<name>.
verify:
	ansible-playbook -K -i $(INVENTORY) playbooks/verify.yml

## verify-profile: scope verification to a single profile (e.g. office only)
verify-profile:
	ansible-playbook -K -i $(INVENTORY) playbooks/verify.yml -e '{"verify_scope_profiles":["$(PROFILE)"]}'

## verify-module: scope verification to one implemented module
verify-module:
	ansible-playbook -K -i $(INVENTORY) playbooks/verify.yml -e '{"verify_scope_modules":["$(MODULE)"]}'

## doctor: local health-check script (non-zero when required components are missing)
doctor:
	./scripts/doctor.sh

## doctor-json: machine-readable health check (deterministic JSON)
doctor-json:
	./scripts/doctor.sh --json

## doctor-module: local health check scoped to one module
doctor-module:
	./scripts/doctor.sh --module "$(MODULE)"

## test: run pytest suite only
test:
	$(PYTEST_CMD) -q

## quality: broader, non-mutating repository checks when optional CLIs are installed
quality lint:
	@command -v shellcheck >/dev/null && shellcheck scripts/*.sh || true
	@command -v yamllint >/dev/null && yamllint config group_vars playbooks roles scripts/tool_inventory.yml || true
	@command -v actionlint >/dev/null && actionlint || true
	@command -v markdownlint-cli2 >/dev/null && markdownlint-cli2 "**/*.md" || true

## security-check: explicit local repository secret scan; never runs during provisioning
security-check:
	@command -v gitleaks >/dev/null || { echo "gitleaks is not installed" >&2; exit 2; }
	gitleaks detect --no-banner --no-git --source .

## integration-test: safe containerized integration checks (no host changes)
integration-test:
	@set -e; for release in 24.04 26.04; do \
	  echo "== Ubuntu $$release integration fixture"; \
	  UBUNTU_RELEASE=$$release ./scripts/integration-test.sh; \
	done

## preflight: no-change validation before provisioning (platform, syntax, pytest,
## profile-plan, compose, external URL/checksum policy). Never modifies the host.
preflight:
	./scripts/preflight.sh

## release-readiness: separated development, strict-source, runtime, and publication report (--json available)
release-readiness:
	./scripts/release-readiness.sh

## m110-audit: deterministic architecture, platform, and external-provenance JSON report
m110-audit:
	python3 scripts/m110_audit.py

## m110-audit-strict: report and fail on required strict-source checksum blockers
m110-audit-strict:
	python3 scripts/m110_audit.py --strict

## external-integrity: offline validation of canonical external provenance metadata
external-integrity:
	python3 scripts/external_integrity.py validate

amiga-build amiga-test:
	$(MAKE) -C $(AMIGA_PROJECT) all

amiga-run:
	./scripts/retro-emulator.sh amiga $(AMIGA_PROJECT)/build/bin/hello

amiga-clean:
	$(MAKE) -C $(AMIGA_PROJECT) clean

c64-build c64-test:
	$(MAKE) -C $(C64_PROJECT) all

c64-run:
	./scripts/retro-emulator.sh c64 $(C64_PROJECT)/build/bin/hello.prg

c64-monitor:
	VICE_MONITOR_SCRIPT=$(C64_PROJECT)/monitor.mon ./scripts/retro-emulator.sh c64-monitor $(C64_PROJECT)/build/bin/hello.prg

c64-clean:
	$(MAKE) -C $(C64_PROJECT) clean

bbs-art-check:
	@python3 scripts/textmode.py ansi-info examples/bbs/ansi/hello-80x25.ans --json
	@python3 scripts/textmode.py ansi-info examples/bbs/ansi/colors.ans --json
	@python3 scripts/textmode.py ansi-info examples/bbs/ansi/cp437-boxes.ans --json
	@python3 scripts/sauce.py validate examples/bbs/sauce/metadata-example.ans --json

bbs-art-info:
	@python3 scripts/sauce.py info examples/bbs/sauce/metadata-example.ans
	@python3 scripts/textmode.py ansi-info examples/bbs/ansi/hello-80x25.ans

workstation-backup-plan:
	python3 scripts/workstation_backup.py --home "$(BACKUP_HOME)" plan

workstation-backup:
	@test -n "$(DEST)" || { echo "DEST=/explicit/path.tar.gz is required" >&2; exit 2; }
	python3 scripts/workstation_backup.py --home "$(BACKUP_HOME)" backup --dest "$(DEST)"

workstation-backup-verify:
	@test -n "$(BACKUP)" || { echo "BACKUP=/path/to/archive.tar.gz is required" >&2; exit 2; }
	python3 scripts/workstation_backup.py verify --backup "$(BACKUP)"

workstation-restore-plan:
	@test -n "$(BACKUP)" || { echo "BACKUP=/path/to/archive.tar.gz is required" >&2; exit 2; }
	python3 scripts/workstation_backup.py --home "$(BACKUP_HOME)" restore-plan --backup "$(BACKUP)"

state-export:
	python3 scripts/workstation_backup.py --home "$(BACKUP_HOME)" state-export $(if $(DEST),--output "$(DEST)",)

release-plan:
	python3 scripts/release.py $(RELEASE_ARGS) plan

release-stage:
	python3 scripts/release.py $(RELEASE_ARGS) stage

release-validate:
	python3 scripts/release.py $(RELEASE_ARGS) validate

release-github-plan:
	python3 scripts/release.py $(RELEASE_ARGS) plan --target github

release-github-validate:
	python3 scripts/release.py $(RELEASE_ARGS) validate --target github

release-github-publish:
	python3 scripts/release.py $(RELEASE_ARGS) publish --target github --approve "$(APPROVE)"

release-aminet-plan:
	python3 scripts/release.py $(RELEASE_ARGS) plan --target aminet

release-aminet-validate:
	python3 scripts/release.py $(RELEASE_ARGS) validate --target aminet

release-aminet-publish:
	python3 scripts/release.py $(RELEASE_ARGS) publish --target aminet --approve "$(APPROVE)"

release-itch-plan:
	python3 scripts/release.py $(RELEASE_ARGS) plan --target itchio

release-itch-validate:
	python3 scripts/release.py $(RELEASE_ARGS) validate --target itchio

release-itch-publish:
	@test -n "$(CHANNEL)" || { echo "CHANNEL is required" >&2; exit 2; }
	python3 scripts/release.py $(RELEASE_ARGS) publish --target itchio --channel "$(CHANNEL)" --approve "$(APPROVE)"

release-itch-publish-all:
	@test "$(APPROVE)" = yes || { echo "APPROVE=yes is required" >&2; exit 2; }
	@python3 scripts/release.py $(RELEASE_ARGS) plan --target itchio
	@for channel in $$(python3 -c 'import json; d=json.load(open("config/release_projects.yml")); p=next(x for x in d["release_projects"] if x["id"]=="$(PROJECT)"); print(" ".join(sorted(p["targets"]["itchio"]["channels"])))'); do \
	  python3 scripts/release.py $(RELEASE_ARGS) publish --target itchio --channel "$$channel" --approve yes || exit $$?; \
	done

release-records:
	python3 scripts/release.py $(RELEASE_ARGS) records

release-sbom:
	python3 scripts/release.py $(RELEASE_ARGS) sbom --format "$(FORMAT)"

## compose: start temporary dev services for a compose profile
compose:
	@$(MAKE) _compose_guard
	docker compose -f compose/$(PROFILE)/compose.yml up -d

## compose-down: stop temporary dev services
compose-down:
	@$(MAKE) _compose_guard
	docker compose -f compose/$(PROFILE)/compose.yml down

## compose-reset: stop services and remove volumes and orphans (destructive)
compose-reset:
	@$(MAKE) _compose_guard
	docker compose -f compose/$(PROFILE)/compose.yml down --volumes --remove-orphans

## compose-logs: follow logs for a compose profile
compose-logs:
	@$(MAKE) _compose_guard
	docker compose -f compose/$(PROFILE)/compose.yml logs -f

## compose-config: print the resolved compose config for a profile
compose-config:
	@$(MAKE) _compose_guard
	docker compose -f compose/$(PROFILE)/compose.yml config

_compose_guard:
	@if [ -z "$(VALID_PROFILE)" ]; then \
	  echo "Error: PROFILE=$(PROFILE) is not a Compose profile. Valid: $(COMPOSE_PROFILES)." >&2; \
	  exit 2; \
	fi
