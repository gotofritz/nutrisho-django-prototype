"""Tests for the Makefiles that hold the developer tasks: one per part, and a small root one."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]  # the repository; the server is ROOT / "server"
# What `make help` lists in each folder, the targets of the shared `mk/` files included.
TASKS = {
    ".": {
        "fmt",
        "help",
        "lint",
        "lint-fix",
        "qa",
        "setup",
        "test",
        "test-hooks",
        "typecheck",
    },
    "server": {
        "audit",
        "backup",
        "bootstrap",
        "check-migrations",
        "coverage-badge",
        "coverage-html",
        "dev",
        "e2e",
        "fmt",
        "help",
        "lint",
        "lint-fix",
        "manage",
        "migrate",
        "qa",
        "release",
        "schema",
        "seed",
        "setup",
        "test",
        "test-cov",
        "test-hooks",
        "typecheck",
    },
    "extension": {
        "audit",
        "build",
        "dev",
        "fmt",
        "help",
        "lint",
        "lint-fix",
        "preview",
        "qa",
        "release",
        "setup",
        "test",
        "test-hooks",
        "typecheck",
        "zip",
    },
}

needs_make = pytest.mark.skipif(shutil.which("make") is None, reason="make is not installed")


def make(
    *args: str,
    part: str = "server",
    drop_env: frozenset[str] = frozenset(),
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run make in one part's folder (`.` for the root) and return the finished process."""
    # Drop settings inherited from an outer `make qa`, so the test sees only its own args.
    dropped = {"MAKEFLAGS", "MFLAGS", "MAKELEVEL"} | drop_env
    env = {k: v for k, v in os.environ.items() if k not in dropped}
    return subprocess.run(
        ["make", "--no-print-directory", *args],
        cwd=ROOT / part,
        env=env,
        capture_output=True,
        text=True,
        check=check,
    )


def run_make(*args: str, part: str = "server", drop_env: frozenset[str] = frozenset()) -> str:
    """Run make in one part's folder (`.` for the root) and return its standard output."""
    return make(*args, part=part, drop_env=drop_env).stdout


@needs_make
@pytest.mark.parametrize("part", TASKS)
def test_help_lists_every_target_with_its_description(part: str):
    """`make help` prints one line per target, with the description beside it."""
    output = re.sub(r"\x1b\[\d+m", "", run_make("help", part=part))
    listed = dict(re.findall(r"(?m)^  ([a-z0-9-]+) +(\S.*)$", output))

    assert set(listed) == TASKS[part]


@pytest.mark.parametrize("part", TASKS)
def test_every_target_is_documented(part: str):
    """A target without a `## description` would be missing from `make help`."""
    makefile = (ROOT / part / "Makefile").read_text()
    phony = re.findall(r"(?m)^\.PHONY: (.+)$", makefile)

    assert phony
    for target in " ".join(phony).split():
        assert target in TASKS[part]


def test_poe_config_is_gone():
    """The Makefile replaces poethepoet: no `.poe.toml` is left behind."""
    assert not (ROOT / ".poe.toml").exists()
    assert "[tool.poe]" not in (ROOT / "server" / "pyproject.toml").read_text()


@needs_make
@pytest.mark.parametrize("part", TASKS)
def test_help_is_the_default_goal(part: str):
    """A bare `make` prints the same list as `make help`."""
    assert run_make(part=part) == run_make("help", part=part)


@needs_make
@pytest.mark.parametrize("target", ["fmt", "lint", "lint-fix", "qa", "setup", "test", "typecheck"])
def test_root_targets_run_in_both_parts(target: str):
    """The root Makefile holds no command of a part: it runs the target in each of them."""
    output = run_make("--dry-run", target, part=".")

    server = output.index(f"==> server: make {target}\n")
    extension = output.index(f"==> extension: make {target}\n")
    assert "uv " in output[server:extension]
    assert "pnpm " in output[extension:]


@needs_make
def test_root_setup_installs_the_git_hooks():
    """`.pre-commit-config.yaml` is at the root, so the root installs the hooks."""
    assert "pre-commit install" in run_make("--dry-run", "setup", part=".")


