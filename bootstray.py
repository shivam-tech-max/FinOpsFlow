"""First-login bootstrap: create a user's first workspace and fill it with a
deterministic 13-month demo cost history, budgets and unit-economics metrics,
so a brand-new account opens on a live-looking dashboard. Idempotent: the demo
seed only runs when the workspace has no cost records yet."""

import random
import uuid
from datetime import date, datetime, timedelta, timezone

from lib.db import db

# (provider, service, region, base_daily_usd, monthly_growth, weekend_factor)
SERVICES: list[tuple[str, str, str, float, float, float]] = [
    ("aws", "EC2", "us-east-1", 118.0, 0.025, 0.65),
    ("aws", "EKS", "us-east-1", 42.0, 0.03, 0.85),
    ("aws", "RDS", "us-east-1", 61.0, 0.02, 1.0),
    ("aws", "S3", "us-east-1", 38.0, 0.06, 1.0),
    ("aws", "DynamoDB", "us-east-1", 24.0, 0.13, 1.0),
    ("aws", "CloudFront", "global", 17.0, 0.05, 1.0),
    ("aws", "Lambda", "us-east-1", 12.0, 0.04, 0.9),
    ("gcp", "Compute Engine", "us-central1", 74.0, 0.03, 0.7),
    ("gcp", "BigQuery", "US", 31.0, 0.08, 1.0),
    ("gcp", "Cloud Storage", "us-central1", 19.0, 0.06, 1.0),
    ("azure", "Virtual Machines", "eastus", 52.0, 0.02, 0.7),
    ("azure", "Blob Storage", "eastus", 14.0, 0.05, 1.0),
]

BUDGETS: list[dict] = [
    {"name": "AWS - all services", "provider": "aws", "service": None, "monthly_amount": 10800.0},
    {"name": "GCP - analytics stack", "provider": "gcp", "service": None, "monthly_amount": 4400.0},
    {"name": "Company-wide cloud", "provider": None, "service": None, "monthly_amount": 18500.0},
]


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _shift_months(d: date, k: int) -> date:
    m = d.month - 1 + k
    return date(d.year + m // 12, m % 12 + 1, 1)


def month_keys(today: date, count: int) -> list[str]:
    """The last `count` month keys (oldest first), ending with the current month."""
    keys: list[str] = []
    cur = _shift_months(today, -(count - 1))
    while cur <= today:
        keys.append(cur.strftime("%Y-%m"))
        cur = _shift_months(cur, 1)
    return keys


async def seed_demo_data(workspace_id: str) -> None:
    """Fill a workspace with the demo history. No-ops when it already has costs."""
    if await db.cost_records.find_one({"workspace_id": workspace_id}, {"_id": 1}):
        return

    rng = random.Random(42)  # deterministic demo history
    today = date.today()
    start = _shift_months(today, -12)

    docs: list[dict] = []
    day = start
    while day <= today:
        months_from_end = (today.year - day.year) * 12 + today.month - day.month
        for provider, service, region, base, growth, weekend in SERVICES:
            trend = (1.0 + growth) ** months_from_end
            wd = weekend if day.weekday() >= 5 else 1.0
            noise = rng.uniform(0.88, 1.12)
            amount = round(base * trend * wd * noise, 2)
            docs.append({
                "id": new_id(),
                "workspace_id": workspace_id,
                "provider": provider,
                "service": service,
                "region": region,
                "date": day.isoformat(),
                "amount": amount,
                "currency": "USD",
                "source": "seed",
                "import_id": None,
                "created_at": utcnow_iso(),
            })
        day += timedelta(days=1)

    for i in range(0, len(docs), 1000):
        await db.cost_records.insert_many([dict(d) for d in docs[i:i + 1000]])

    now = utcnow_iso()
    await db.budgets.insert_many([
        {
            "id": new_id(),
            "workspace_id": workspace_id,
            "name": b["name"],
            "provider": b["provider"],
            "service": b["service"],
            "monthly_amount": b["monthly_amount"],
            "created_at": now,
        }
        for b in BUDGETS
    ])

    await db.month_metrics.insert_many([
        {
            "id": new_id(),
            "workspace_id": workspace_id,
            "month": mk,
            "revenue": round(42000 * (1.035 ** i) + rng.uniform(-800, 800), 2),
            "active_customers": int(140 + 6.5 * i + rng.uniform(-3, 3)),
            "transactions": int(52000 + 2400 * i + rng.uniform(-900, 900)),
            "updated_at": now,
        }
        for i, mk in enumerate(month_keys(today, 13))
    ])


async def create_workspace(user_id: str, name: str, seed_demo: bool = False) -> dict:
    """Create a workspace owned by `user_id`; optionally fill it with demo data."""
    ws = {"id": new_id(), "name": name, "owner_id": user_id, "created_at": utcnow_iso()}
    await db.workspaces.insert_one(dict(ws))
    if seed_demo:
        await seed_demo_data(ws["id"])
    return ws
