.DEFAULT_GOAL := help

.PHONY: help install serve about test unit-test integration-test e2e coverage \
	lint format format-check types typecheck docs-check comments-check \
	line-length-check syntax-check architecture security audit \
	license-check complexity dead-code duplication \
	deps-check lock-check workflows-check build docker-check check ci \
	fix clean hooks hooks-check key-generate migrate migration-check migrate-rollback \
	migrate-current migrate-history migrate-refresh migrate\:refresh migration rbac-seed seed seed-demo seed-load seed-load-purge queue-work \
	queue-status queue-clear throttle-clear docs-serve docs-build serve-api serve-web \
	serve-queue serve-ai

HOST ?= 127.0.0.1
PORT ?= 8000
AI_QUEUE_CONCURRENCY ?= 2
ARGS ?=
NAME ?= change
PYTEST := uv run pytest
NPM := npm run
ifneq ($(COVERAGE),)
PYTEST += --cov-fail-under=0
ifeq ($(COVERAGE),collect)
PYTEST += --cov-append
endif
endif

help: ## Show the available commands.
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*##/ {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Install backend and frontend dependencies.
	uv sync --group dev
	npm ci
	npm exec -- playwright install chromium

serve: ## Run the API, web app, and queue workers (HOST, PORT, RELOAD=1).
	$(MAKE) -j4 serve-api serve-web serve-queue serve-ai

serve-api: ## Run only the API server.
	uv run ignite serve --host $(HOST) --port $(PORT) $(if $(RELOAD),--reload)

serve-web: ## Run only the Vite development server.
	$(NPM) dev

serve-queue: ## Run workers for the default and mail queues.
	uv run ignite queue:work

serve-ai: ## Run the separate AI queue worker.
	uv run ignite queue:work --queue ai --concurrency $(AI_QUEUE_CONCURRENCY)

about: ## Show the application name and environment.
	uv run ignite about

key-generate: ## Generate the application key in .env.
	uv run ignite key:generate

E2E_DB ?= ignite_e2e

test: ## Run the test suite for both apps (ARGS="-k queue").
	$(PYTEST) -q $(ARGS)
	$(NPM) test
	$(MAKE) e2e

unit-test: ## Run unit tests for both apps.
	$(PYTEST) tests/unit -q
	$(NPM) unit-test

integration-test: ## Run integration tests against real infrastructure.
	$(PYTEST) tests/integration -q
	$(NPM) integration-test

e2e: ## Run the Playwright tests against a freshly recreated database (E2E_DB).
	@PGPASSWORD="$${DB_PASSWORD:-$${PGPASSWORD:-}}" dropdb -h 127.0.0.1 -U postgres --if-exists $(E2E_DB)
	@PGPASSWORD="$${DB_PASSWORD:-$${PGPASSWORD:-}}" createdb -h 127.0.0.1 -U postgres $(E2E_DB)
	DB_DATABASE=$(E2E_DB) uv run ignite migrate
	DB_DATABASE=$(E2E_DB) uv run ignite rbac:seed
	DB_DATABASE=$(E2E_DB) uv run ignite db:seed-demo
	DB_DATABASE=$(E2E_DB) $(NPM) e2e

coverage: ## Run tests with the enforced 95% coverage gates for both apps.
	uv run pytest -q $(ARGS)
	$(NPM) coverage

lint: ## Lint both apps (Ruff, ESLint).
	uv run ruff check .
	$(NPM) lint

format: ## Format both apps (Ruff, Prettier).
	uv run ruff check --fix .
	uv run ruff format .
	$(NPM) format

format-check: ## Verify formatting in both apps without changing files.
	uv run ruff format --check .
	$(NPM) format-check

fix: ## Apply safe lint fixes and formatting to both apps.
	uv run ruff check --fix .
	uv run ruff format .
	$(NPM) fix

types: ## Strict type checks (Pyright, TypeScript).
	uv run pyright
	$(NPM) types

typecheck: ## Strict type checks (Mypy, TypeScript).
	uv run mypy src tests
	$(NPM) typecheck

docs-check: ## Verify docstrings and JSDoc on public code.
	uv run python -m ignite.tooling python-standards --docblocks-only
	uv run interrogate src
	$(NPM) docs-check

comments-check: ## Reject commented-out code in both apps.
	uv run ruff check --select ERA001 .
	uv run python -m ignite.tooling comments

line-length-check: ## Enforce the 80-column limit in both apps.
	uv run python -m ignite.tooling python-standards --line-length-only
	$(NPM) line-length-check

syntax-check: ## Parse both apps without running them.
	uv run python -m ignite.tooling python-standards --syntax-only
	$(NPM) syntax-check

architecture: ## Enforce layer boundaries in both apps.
	uv run lint-imports
	$(NPM) architecture

complexity: ## Enforce complexity limits in both apps.
	uv run xenon --max-absolute B --max-modules B --max-average A src
	$(NPM) complexity

dead-code: ## Detect unused code in both apps.
	uv run vulture src tests --min-confidence 80
	$(NPM) dead-code

duplication: ## Detect duplicated code blocks in both apps.
	uv run pylint --disable=all --enable=duplicate-code \
		--min-similarity-lines=10 src
	$(NPM) duplication

deps-check: ## Verify declared dependencies match actual imports.
	uv run deptry src
	$(NPM) deps-check