@needs_make
def test_a_root_target_fails_when_a_part_fails():
    """A failure in the server is not hidden by the extension passing after it."""
    result = make("lint", "PY_PATHS=no-such-folder", part=".", check=False)

    assert result.returncode != 0
    assert "==> extension" not in result.stdout


@needs_make
def test_qa_runs_every_check_in_order():
    """`make qa` lints, type-checks, runs the coverage-gated tests and checks migrations."""
    output = run_make("--dry-run", "qa")
    steps = [
        "ruff check",
        "ty check",
        "--cov-fail-under=95",
        "makemigrations --check --dry-run",
    ]

    positions = [output.index(step) for step in steps]
    assert positions == sorted(positions)


@needs_make
def test_qa_needs_no_node():
    """The server's `make qa` is a Python-only gate: no pnpm install or Tailwind build (#68)."""
    output = run_make("--dry-run", "qa")

    assert "pnpm" not in output
    assert "tailwind" not in output


@needs_make
def test_test_target_is_plain_pytest_and_passes_args():
    """`make test` runs pytest quietly, with no coverage gate (#68)."""
    output = run_make("--dry-run", "test", "ARGS=tests/test_healthz.py -k healthz")

    assert "pytest --tb=short tests/test_healthz.py -k healthz" in output
    assert "--cov" not in output
    for noisy in (" -vv", " -s "):
        assert noisy not in output


@needs_make
@pytest.mark.parametrize(
    ("target", "path"),
    [
        ("test", "tests/test_healthz.py"),
        ("test-cov", "tests/test_healthz.py"),
        ("e2e", "tests/recipes/e2e/test_api_keys.py"),
    ],
)
def test_tests_run_under_the_test_settings(target: str, path: str):
    """The tests never run on the dev settings, which the Makefile exports for the other targets."""
    output = run_make(
        target,
        f"ARGS=--collect-only --no-cov {path}",
        drop_env=frozenset({"DJANGO_SETTINGS_MODULE"}),
    )

    assert "settings: nutrisho.settings.test" in output


@needs_make
def test_test_cov_target_gates_coverage_and_passes_args():
    """`make test-cov` runs the suite with the 95% gate."""
    output = run_make("--dry-run", "test-cov", "ARGS=-k healthz")

    assert "--cov=src" in output
    assert "--cov-fail-under=95 -k healthz" in output
    for noisy in (" -vv", " -s "):
        assert noisy not in output


@needs_make
@pytest.mark.parametrize("target", ["dev", "e2e", "audit"])
def test_no_target_needs_node(target: str):
    """The CSS is hand-written and served as is, so nothing installs Node or builds CSS."""
    output = run_make("--dry-run", target)

    assert "pnpm" not in output
    assert "tailwind" not in output


@needs_make
def test_dev_runs_the_server():
    """`make dev` starts the dev server on PORT."""
    assert "runserver 8987" in run_make("--dry-run", "dev")


@needs_make
def test_e2e_runs_only_the_browser_tests_and_passes_args():
    """`make e2e` runs the `e2e`-marked tests (#63)."""
    output = run_make("--dry-run", "e2e", "ARGS=-k login")

    assert "pytest --tb=short -m e2e -k login" in output
    assert "--cov" not in output


@needs_make
def test_qa_leaves_the_browser_tests_out():
    """`make qa` stays Python-only: it never selects the browser tests (#63)."""
    assert "e2e" not in run_make("--dry-run", "qa")


@needs_make
def test_coverage_html_opens_the_report_on_any_platform():
    """`make coverage-html` uses Python's webbrowser, not the macOS-only `open` (#68)."""
    output = run_make("--dry-run", "coverage-html")

    assert "uv run python -m webbrowser" in output
    assert "/server/htmlcov/index.html" in output
    assert not output.startswith("open ")


@needs_make
def test_dev_port_defaults_to_8987_and_can_be_overridden():
    """`make dev` serves on 8987 unless PORT is given."""
    assert "runserver 8987" in run_make("--dry-run", "dev")
    assert "runserver 9000" in run_make("--dry-run", "dev", "PORT=9000")


