.DEFAULT_GOAL := help
.PHONY: help install lint format test build run ingest docker-build clean

IMAGE ?= finops-analytics:0.1.0

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-14s\033[0m %s\n", $$1, $$2}'

install: ## Install package with dev dependencies
	python -m pip install --upgrade pip
	pip install -e ".[dev]"

lint: ## Run ruff and black in check mode
	ruff check src tests
	black --check src tests

format: ## Auto-format the codebase
	ruff check --fix src tests
	black src tests

test: ## Run the test suite
	pytest

run: ## Run the API locally with uvicorn
	uvicorn finops_analytics.main:app --host 0.0.0.0 --port 8000 --reload

ingest: ## Ingest a billing export (usage: make ingest FILE=path PROVIDER=aws)
	finops-ingest $(FILE) --provider $(PROVIDER)

build: ## Build distribution artifacts
	python -m pip install --upgrade build
	python -m build

docker-build: ## Build the container image
	docker build -t $(IMAGE) .

clean: ## Remove build and cache artifacts
	rm -rf build dist *.egg-info src/*.egg-info .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
