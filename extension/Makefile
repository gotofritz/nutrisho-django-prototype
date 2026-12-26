# Developer tasks for the extension (#162). Run `make help` in extension/ to list
# them, or `make -C extension <target>` from the root of the repository. They
# have the names they have in every repository; the commands are package.json's
# scripts. Node and pnpm versions are pinned in .nvmrc and package.json.

SHELL := bash
.SHELLFLAGS := -eu -o pipefail -c

BROWSER ?= firefox

# Extra vitest arguments, e.g. make test ARGS="src/sidebar"
ARGS ?=

include ../mk/common.mk
include mk/typescript.mk

.PHONY: build dev fmt lint lint-fix preview qa release setup test typecheck zip

# pnpm writes node_modules/.modules.yaml on every install, so it stands for
# "installed": the targets below install first when it is missing (a fresh
# checkout) or older than the lockfile or package.json (a pull that changed
# them). It is touched after, because a no-op install may leave it alone.
INSTALL := pnpm install --frozen-lockfile && touch node_modules/.modules.yaml
INSTALLED := node_modules/.modules.yaml

$(INSTALLED): pnpm-lock.yaml package.json
	$(INSTALL)

setup: ## Install the dependencies from pnpm-lock.yaml
	$(INSTALL)

build: $(INSTALLED) ## Build for Firefox and Chrome into .output/
	pnpm build
	pnpm build:chrome

dev: $(INSTALLED) ## Run in a fresh browser profile, reloading on change (BROWSER=firefox or chrome)
	pnpm $(if $(filter chrome,$(BROWSER)),dev:chrome,dev)

fmt: $(INSTALLED) ## Format the code
	pnpm format

lint: $(INSTALLED) ## Check the code and its formatting; changes no file
	pnpm format:check
	pnpm lint

lint-fix: $(INSTALLED) ## Apply ESLint's automatic fixes, then format
	pnpm lint --fix
	pnpm format

preview: $(INSTALLED) ## Show each state of the sidebar and settings in a plain page, without a browser extension
	pnpm preview

qa: lint typecheck test build ## Everything that must pass before a PR, AMO's lint of the Firefox build included
	pnpm lint:amo

# Releases the extension alone, tagged ext-v<version> (plan 012, M15), as
# `make release` in server/ does the server, with the server's commitizen and
# .cz.toml, which counts only commits scoped `ext`. When the PR
# merges, the extension workflow tags the version and publishes the release.
release: ## Start an extension release branch: bump the version and CHANGELOG.md from the ext commits since the last ext-v tag
	git diff --quiet HEAD || { echo "Commit or stash your changes first" >&2; exit 1; }
	git fetch origin main --tags
	git switch --detach origin/main
	set -e; next=$$(uv run --project ../server --frozen cz bump --get-next --yes); \
	git switch -c chore-release-ext-v$$next; \
	uv run --project ../server --frozen cz bump --version-files-only --yes; \
	git add package.json CHANGELOG.md; \
	git commit -m "chore(release): ext-v$$next"; \
	echo "Push chore-release-ext-v$$next and open a PR; CI tags ext-v$$next when it merges."

test: $(INSTALLED) ## Run the tests (narrow with ARGS="<path>")
	pnpm test $(ARGS)

typecheck: $(INSTALLED) ## Check the types
	pnpm check

zip: $(INSTALLED) ## Zip the extension for each browser, and its sources for AMO, into .output/
	pnpm zip
	pnpm zip:chrome