security: ## Run Bandit, ESLint security rules and license checks.
	uv run bandit -r src -q
	$(NPM) security
	$(MAKE) license-check

audit: ## Audit every locked dependency against advisory databases.
	mkdir -p .cache/ci
	uv export --locked --all-groups --no-emit-project \
		--format requirements.txt \
		--output-file .cache/ci/audit-requirements.txt >/dev/null
	uv run pip-audit --strict --disable-pip --require-hashes \
		--requirement .cache/ci/audit-requirements.txt
	$(NPM) audit

license-check: ## Audit runtime dependency licenses in both apps.
	uv run python -m ignite.tooling licenses

lock-check: ## Confirm the lockfiles match the dependency declarations.
	uv lock --check
	npm ci --dry-run --ignore-scripts >/dev/null

workflows-check: ## Validate the CI workflow structure and policy.
	uv run python -m ignite.tooling workflows

build: ## Build the Python package and the web app.
	$(NPM) build
	uv build

docker-check: ## Build the Docker image and verify the health endpoint.
	@set -eu; \
	project="ignite-check-$$$$"; \
	export APP_PORT=18000 REDIS_PORT=16379 DB_USERNAME=postgres \
		DB_PASSWORD=postgres DB_DATABASE=ignite; \
	cleanup() { status=$$?; \
		docker compose -p "$$project" down -v --rmi local \
			>/dev/null 2>&1 || true; \
		exit "$$status"; }; \
	trap cleanup EXIT INT TERM; \
	[ -f .env ] || cp .env.example .env; \
	grep -q '^APP_KEY=.\+' .env || uv run ignite key:generate; \
	docker compose -p "$$project" config --quiet; \
	docker compose -p "$$project" build; \
	docker compose -p "$$project" up -d; \
	healthy=""; \
	for i in $$(seq 1 60); do \
		if curl -fsS "http://127.0.0.1:18000/health" >/dev/null 2>&1; then \
			healthy="yes"; break; \
		fi; \
		sleep 2; \
	done; \
	if [ -z "$$healthy" ]; then \
		docker compose -p "$$project" logs --tail=100 app; \
		echo "Application did not become healthy." >&2; exit 1; \
	fi; \
	curl -fsS "http://127.0.0.1:18000/health" && \
	curl -fsS "http://127.0.0.1:18000/" | grep -q 'id="root"'

hooks: ## Install repository pre-commit hooks.
	uv run pre-commit install --install-hooks

hooks-check: ## Run configured hooks against every tracked file.
	uv run pre-commit run --all-files

check: ## Run every mandatory quality gate except network audits.
	$(MAKE) lint
	$(MAKE) format-check
	$(MAKE) docs-check
	$(MAKE) comments-check
	$(MAKE) line-length-check
	$(MAKE) syntax-check
	$(MAKE) types
	$(MAKE) typecheck
	$(MAKE) architecture
	$(MAKE) complexity
	$(MAKE) dead-code
	$(MAKE) duplication
	$(MAKE) deps-check
	$(MAKE) coverage
	$(MAKE) build

ci: check security lock-check workflows-check migration-check docker-check hooks-check ## Run the full CI-equivalent gate; every job in .github/workflows/ci.yml.

migration-check: ## Apply every migration and confirm it matches the models.
	uv run ignite migrate
	uv run alembic check

migrate: ## Run every pending database migration.
	uv run ignite migrate

migrate-rollback: ## Roll back the latest database migration.
	uv run ignite migrate:rollback

migrate-refresh: ## Recreate the local schema from all migrations (destructive).
	uv run ignite migrate:refresh

migrate\:refresh: migrate-refresh

migrate-current: ## Show the current database migration.
	uv run alembic current

migrate-history: ## Show the database migration history.
	uv run alembic history

migration: ## Create a migration (NAME="add a table").
	uv run alembic revision --autogenerate -m "$(NAME)"

seed: ## Seed demo fixtures plus 1M local users and 1M threads.
	uv run ignite db:seed

seed-demo: ## Seed only the small local demo workspace.
	uv run ignite db:seed-demo

seed-load: ## Seed ~10,000 threads and replies for local load and pagination tests (ARGS for options).
	uv run ignite db:seed-load $(ARGS)

seed-load-purge: ## Remove the data created by seed-load.
	uv run ignite db:seed-load --purge

rbac-seed: ## Seed default RBAC roles, permissions and admin account.
	uv run ignite rbac:seed

queue-work: ## Run the queue worker (ARGS="--once --queue mail").
	uv run ignite queue:work $(ARGS)

queue-status: ## Show the number of waiting jobs.
	uv run ignite queue:status

queue-clear: ## Remove every waiting job.
	uv run ignite queue:clear

throttle-clear: ## Reset every login and request rate limit counter (local).
	uv run ignite throttle:clear

docs-serve: ## Serve the documentation site locally.
	uv run zensical serve

docs-build: ## Build the documentation site into site/.
	uv run zensical build --strict

clean: ## Remove caches and build artifacts.
	rm -rf .cache htmlcov site .tmp
	rm -rf .pytest_cache .ruff_cache .mypy_cache .import_linter_cache \
		.coverage coverage.xml coverage playwright-report test-results \
		dist build src/*.egg-info public
	find . -path ./.venv -prune -o -path ./.git -prune -o \
		-type d -name '__pycache__' -prune -exec rm -rf {} +