@needs_make
def test_manage_passes_args_to_manage_py():
    """`make manage` forwards ARGS to manage.py."""
    output = run_make("--dry-run", "manage", "ARGS=delete_recipe --id 42")

    assert "uv run python manage.py delete_recipe --id 42" in output


@needs_make
def test_manage_uses_dev_settings_on_a_fresh_checkout():
    """With no settings module or SECRET_KEY in the environment, `make manage` uses dev."""
    output = run_make(
        "manage",
        "ARGS=shell -c 'from django.conf import settings; print(settings.SETTINGS_MODULE)'",
        drop_env=frozenset({"DJANGO_SETTINGS_MODULE", "SECRET_KEY"}),
    )

    assert output.strip().splitlines()[-1] == "nutrisho.settings.dev"


@needs_make
def test_schema_migrates_then_writes_the_schema_only():
    """`make schema` applies migrations, then regenerates docs/schema.sql alone."""
    output = run_make("--dry-run", "schema")

    migrate = output.index("manage.py migrate")
    backup = output.index("manage.py backup_db --schema-only")
    assert migrate < backup


@needs_make
def test_seed_migrates_then_runs_seed_demo_and_passes_args():
    """`make seed` applies migrations, then runs seed_demo with ARGS (#71)."""
    output = run_make("--dry-run", "seed", "ARGS=--reset")

    migrate = output.index("manage.py migrate")
    seed = output.index("manage.py seed_demo --reset")
    assert migrate < seed


@needs_make
def test_check_migrations_rebuilds_the_schema_in_a_scratch_database():
    """`make check-migrations` migrates a temp DB, writes its schema there, and diffs it."""
    output = run_make("--dry-run", "check-migrations")

    assert "mktemp -d" in output
    assert "DATABASE_URL=" in output
    migrate = output.index("manage.py migrate")
    check = output.index("manage.py makemigrations --check --dry-run")
    backup = output.index("manage.py backup_db --schema-only --schema")
    diff = output.index(f"diff -u {ROOT}/server/docs/schema.sql")
    assert migrate < check < backup < diff


@needs_make
def test_check_migrations_passes_on_this_checkout():
    """The committed migrations and docs/schema.sql agree with the models."""
    result = make("check-migrations", check=False)

    assert result.returncode == 0, result.stdout + result.stderr


@needs_make
def test_check_migrations_fails_on_a_stale_schema(tmp_path: Path):
    """A schema file that does not match the migrations fails the check."""
    stale = tmp_path / "schema.sql"
    stale.write_text("CREATE TABLE stale (id integer);\n")

    result = make("check-migrations", f"SCHEMA={stale}", check=False)

    assert result.returncode != 0
    assert "make schema" in result.stderr


@needs_make
def test_audit_checks_the_lockfile():
    """`make audit` runs pip-audit over every uv dependency group."""
    output = run_make("--dry-run", "audit")

    assert "uv export --all-groups" in output
    assert "pip-audit --strict" in output


@needs_make
def test_coverage_badge_writes_a_shields_endpoint_from_the_coverage_total():
    """`make coverage-badge` turns the coverage total into a shields.io endpoint JSON."""
    output = run_make("--dry-run", "coverage-badge")

    assert "coverage report --format=total" in output
    assert "badge-out/coverage.json" in output


@needs_make
def test_release_bumps_on_a_fresh_branch_from_main_and_commits():
    """`make release` branches off origin/main, bumps the server's files only, and commits (#72, #145)."""
    output = run_make("--dry-run", "release")

    fetch = output.index("git fetch origin main --tags")
    branch = output.index("git switch -c chore-release-server-v")
    bump = output.index("cz bump --version-files-only --yes")
    commit = output.index('git commit -m "chore(release): server-v')
    assert fetch < branch < bump < commit
    assert "git push" not in output
    assert "git tag" not in output


