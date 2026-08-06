SHELL := /usr/bin/env bash
INVENTORY ?= inventory/localhost.yml
PROFILE ?= base

COMPOSE_PROFILES := ai databases documentation testing web

.PHONY: bootstrap check check-compose apply dry-run verify doctor test \
        profile compose compose-down syntax

## bootstrap: install minimum host dependencies (prepare only)
bootstrap:
	./scripts/bootstrap.sh --prepare-only

## syntax: ansible syntax checks for all playbooks
syntax:
	ansible-playbook --syntax-check -i $(INVENTORY) playbooks/workstation.yml
	ansible-playbook --syntax-check -i $(INVENTORY) playbooks/profile.yml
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
	pytest -q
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

## verify: run verification role (non-zero when required components are missing)
verify:
	ansible-playbook -K -i $(INVENTORY) playbooks/verify.yml

## doctor: local health-check script (non-zero when required components are missing)
doctor:
	./scripts/doctor.sh

## test: run pytest suite only
test:
	pytest -q

## compose: start temporary dev services for a compose profile
compose:
	docker compose -f compose/$(PROFILE)/compose.yml up -d

## compose-down: stop temporary dev services
compose-down:
	docker compose -f compose/$(PROFILE)/compose.yml down