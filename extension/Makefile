# Developer tasks for the extension (#162). Run `make help` in extension/ to list
# them, or `make -C extension <target>` from the root of the repository. They
# have the names they have in every repository; the commands are package.json's
# scripts. Node and pnpm versions are pinned in .nvmrc and package.json.

SHELL := bash
.SHELLFLAGS := -eu -o pipefail -c

BROWSER ?= firefox

include ../mk/common.mk
include mk/typescript.mk

.PHONY: build dev preview release zip

build: $(INSTALLED) ## Build for Firefox and Chrome into .output/
	pnpm build
	pnpm build:chrome

dev: $(INSTALLED) ## Run in a fresh browser profile, reloading on change (BROWSER=firefox or chrome)
	pnpm $(if $(filter chrome,$(BROWSER)),dev:chrome,dev)

preview: $(INSTALLED) ## Show each state of the sidebar and settings in a plain page, without a browser extension
	pnpm preview

# Adds the build, and AMO's lint of the Firefox build, to the shared qa. The shared
# targets are named again so that make runs them first: it starts with this line.
qa: lint typecheck test build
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

zip: $(INSTALLED) ## Zip the extension for each browser, and its sources for AMO, into .output/
	pnpm zip
	pnpm zip:chrome