@needs_make
def test_ext_release_bumps_the_extension_alone_on_a_fresh_branch():
    """The extension's `make release` does as the server's, on its own files and on `ext-v` tags (M15)."""
    output = run_make("--dry-run", "release", part="extension")

    fetch = output.index("git fetch origin main --tags")
    branch = output.index("git switch -c chore-release-ext-v")
    bump = output.index("uv run --project ../server --frozen cz bump --version-files-only --yes")
    commit = output.index('git commit -m "chore(release): ext-v')
    assert fetch < branch < bump < commit
    assert "git add package.json CHANGELOG.md" in output
    assert "git push" not in output
    assert "git tag" not in output


@needs_make
def test_ext_zip_zips_for_both_browsers():
    """The release attaches a Firefox zip, with its sources for AMO, and a Chrome zip (M15)."""
    output = run_make("--dry-run", "zip", part="extension")

    assert "pnpm zip\n" in output
    assert "pnpm zip:chrome" in output


@needs_make
def test_qa_leaves_the_assistant_hooks_out():
    """The opt-in caveman hooks are not part of the product, so `make qa` skips their tests (#70)."""
    assert "caveman" not in run_make("--dry-run", "qa")


@needs_make
def test_test_hooks_runs_the_hook_tests():
    """`make test-hooks` runs the caveman and TDD hook regressions on demand."""
    output = run_make("--dry-run", "test-hooks", part=".")

    assert "test-caveman-patterns.sh" in output
    assert "test-check-tdd.sh" in output


@needs_make
@pytest.mark.parametrize("target", ["dev", "test", "build", "lint", "typecheck", "qa"])
def test_extension_targets_install_first_when_the_lockfile_is_newer(target: str):
    """A fresh checkout, or a lockfile changed by a pull, installs before it runs."""
    # `-W` makes make treat the lockfile as just changed, as on a fresh clone.
    output = run_make("--dry-run", "-W", "pnpm-lock.yaml", target, part="extension")
    commands = [line for line in output.splitlines() if "pnpm" in line]

    assert "pnpm install --frozen-lockfile" in commands[0], commands


@needs_make
def test_ext_setup_installs_from_the_lockfile():
    """A stale pnpm-lock.yaml fails the install instead of being rewritten."""
    assert "pnpm install --frozen-lockfile" in run_make("--dry-run", "setup", part="extension")


@needs_make
def test_ext_qa_runs_every_gate_and_builds_for_both_browsers():
    """Formatting, lint, types, tests, a build for each browser, then AMO's lint of Firefox's."""
    output = run_make("--dry-run", "qa", part="extension")
    steps = [
        "pnpm format:check",
        "pnpm lint\n",
        "pnpm check",
        "pnpm test",
        "pnpm build\n",
        "pnpm build:chrome",
        "pnpm lint:amo",
    ]

    positions = [output.index(step) for step in steps]
    assert positions == sorted(positions)


@needs_make
def test_ext_test_passes_args_to_vitest():
    """`make test ARGS=...` narrows the run, as the server's does for pytest."""
    output = run_make("--dry-run", "test", "ARGS=src/sidebar", part="extension")

    assert "pnpm test src/sidebar" in output


@needs_make
def test_ext_dev_runs_firefox_unless_told_otherwise():
    """`make dev` opens Firefox; `BROWSER=chrome` opens Chrome."""
    assert "pnpm dev\n" in run_make("--dry-run", "dev", part="extension")
    assert "pnpm dev:chrome" in run_make("--dry-run", "dev", "BROWSER=chrome", part="extension")


@needs_make
def test_qa_does_not_audit():
    """`make qa` stays offline-friendly: the network-bound audit is a separate target."""
    assert "audit" not in run_make("--dry-run", "qa")


DOCS = (ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "docs" / "developer-guide.md")


@pytest.mark.parametrize("doc", DOCS, ids=lambda path: path.name)
def test_docs_never_call_a_bare_python(doc: Path):
    """Documented commands go through `uv run` or make, never a bare `python`."""
    bare = re.compile(r"(?<!uv run )(?<![\w./-])python3? ")

    assert not bare.findall(doc.read_text())


def test_agents_md_regenerates_the_schema_with_make():
    """AGENTS.md points at `make -C server schema`, which works on a fresh checkout."""
    assert "make -C server schema" in (ROOT / "AGENTS.md").read_text()
