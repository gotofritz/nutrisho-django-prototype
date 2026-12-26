# Developer Guide

The repository holds two parts (#145):

- `server/` — the Django app, a self-contained uv project with its own
  `pyproject.toml`, `uv.lock`, `CHANGELOG.md` and docs. Everything in this guide
  is about the server unless it says otherwise.
- `extension/` — the browser extension that clips recipes into Nutrisho, a
  WXT, Svelte and TypeScript project with its own `package.json` and lockfile.
  [Its README](../extension/README.md) says how to run it.

Each part has its own `Makefile`, with the same names for the same tasks. The
commands in this guide run from the repository root as `make -C server <target>`
and `make -C extension <target>`; inside `server/` or `extension/`, plain
`make <target>` does the same. A path in `ARGS` is relative to the part. Run any
other uv command in `server/`, or as `uv run --directory server ...`.

The root `Makefile` runs the everyday targets (`setup`, `lint`, `lint-fix`,
`fmt`, `typecheck`, `test`, `qa`) in both parts, so they need Node and pnpm.

`mk/common.mk` and `server/mk/python.mk` hold the targets shared with other
repositories, kept in step by [frip](https://github.com/gotofritz/fripouille).

## Prerequisites

- [uv](https://docs.astral.sh/uv/) — Python dependency manager
- [GNU Make](https://www.gnu.org/software/make/) — task runner (`make help` lists every target; preinstalled on macOS and most Linux distributions)
- [jq](https://jqlang.org/) — JSON CLI tool, used by the Claude Code hooks (see [Claude Code](#claude-code))
- For the extension only: Node and pnpm, at the versions in `extension/.nvmrc`
  and `packageManager` in `extension/package.json` (see
  [its README](../extension/README.md))

## First-time setup

```bash
cp server/.env.example server/.env
# Set SECRET_KEY to a long random string in server/.env

make setup      # both parts and the git hooks; needs Node and pnpm
# Or, for the server alone:
make -C server setup
uv run --project server pre-commit install   # git hooks: commit message format, and make -C server qa on Python changes
make -C server bootstrap
```

A checkout from before the split keeps `.env`, `db.sqlite3` (with any
`db.sqlite3-wal` and `db.sqlite3-shm`) and `.venv` at the root. Stop the app,
move the first two into `server/`, and delete the root `.venv`.

The hooks are what check each commit message against Conventional Commits
before it reaches CI; CI checks the PR title, which becomes the squash-merge
subject on `main`.

`make -C server bootstrap` applies migrations and creates the owner: one superuser
(the only account that can log in, including at `/admin/`). It reads
`DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL` and
`DJANGO_SUPERUSER_PASSWORD` from the environment or `server/.env`, and prompts for any
that are blank. There are no defaults. The password must pass Django's password
validators, so a short or guessable one is refused. If the username already
exists it does nothing, so it is safe to re-run; it never changes an existing
password. To change one, run `make -C server manage ARGS="changepassword <username>"`.

On a server, prefer the prompt or a one-off environment variable over writing
the password into `.env`, and pass `--noinput` to the command
(`uv run python manage.py bootstrap_owner --noinput`) to fail instead of
prompting when a variable is missing.

## Running the app

```bash
make -C server dev               # port 8987
make -C server dev PORT=9000     # custom port
```

Opens at <http://127.0.0.1:8987/recipes/>.

## The database

`server/db.sqlite3` is the only copy of the data. A fresh checkout starts empty:
`make -C server bootstrap` (see *First-time setup*) creates the tables and the owner.

### Demo data

To try the ingredient clean-up tool or review a UI change without typing
recipes in by hand:

```bash
make -C server seed                            # four sample recipes for the user 'demo'
make -C server seed ARGS="--username <name>"   # the same recipes in an existing account
make -C server seed ARGS="--reset"             # delete the demo recipes and seed them again
```

`make -C server seed` applies migrations, then runs the `seed_demo` command. If the user
does not exist it is created as staff (so the ingredient and cuisine tools
open) with a random password, printed once; change it with
`make -C server manage ARGS="changepassword demo"`. An existing account is used as it
is: its password and staff flag are not touched.

The recipes cover the cases that are tedious to build: singular/plural
duplicates (`onion`/`onions`, `chilli`/`chillies`), a private `Onion` beside
the global `onion`, a spelling variant (`aubergine`/`eggplant`), private
ingredients to promote, an unused ingredient (`saffron`), plural overrides,
one unnamed and several named ingredient groups, substitutes, titled and
untitled steps, inline tags in titles and blurbs, global and private tags,
and cuisines at every depth.

Running it again adds only the recipes that are missing. Once the clean-up
tool has merged the duplicates away, `--reset` brings them back. The command
refuses to run under `nutrisho.settings.prod`, which is what a bare
`uv run python manage.py` uses.

### Concurrent writes

`base.py` sets three SQLite options (issue #38), because Django's defaults let
two overlapping saves fail with `database is locked`:

- `transaction_mode: IMMEDIATE` — every `atomic()` block takes the write lock
  when it starts, so a second writer waits instead of failing.
- `timeout: 20` — how long a writer waits for the lock, in seconds.
- `PRAGMA journal_mode=WAL` — readers keep going while someone writes. Changes
  go to `db.sqlite3-wal` first and are copied into `db.sqlite3` later (a
  *checkpoint*); `db.sqlite3-shm` is its index. All three files are one
  database. `PRAGMA synchronous=NORMAL` is the usual WAL pairing: the database
  can never be corrupted, but a power cut or OS crash (not an app crash) can
  undo the last moments of saves.

Options in `DATABASE_URL` (for example `?timeout=5`) override these. The tests
run with the same options on a temporary file, so
`tests/recipes/test_concurrent_writes.py` exercises real SQLite locking.

Rules that follow from WAL:

- Never delete `db.sqlite3-wal` or `db.sqlite3-shm` while the database is in
  use, and never move `db.sqlite3` without them: committed changes may still
  be in the `-wal` file.
- Do not back up by copying `db.sqlite3` alone. `make -C server backup` reads
  through SQLite, sees everything, and dumps one consistent snapshot even
  while the app is saving. For a file copy, use
  `sqlite3 db.sqlite3 ".backup copy.sqlite3"`, or stop the app first.
- Keep the database on a local disk; WAL does not work on network file systems.
- When restoring or replacing `db.sqlite3`, stop the app and remove the old
  `-wal` and `-shm` files with it, so they are not paired with the wrong file.

### Switching an existing database to WAL

Nothing in the data changes: WAL is a different way of writing the same file,
and the first connection after deploying converts it in place. Once:

1. Stop the app and take a backup (`make -C server backup`, plus
   `cp db.sqlite3 db.sqlite3.pre-wal` — safe while stopped).
2. Deploy and start the app. Check the mode:
   `sqlite3 db.sqlite3 "PRAGMA journal_mode;"` prints `wal`.
3. Update any backup script that copies `db.sqlite3` to follow the rules above.

To go back: stop the app, revert the settings (otherwise the next connection
switches to WAL again), and run `sqlite3 db.sqlite3 "PRAGMA journal_mode=DELETE;"`,
which folds the `-wal` file back into `db.sqlite3` and removes it.

To delete recipes by ID, the UUID in the recipe's address:

```bash
make -C server manage ARGS="delete_recipe --id 019a1f05-bfc7-7525-ab12-7cb6b341f8b6"
make -C server manage ARGS="delete_recipe --id <uuid> <uuid> <uuid>"
```

## Backing up

```bash
make -C server backup    # schema + full dump
make -C server schema    # migrate, then schema only
```

`backup_db` writes two files:

- `server/docs/schema.sql` — `CREATE` statements only, sorted so the file changes only
  when the schema does. **Committed.** Regenerate it with `make -C server schema` in any PR
  that adds a migration (see [AGENTS.md](../AGENTS.md)).
- `server/docs/dump-<timestamp>.sql` — schema and every row. **Git-ignored**
  (`server/docs/dump-*`), since it holds the data. Restore into an empty database
  with `sqlite3 db.sqlite3 < docs/dump-<timestamp>.sql` in `server/`, with the app stopped and
  any old `db.sqlite3-wal`/`-shm` files moved aside with the old database.

`--schema PATH` and `--dump PATH` override either location. SQLite only.

`make -C server check-migrations` (part of `make -C server qa`) keeps both honest: it migrates a
throwaway SQLite database, fails if `makemigrations --check` finds a model
change with no migration, then writes that database's schema to a temp file and
diffs it against `server/docs/schema.sql`. It never touches `db.sqlite3`.

## Errors and outages in production

All logging goes to stderr; under systemd, journald collects it
(`journalctl -u <service>`). That covers 500s with their tracebacks, CSRF
rejections and other `django.security` events, and failed logins (a warning on
`recipes.auth` with the username and client IP, never the password).

- `LOG_LEVEL` — level for the `django`, `recipes` and `nutrisho` loggers;
  default `INFO`. `django.security` always logs at `WARNING` or above, so a
  quiet level cannot hide it.
- `API_TOKEN_IDLE_DAYS`, `API_REQUESTS_PER_MINUTE`,
  `API_FAILED_KEYS_PER_MINUTE`, `API_MAX_RECIPES`, `API_MAX_NEW_NAMES` — the
  clipper API's limits (#149), defaults 90, 60, 20, 20 and 150; see
  `server/docs/features/import-export.md`.
- `SENTRY_DSN` — optional. When set, `settings/prod.py` initialises Sentry, which
  reports unhandled exceptions and `ERROR` log records. Personal data is not
  sent. Unset, Sentry is never initialised.

`GET /healthz` is unauthenticated and never cached. It runs `SELECT 1` and
answers `200 ok`, or `503 database unavailable` (and logs an error) when the
database does not respond. Point the deploy smoke check and a free external
uptime monitor at `https://<host>/healthz`. The backup timer gets its own
healthchecks.io ping with the backup job (#44).

## Quality checks

```bash
make -C server qa                      # lint + typecheck + migrations + tests with coverage
make -C server lint                    # ruff only
make -C server typecheck               # ty only
make -C server check-migrations        # no missing migration, server/docs/schema.sql up to date
make -C server test                    # pytest, no coverage: the fast TDD loop
make -C server test ARGS="tests/test_healthz.py -k healthz"  # a path or other arguments go to pytest
make -C server test-cov                # pytest with line and branch coverage (≥95% required)
make -C server coverage-html           # open the HTML report from the last test-cov
make -C server audit                   # known vulnerabilities in server/uv.lock
make -C server e2e                     # browser smoke tests in Chromium
```

`make -C server test` prints one line of dots and the short tracebacks of any failures,
so it suits a single file or test; add `ARGS="-v"` for test names. The 95% gate
lives in `make -C server test-cov`, because a subset of the suite never reaches it.
`make -C server qa` needs no network. There is no build step for the front end: the
stylesheets and `app.js` are served as written.

Tests run with `--fail-on-template-vars`, so a template that uses an undefined
variable fails the test instead of rendering an empty string. Every directory
under `server/src/` is a package (`server/tests/test_project_config.py` checks it), so
coverage reports every module, tested or not.

`make -C server e2e` runs the browser smoke tests in `server/tests/recipes/e2e/`, which drive
the app in Chromium (see [Browser tests](../server/docs/features/browser-code-and-csp.md#browser-tests-63)).
They need a browser, installed once with `uv run --directory server playwright install chromium`,
so plain pytest, `make -C server test` and `make -C server qa` skip them. Add `ARGS="--headed"` to
watch them, or `ARGS="--tracing retain-on-failure"` for a trace of a failure.

The extension has its own checks, which need Node and pnpm:

```bash
make -C extension setup               # dependencies from extension/pnpm-lock.yaml
make -C extension qa                  # Prettier, ESLint, svelte-check and tsc, Vitest, Firefox and Chrome builds
make -C extension test                # Vitest alone; ARGS="src/sidebar" narrows it
```

The other targets install first when the dependencies are missing or
older than the lockfile.

The pre-commit hooks run `make -C extension qa` on a commit that touches
`extension/`, so commit there only with Node and pnpm installed.

`make -C server audit` needs the network, so it is not part of `make -C server qa`. It runs
`pip-audit` over `uv export --all-groups` and fails on any advisory. CI runs it in
the `Audit Python` workflow on every PR, on pushes to `main`, and every Monday, so a
new advisory against an unchanged lockfile still shows up.

`make -C extension audit` does the same for `extension/pnpm-lock.yaml`, in the
`Audit JavaScript` workflow, and fails for a high or critical advisory. Two settings under `pnpm` in `extension/package.json` are
there for it. Both are about `web-ext`, whose linter pins an old `cheerio` and only
reads our own files. Remove them when a newer `web-ext` passes the audit without them:

- `overrides` gives `cheerio` a newer `parse5` than it asks for.
- `auditConfig.ignoreGhsas` leaves out two denial-of-service advisories in `domutils` 3,
  `GHSA-42h4-gpjh-8xhf` and `GHSA-67qx-9g9r-35qr`: the fixed version, 4.1, breaks the
  linter.

## CI

Each part has its own workflows, and a change to one part does not run the
other's checks. The two audits and the pull request title check, which frip shares
between repositories, always run. The `Server` workflow (`server.yml`)
skips a change that touches only `extension/`, but for its `Makefile`; anything else, workflows and
docs included, runs it, because the server's tests check those files. The
`Extension` workflow (`extension.yml`) runs for `extension/`, its own file,
`.github/scripts/`, the root `Makefile`, `mk/`, `.pre-commit-config.yaml` and
`server/tests/api_examples/`, which the extension's tests read. It installs
with `make -C extension setup` and runs `make -C extension qa`.

The skipping happens inside each workflow, not in its triggers. A first
`changes` job runs `.github/scripts/touches.sh` over the files the PR or push
changed, and the other jobs run only when it says so. A job skipped by its own
condition counts as passed, so any of them can be a required check; a whole
workflow skipped by a path filter never reports, and a required check from it
would wait for ever. A run with nothing to compare with (a schedule, a manual
run, a new branch) runs everything.

The `Server` workflow (`.github/workflows/server.yml`) installs from the lockfile
(`uv sync --locked` in `server/`), so a `uv.lock` that is out of date with
`pyproject.toml` fails the build, then runs `make -C server qa`. On `main` it also runs `make -C server coverage-badge`,
which writes the coverage total as a shields.io endpoint JSON, and a separate
`badge` job publishes that file to the `badges` branch for the README badge,
and a `release` job publishes a new version (see [Releases](#releases)).
An `e2e` job installs Chromium and runs `make -C server e2e` beside `qa`, uploading a
screenshot of any failed browser test.

The `PR title` workflow (`.github/workflows/pr-title.yml`) runs `cz check` on
the PR title whenever a PR is opened, pushed to or retitled, because the title
becomes the squash-merge subject on `main` and no commit hook sees it.

Every workflow follows the same rules, and `server/tests/test_workflows.py` checks
them:

- The token is read-only; only the `badge` and `release` jobs get
  `contents: write`, and neither runs project code.
- Every action is pinned to a commit SHA with a `# vX.Y.Z` comment, which
  Dependabot updates together. The uv version is pinned in the `setup-uv`
  step; pnpm's comes from `packageManager` in `package.json`.
- Every job has a `timeout-minutes`, and a newer push to a PR cancels the
  run it replaces.
- Nothing is installed with `pip` or `apt-get`.

## Releases

The server and the extension release separately, each with its own tag
prefix: `server-v<version>` and `ext-v<version>`, its own changelog and its
own commits. A commit scoped `ext` (`feat(ext): ...`) counts for the
extension alone, and every other one for the server alone. Both are cut by
commitizen, with the server's config in `server/pyproject.toml` and the
extension's in `extension/.cz.toml`. Each uses `cz_customize` with the
Conventional Commit patterns, filtered by that scope, because the default
plugin cannot leave a scope out. The rest of this section is about the
server; [the extension's releases](#the-extensions-releases) follow the same
steps.

The server's version lives in `server/pyproject.toml` (and its copy in
`server/uv.lock`); it is the only server version number. Each release is tagged
`server-v<version>` on `main` (releases up to `v0.3.0` were tagged without the
prefix) and has a GitHub release whose notes are its section of
[`server/CHANGELOG.md`](../server/CHANGELOG.md). Deploy a tag, not a branch: the tag answers
"what is running", and rolling back is checking out the previous tag.

Commitizen (`[tool.commitizen]` in `server/pyproject.toml`) works out the next
version from the Conventional Commit subjects on `main` since the last server
tag, leaving out `ext` commits and `ext-v*` tags. A `feat` bumps the minor
version, a `fix`, `refactor` or `perf` the patch. Until 1.0 a breaking change
bumps the minor version too (`major_version_zero`).

`main` only takes squash-merged PRs, so a release is a PR:

1. `make -C server release` on a clean checkout. It fetches `main` and its tags, makes
   a `chore-release-server-v<next>` branch off `origin/main`, runs
   `cz bump --version-files-only` in `server/`, which writes the new version to
   `pyproject.toml` and `uv.lock` and adds its section to `CHANGELOG.md`, and
   commits that as `chore(release): server-v<next>`. It stops if there is nothing to
   release (only `chore`, `docs`, `test` and similar commits since the last
   tag).
2. Read the new `server/CHANGELOG.md` section and edit it if a line needs it,
   then push the branch and open a PR titled `chore(release): server-v<next>`.
3. When it merges, the CI `release` job sees a version with no release yet,
   tags the merge commit `server-v<next>` and publishes the GitHub release. Pushes
   that leave the version alone do nothing there.

Never edit the version by hand: `cz bump` keeps `pyproject.toml`, `uv.lock`
and `CHANGELOG.md` in step, and `server/tests/test_releases.py` checks they agree.

### The extension's releases

The extension's version is the one in `extension/package.json`, and its notes
are in `extension/CHANGELOG.md`. Both are written by `cz bump`, run in
`extension/` with the server's commitizen, which counts only commits scoped
`ext` since the last `ext-v*` tag.

1. `make -C extension release` on a clean checkout makes a `chore-release-ext-v<next>`
   branch off `origin/main`, the same way `make -C server release` does, and commits it
   as `chore(release): ext-v<next>`.
2. Read the new section, push the branch and open a PR with that title.
3. When it merges, the extension workflow's `ext-qa` job zips the build on
   `main` (`make -C extension zip`: Firefox, Chrome and the sources AMO asks for), and
   its `ext-release` job, which runs only `gh`, tags the merge commit
   `ext-v<next>` and publishes the zips with the section as the notes. The
   release isn't marked latest, so the server's stays the repository's
   latest.
4. Its `ext-sign` job then waits for a reviewer to approve it in the
   `store-publishing` environment. Once approved, it has Mozilla sign the
   Firefox zip as an unlisted add-on with `web-ext sign`, at the version
   `package.json` pins, and uploads the sources zip with it. It attaches the
   signed `.xpi` to the release and writes `updates.json`, which names that
   `.xpi`, to the `ext-updates` branch. Installed copies find the new version
   there through the manifest's `update_url`.

Signing needs a one-off set-up in the repository's settings, under
*Environments*:

1. Create the `store-publishing` environment and limit it to the `main`
   branch. A required reviewer is optional: with one, each release waits
   under *Review deployments* on the run's page until it is approved
2. On the [AMO API key page](https://addons.mozilla.org/developers/addon/api/key/),
   generate credentials. Mozilla shows the secret only once. Generating a
   new pair cancels the old one, so any other project that signs with your
   account needs the new pair too
3. Add them to the environment as the secrets `AMO_API_KEY` (the *issuer*,
   `user:…`) and `AMO_API_SECRET`

Without them the job stops and says which secrets are missing. The tag, the
release and its zips are already published by then, so to sign that version
afterwards, re-run the failed job.

## Dependency updates

Dependabot (`.github/dependabot.yml`) has one entry per ecosystem and
directory: uv in `/server` and GitHub Actions in `/` weekly, and pre-commit
hook revs in `/` monthly, and npm in `/extension` weekly, with its commits
scoped `chore(ext)`. Minor and patch bumps arrive grouped into one PR per ecosystem; a
major bump gets its own PR. Review them like any other PR: CI must be green,
and a `uv.lock` change that touches Django follows the
[version policy](#django-version-policy) below.

`make` on its own, or `make help`, lists every target of the folder it runs in,
with a one-line description. A target appears there when its rule line in a `Makefile` ends
in a `## description` comment, so add one to every new target.

## Management commands

`manage.py` defaults to the production settings, which need a `SECRET_KEY` and
turn `DEBUG` off, so on a development machine run management commands through
make, which uses the dev settings:

```bash
make -C server manage ARGS="check"
make -C server manage ARGS="changepassword <username>"
```

Calling `uv run python manage.py …` directly is for the server, where the
production settings are the point.

## CSS

Plain CSS, no framework and no build step (#76): `server/src/recipes/static/css/style.css`
for the screen and `print.css` for print, served as written. Most of it styles
HTML elements directly, so a template needs few classes. The look and its
colours are described in [the design note](../server/docs/features/design.md).

## Tech stack

| Concern | Tool |
|---|---|
| Language | Python 3.14 |
| Framework | Django 6.1 |
| Database | SQLite |
| Python deps | uv |
| Lint | ruff |
| Types | ty |
| Tests | pytest + pytest-django |
| Tasks | GNU Make (`server/Makefile`) |
| CSS | Plain CSS, no build step |
| HTMX | django-htmx |

### Django version policy

`server/pyproject.toml` pins `Django ~=6.1`, which allows any 6.x release from 6.1
on, and `uv.lock` holds the exact version. Each feature release only gets
security fixes for a limited time, so the pin has to move on purpose:

- **Now:** 6.1. Its security support runs out around December 2027.
- **Spring 2027:** move to 6.2, the next long-term support (LTS) release,
  due around April 2027. That is also when 6.0 loses security support.
- **After that:** stay on LTS releases and plan each move before the current
  one's support ends.

Before an upgrade, run the suite with deprecations turned into errors so
anything the new release removes shows up first:

```bash
uv run pytest -W error::DeprecationWarning -W error::PendingDeprecationWarning
```

Then bump the pin, refresh the lock with
`uv lock --upgrade-package django`, and run `make -C server qa`.

## Project layout

```
Makefile               # runs the everyday tasks in both parts
mk/common.mk           # tasks shared with other repositories
server/                # the Django app, its own uv project
  Makefile             # the server's tasks
  mk/python.mk         # tasks shared with other Python repositories
  pyproject.toml
  uv.lock
  CHANGELOG.md
  manage.py
  src/
    nutrisho/          # Django project (settings, urls, wsgi, health check)
    recipes/           # Main app: models, views, templates, management commands
  tests/
    conftest.py
    recipes/
  docs/
    features/          # one note per feature area: design and pitfalls
    schema.sql         # current DB schema (generated by backup_db)
extension/             # the recipe clipper, its own pnpm project (see its README)
.github/
  workflows/           # server.yml, extension.yml, and the shared ones
  scripts/touches.sh   # which checks a change concerns
docs/
  developer-guide.md   # this file
  plans/               # active work plans
  archive/             # completed plans
  reviews/             # raw review and assessment reports
```

## Claude Code

`.claude/settings.json` holds a permission allowlist for the `make`, `uv run`
(from `server/`) and read-only `git` commands AGENTS.md asks for, and a `startup` hook that
reminds the assistant to confirm the branch. A `PreToolUse` hook,
`.claude/hooks/check-tdd.sh` (from anklipper), stops the assistant writing a
TypeScript or Svelte module under `extension/` before a test of the same stem
exists. Another, `.claude/hooks/check-branch-name.sh`, refuses a shell command
that makes or pushes a branch named `claude/…`, the name a cloud session is
given, so the branch is renamed to AGENTS.md's format first. Project skills live in
`.claude/skills/<name>/SKILL.md`; `tdd` is the one AGENTS.md mandates.

It also turns on caveman mode (terse replies, a status-line badge) for every
session, re-injecting its rules after each compaction. The hooks need `jq`
and keep their state in `~/.claude/.caveman-active`; "stop caveman" or
`/caveman off` turns it off for a session. `make test-hooks` runs the
hooks' regression tests; it is not part of `make -C server qa`. Put personal overrides in the
git-ignored `.claude/settings.local.json`.

## Architecture notes

The architecture summary, boundaries and invariants are in the Architecture
section of [AGENTS.md](../AGENTS.md); each feature area has a note in
[server/docs/features/](../server/docs/features/).

## Workflow

TDD: red → green → refactor. See [AGENTS.md](../AGENTS.md) for the full required flow.

## Branches and commits

Branch names, commit messages and PR titles follow
[AGENTS.md](../AGENTS.md#branches): branches are `[<issue>-]<type>-<slug>`
(`24-feature-pluralise`), commits and PR titles are Conventional Commits.
Run `make -C server qa` before opening a PR, and `make -C extension qa` too when it touches `extension/`.
