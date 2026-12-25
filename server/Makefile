# Developer tasks for the server. Run `make help` in server/ to list them, or
# `make -C server <target>` from the root of the repository.
#
# Lint, types, tests and coverage come from mk/python.mk, which every Python
# repository shares. Variables can be set on the command line, e.g.
# `make dev PORT=9000` or `make test ARGS="tests/test_healthz.py -k healthz"`.

SHELL := bash
.SHELLFLAGS := -eu -o pipefail -c

COVERAGE_MIN := 95

export DJANGO_SETTINGS_MODULE ?= nutrisho.settings.dev

PORT ?= 8987
SCHEMA ?= docs/schema.sql

include ../mk/common.mk
include mk/python.mk

.PHONY: backup bootstrap check-migrations dev e2e manage migrate release schema seed

qa: check-migrations

backup: ## Write the schema to docs/schema.sql and a full SQL dump beside it
	uv run python manage.py backup_db

bootstrap: migrate ## Apply migrations and create the owner superuser from DJANGO_SUPERUSER_* (prompts if unset)
	uv run python manage.py bootstrap_owner

# Works on a throwaway SQLite file, never db.sqlite3. The dev settings are pinned
# because the test settings ignore DATABASE_URL. SCHEMA is the file to compare.
check-migrations: ## Fail if a model change lacks a migration or docs/schema.sql is stale
	set -e; tmp=$$(mktemp -d); \
	trap 'rm -f "$$tmp"/db.sqlite3* "$$tmp"/schema.sql; rmdir "$$tmp"' EXIT; \
	export DJANGO_SETTINGS_MODULE=nutrisho.settings.dev DATABASE_URL="sqlite:///$$tmp/db.sqlite3"; \
	uv run python manage.py migrate --verbosity 0; \
	uv run python manage.py makemigrations --check --dry-run; \
	uv run python manage.py backup_db --schema-only --schema "$$tmp/schema.sql" > /dev/null; \
	diff -u $(abspath $(SCHEMA)) "$$tmp/schema.sql" \
		|| { echo "$(SCHEMA) is stale: run make schema and commit the result" >&2; exit 1; }

dev: ## Run the dev server on PORT (default 8987)
	uv run python manage.py runserver $(PORT)

# The browser smoke tests (#63), which the default pytest run and `make qa` skip.
# They need Chromium: `uv run playwright install chromium`.
e2e: ## Run the browser smoke tests in Chromium (pass extra pytest args as ARGS="...")
	uv run pytest --tb=short -m e2e $(ARGS)

manage: ## Run a manage.py command under dev settings (pass the command as ARGS="...")
	uv run python manage.py $(ARGS)

migrate: ## Apply database migrations
	uv run python manage.py migrate

# Releases the server alone, tagged server-v<version> (#145). Run from a clean
# checkout. Leaves you on the new branch (or on a detached origin/main if
# nothing is releasable); push it and open a PR. When the PR merges, the CI
# release job tags the version and publishes the GitHub release.
release: ## Start a server release branch: bump the version and CHANGELOG.md in server/ from the commits since the last tag
	git diff --quiet HEAD || { echo "Commit or stash your changes first" >&2; exit 1; }
	git fetch origin main --tags
	git switch --detach origin/main
	set -e; next=$$(uv run cz bump --get-next --yes); \
	git switch -c chore-release-server-v$$next; \
	uv run cz bump --version-files-only --yes; \
	git add pyproject.toml uv.lock CHANGELOG.md; \
	git commit -m "chore(release): server-v$$next"; \
	echo "Push chore-release-server-v$$next and open a PR; CI tags server-v$$next when it merges."

schema: migrate ## Apply migrations, then regenerate docs/schema.sql
	uv run python manage.py backup_db --schema-only

seed: migrate ## Seed sample recipes for a dev user, 'demo' unless ARGS says otherwise (refused in prod)
	uv run python manage.py seed_demo $(ARGS)
