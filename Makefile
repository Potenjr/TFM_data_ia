.PHONY: help install lint test coverage audit secrets smoke build docker compose-up compose-down clean

PYTHON ?= python
IMAGE ?= football-intelligence:1.0.0

help:  ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "%-16s %s\n", $$1, $$2}'

install:  ## Install the package with development dependencies
	$(PYTHON) -m pip install -e ".[dev]"

lint:  ## Run ruff
	ruff check .

test:  ## Run the test suite
	pytest -q

coverage:  ## Run tests with the coverage gate
	pytest -q --cov=football_intelligence --cov-report=term-missing

audit:  ## Audit runtime dependencies
	pip-audit -r requirements.txt

secrets:  ## Scan for committed secrets
	detect-secrets scan --baseline .secrets.baseline

smoke:  ## End-to-end smoke training in a temporary directory
	$(PYTHON) scripts/smoke_train.py

build:  ## Build wheel and sdist
	$(PYTHON) -m build
	twine check dist/*

docker:  ## Build the container image
	docker build -t $(IMAGE) .

compose-up:  ## Start API, product dashboard and monitoring dashboard
	docker compose up -d

compose-down:  ## Stop the Compose stack
	docker compose down

clean:  ## Remove local build and test artifacts
	rm -rf build dist .pytest_cache .ruff_cache htmlcov .coverage coverage.xml
