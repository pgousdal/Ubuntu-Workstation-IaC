SHELL := /usr/bin/env bash
INVENTORY ?= inventory/localhost.yml
PROFILE ?= base

.PHONY: bootstrap check apply verify doctor test profile compose compose-down

bootstrap:
	./scripts/bootstrap.sh --prepare-only

check:
	ansible-playbook --syntax-check -i $(INVENTORY) playbooks/workstation.yml
	ansible-playbook --syntax-check -i $(INVENTORY) playbooks/verify.yml
	python3 -m pytest -q

apply:
	ansible-playbook -K -i $(INVENTORY) playbooks/workstation.yml

profile:
	ansible-playbook -K -i $(INVENTORY) playbooks/profile.yml -e selected_profile=$(PROFILE)

verify:
	ansible-playbook -i $(INVENTORY) playbooks/verify.yml

doctor:
	./scripts/doctor.sh

test:
	python3 -m pytest -q

compose:
	docker compose -f compose/$(PROFILE)/compose.yml up -d

compose-down:
	docker compose -f compose/$(PROFILE)/compose.yml down
