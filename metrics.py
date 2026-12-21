"""Unit economics: monthly business inputs (revenue, customers, transactions)
joined with actual cloud cost to compute cost-per-customer, cost-per-transaction
and gross margin."""

from collections import defaultdict

from fastapi import APIRouter, Depends

from lib.bootstrap import month_keys, new_id, utcnow_iso
from lib.ctx import Ctx, get_ctx
from lib.db import db
from models import models as m

router = APIRouter()


@router.put("/metrics", response_model=m.MonthMetrics)
async def upsert_metrics(input: m.MetricsUpsert, ctx: Ctx = Depends(get_ctx)):
    now = utcnow_iso()
    await db.month_metrics.update_one(
        {"workspace_id": ctx.workspace.id, "month": input.month},
        {
            "$set": {
                "revenue": input.revenue,
                "active_customers": input.active_customers,
                "transactions": input.transactions,
                "updated_at": now,
            },
            "$setOnInsert": {
                "id": new_id(),
                "workspace_id": ctx.workspace.id,
                "month": input.month,
            },
        },
        upsert=True,
    )
    doc = await db.month_metrics.find_one(
        {"workspace_id": ctx.workspace.id, "month": input.month}, {"_id": 0}
    )
    return m.MonthMetrics(**doc)


@router.get("/unit-economics", response_model=m.UnitEconomics)
async def unit_economics(ctx: Ctx = Depends(get_ctx)):
    metrics = {
        d["month"]: d
        for d in await db.month_metrics.find({"workspace_id": ctx.workspace.id}, {"_id": 0}).to_list(200)
    }

    costs_by_month: dict[str, float] = defaultdict(float)
    async for d in db.cost_records.find(
        {"workspace_id": ctx.workspace.id}, {"_id": 0, "date": 1, "amount": 1}
    ):
        costs_by_month[str(d["date"])[:7]] += float(d["amount"])

    months: list[m.UnitMonth] = []
    for mk in month_keys(__import__("datetime").date.today(), 13):
        cost = round(costs_by_month.get(mk, 0.0), 2)
        mtd = metrics.get(mk)
        revenue = float(mtd["revenue"]) if mtd else None
        customers = int(mtd["active_customers"]) if mtd else None
        transactions = int(mtd["transactions"]) if mtd else None
        cpc = round(cost / customers, 2) if mtd and customers and customers > 0 else None
        cpt = round(cost / transactions, 4) if mtd and transactions and transactions > 0 else None
        margin = round((revenue - cost) / revenue * 100, 1) if revenue and revenue > 0 else None
        months.append(m.UnitMonth(
            month=mk, cost=cost, revenue=revenue,
            active_customers=customers, transactions=transactions,
            cost_per_customer=cpc, cost_per_transaction=cpt,
            gross_margin_pct=margin,
        ))

    latest = next((u for u in reversed(months) if u.revenue is not None), None)
    return m.UnitEconomics(months=months, latest=latest)
