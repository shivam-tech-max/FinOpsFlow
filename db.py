"""Shared Mongo handle — import `client`/`db` from here (server.py, routers, seed.py)."""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING, IndexModel

load_dotenv(Path(__file__).parent.parent / ".env")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

logger = logging.getLogger(__name__)

# One entry per collection: every field a route filters, sorts, or dedupes on. Applied by ensure_indexes() at startup.
INDEXES: dict[str, list[IndexModel]] = {
    "status_checks": [IndexModel([("timestamp", DESCENDING)], name="timestamp_desc")],
    "workspaces": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("owner_id", ASCENDING), ("created_at", ASCENDING)], name="owner_created"),
    ],
    "cost_records": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("workspace_id", ASCENDING), ("date", DESCENDING)], name="ws_date"),
        IndexModel([("workspace_id", ASCENDING), ("provider", ASCENDING)], name="ws_provider"),
        IndexModel([("workspace_id", ASCENDING), ("service", ASCENDING)], name="ws_service"),
        IndexModel([("workspace_id", ASCENDING), ("region", ASCENDING)], name="ws_region"),
        IndexModel([("workspace_id", ASCENDING), ("import_id", ASCENDING)], name="ws_import"),
    ],
    "budgets": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("workspace_id", ASCENDING), ("created_at", ASCENDING)], name="ws_created"),
    ],
    "month_metrics": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("workspace_id", ASCENDING), ("month", ASCENDING)], name="ws_month", unique=True),
    ],
    "recommendations": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("workspace_id", ASCENDING), ("key", ASCENDING)], name="ws_key", unique=True),
    ],
    "csv_imports": [
        IndexModel([("id", ASCENDING)], name="id", unique=True),
        IndexModel([("workspace_id", ASCENDING), ("created_at", DESCENDING)], name="ws_created"),
    ],
}


async def ensure_indexes() -> None:
    for collection, models in INDEXES.items():
        for model in models:  # one at a time so a bad spec skips only itself
            try:
                await db[collection].create_indexes([model])
            except Exception as exc:  # never block boot on an index; the log line names what to fix
                logger.error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)
