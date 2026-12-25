# Runs the everyday targets in every part of the repository. Each part has a
# Makefile of its own with the rest: `make help` inside server/ or extension/
# lists them, and `make -C server <target>` runs one from here.
#
# The extension needs Node and pnpm, so these do too. `make -C server qa` does not.

PARTS := server extension

include mk/common.mk

.PHONY: setup lint lint-fix fmt typecheck test qa

# Runs the target it is used in, in each part, stopping at the first failure.
# The + makes `make -n` print the parts' commands too.
IN_EACH_PART = +@set -e; for part in $(PARTS); do \
	echo "==> $$part: make $@"; $(MAKE) --no-print-directory -C $$part $@; done

setup: ## Prepare a clone: the dependencies of both parts, and the git hooks
	$(IN_EACH_PART)
	uv run --project server pre-commit install

lint: ## Check the code and its formatting in both parts; changes no file
	$(IN_EACH_PART)

lint-fix: ## Apply the linters' automatic fixes in both parts, then format
	$(IN_EACH_PART)

fmt: ## Format the code of both parts
	$(IN_EACH_PART)

typecheck: ## Check the types in both parts
	$(IN_EACH_PART)

test: ## Run the tests of both parts, without coverage
	$(IN_EACH_PART)

qa: ## Everything that must pass before a PR, in both parts; changes no file
	$(IN_EACH_PART)
