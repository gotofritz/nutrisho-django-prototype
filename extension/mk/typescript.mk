# Shared by every TypeScript project that uses pnpm. Managed by frip: change it
# here and run `frip adopt make typescript`, or keep a repository's own targets
# in its Makefile.
#
# The targets run package.json's scripts, which have to be there: format,
# format:check, lint, check (the types) and test. What builds the project is its
# own: add it with a line such as `qa: build`.
#
# Settings, given in the Makefile above the include line:
#   AUDIT_LEVEL   the least severe vulnerability audit fails for: low,
#                 moderate, high (unless set) or critical

.PHONY: setup fmt lint lint-fix typecheck test audit qa

# pnpm writes node_modules/.modules.yaml on every install, so it stands for
# "installed": the targets below install first when it is missing (a fresh
# checkout) or older than the lockfile or package.json (a pull that changed
# them). It is touched after, because a no-op install may leave it alone.
INSTALL := pnpm install --frozen-lockfile && touch node_modules/.modules.yaml
INSTALLED := node_modules/.modules.yaml

$(INSTALLED): pnpm-lock.yaml package.json
	$(INSTALL)

setup: ## Prepare a clone: the dependencies from pnpm-lock.yaml, and the git hooks if there are any
	$(INSTALL)
	@if [ -f .pre-commit-config.yaml ]; then pre-commit install --install-hooks; fi

fmt: $(INSTALLED) ## Format the code
	pnpm format

lint: $(INSTALLED) ## Check the code and its formatting; changes no file
	pnpm format:check
	pnpm lint

lint-fix: $(INSTALLED) ## Apply ESLint's automatic fixes, then format
	pnpm lint --fix
	pnpm format

typecheck: $(INSTALLED) ## Check the types
	pnpm check

# Extra test arguments, e.g. make test ARGS="src/sidebar"
ARGS ?=

test: $(INSTALLED) ## Run the tests (narrow with ARGS="<path>")
	pnpm test $(ARGS)

# Not part of qa: its answer changes when a vulnerability is published.
AUDIT_LEVEL ?= high

audit: ## Check the locked packages for known vulnerabilities (needs jq)
	@AUDIT_LEVEL=$(AUDIT_LEVEL) bash mk/typescript/audit.sh

# No recipe here, so a repository can add its own checks: `qa: build`.
qa: lint typecheck test ## Everything that must pass before a PR; changes no file
