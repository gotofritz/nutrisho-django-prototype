"""Production settings."""

from pathlib import Path

import environ
import sentry_sdk

# Load .env if present; in real deployments env vars are set by the platform
environ.Env.read_env(Path(__file__).resolve().parent.parent.parent.parent / ".env")

from nutrisho.settings.base import *  # noqa: F403

DEBUG = False

# Optional error reporting: on only when SENTRY_DSN is set. The Django and
# logging integrations switch on by themselves, so unhandled exceptions and
# ERROR log records both become Sentry events. No personal data is sent:
# sentry-sdk 3 replaced `send_default_pii=False` with this `data_collection`,
# which is its migration guide's equivalent of the 2.x default.
SENTRY_DSN = env("SENTRY_DSN", default="")  # noqa: F405
SENTRY_PII_TERMS = ["forwarded", "-ip", "remote-", "via", "-user"]
if SENTRY_DSN:
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        data_collection={
            "user_info": False,
            "http_bodies": [],
            "http_headers": {
                "request": {"mode": "denylist", "terms": SENTRY_PII_TERMS},
            },
            "cookies": {"mode": "denylist", "terms": SENTRY_PII_TERMS},
            "url_query_params": {"mode": "denylist", "terms": SENTRY_PII_TERMS},
            "graphql": {"document": False, "variables": False},
            "gen_ai": {"inputs": False, "outputs": False},
            "mcp": {"inputs": False, "outputs": False},
            "database_query_data": False,
            "queues": False,
            "stack_frame_variables": {"mode": "denylist"},
        },
    )
