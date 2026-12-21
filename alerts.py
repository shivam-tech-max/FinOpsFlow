"""Alerts: budget thresholds and month-over-month cost spikes, computed live."""

from collections import defaultdict
from datetime import date

from fastapi import APIRouter, Depends

from lib.bootstrap import month_keys
from lib.ctx import Ctx, get_ctx
from lib.db import db
from models import models as m

router = APIRouter()

SEVERITY_ORDER = {"danger": 0, "warning": 1, "info": 2}


@router.get("/alerts", response_model=m.AlertList)
async def list_alerts(ctx: Ctx = Depends(get_ctx)):
    today = date.today()
    cur = today.strftime("%Y-%m")
    prev = month_keys(today, 2)[0]
    cutoff = f"{today.day:02d}"

    alerts: list[m.Alert] = []

    # --- budget thresholds -------------------------------------------------
    budgets = await db.budgets.find({"workspace_id": ctx.workspace.id}, {"_id": 0}).to_list(200)
    for b in budgets:
        q: dict = {
            "workspace_id": ctx.workspace.id,
            "date": {"$gte": f"{cur}-01", "$lte": today.isoformat()},
        }
        if b.get("provider"):
            q["provider"] = b["provider"]
        if b.get("service"):
            q["service"] = b["service"]
        pipeline = [{"$match": q}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]
        rows = await db.cost_records.aggregate(pipeline).to_list(1)
        actual = round(rows[0]["total"], 2) if rows else 0.0
        pct = actual / b["monthly_amount"] * 100 if b["monthly_amount"] > 0 else 0.0
        scope = b["name"]
        if pct >= 100:
            alerts.append(m.Alert(
                id=f"budget-{b['id']}", type="budget", severity="danger",
                title=f"Budget exceeded: {scope}",
                message=f"${actual:,.2f} spent this month — {pct:.0f}% of the ${b['monthly_amount']:,.2f} budget.",
            ))
        elif pct >= 80:
            alerts.append(m.Alert(
                id=f"budget-{b['id']}", type="budget", severity="warning",
                title=f"Approaching budget: {scope}",
                message=f"${actual:,.2f} spent this month — {pct:.0f}% of the ${b['monthly_amount']:,.2f} budget.",
            ))

    # --- service cost spikes (MTD vs same period last month) ---------------
    mtd_by_svc: dict[str, float] = defaultdict(float)
    async for d in db.cost_records.find(
        {"workspace_id": ctx.workspace.id, "date": {"$gte": f"{cur}-01", "$lte": today.isoformat()}},
        {"_id": 0, "service": 1, "amount": 1},
    ):
        mtd_by_svc[d["service"]] += float(d["amount"])
    prev_by_svc: dict[str, float] = defaultdict(float)
    async for d in db.cost_records.find(
        {"workspace_id": ctx.workspace.id, "date": {"$gte": f"{prev}-01", "$lte": f"{prev}-{cutoff}"}},
        {"_id": 0, "service": 1, "amount": 1},
    ):
        prev_by_svc[d["service"]] += float(d["amount"])

    for svc, cur_amt in mtd_by_svc.items():
        base = prev_by_svc.get(svc, 0.0)
        if base <= 0 or cur_amt < 250:
            continue
        growth = (cur_amt - base) / base * 100
        if growth >= 75:
            alerts.append(m.Alert(
                id=f"anomaly-{svc}", type="anomaly", severity="danger",
                title=f"Cost spike: {svc}",
                message=f"{growth:+.0f}% vs the same period last month (${cur_amt:,.2f} vs ${base:,.2f}).",
            ))
        elif growth >= 40:
            alerts.append(m.Alert(
                id=f"anomaly-{svc}", type="anomaly", severity="warning",
                title=f"Cost climbing: {svc}",
                message=f"{growth:+.0f}% vs the same period last month (${cur_amt:,.2f} vs ${base:,.2f}).",
            ))

    alerts.sort(key=lambda a: SEVERITY_ORDER.get(a.severity, 3))
    return m.AlertList(alerts=alerts)
