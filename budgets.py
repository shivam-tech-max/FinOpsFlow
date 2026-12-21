"""Budgets: monthly targets scoped by provider/service, with MTD actuals."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException

from lib.bootstrap import utcnow_iso
from lib.ctx import Ctx, get_ctx
from lib.db import db
from models import models as m

router = APIRouter()


async def _actual_mtd(workspace_id: str, provider: str | None, service: str | None) -> float:
    today = date.today()
    q: dict = {
        "workspace_id": workspace_id,
        "date": {"$gte": f"{today.strftime('%Y-%m')}-01", "$lte": today.isoformat()},
    }
    if provider:
        q["provider"] = provider
    if service:
        q["service"] = service
    pipeline = [{"$match": q}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]
    rows = await db.cost_records.aggregate(pipeline).to_list(1)
    return round(rows[0]["total"], 2) if rows else 0.0


def _status(pct: float) -> str:
    if pct >= 100:
        return "over"
    if pct >= 80:
        return "warning"
    return "ok"


@router.get("/budgets", response_model=list[m.BudgetWithActual])
async def list_budgets(ctx: Ctx = Depends(get_ctx)):
    docs = await db.budgets.find({"workspace_id": ctx.workspace.id}, {"_id": 0}).sort("created_at", 1).to_list(200)
    out: list[m.BudgetWithActual] = []
    for b in docs:
        actual = await _actual_mtd(ctx.workspace.id, b.get("provider"), b.get("service"))
        pct = round(actual / b["monthly_amount"] * 100, 1) if b["monthly_amount"] > 0 else 0.0
        out.append(m.BudgetWithActual(**b, actual_mtd=actual, pct_used=pct, status=_status(pct)))
    return out


@router.post("/budgets", response_model=m.BudgetWithActual, status_code=201)
async def create_budget(input: m.BudgetCreate, ctx: Ctx = Depends(get_ctx)):
    doc = m.Budget(
        workspace_id=ctx.workspace.id,
        name=input.name.strip(),
        provider=(input.provider or None),
        service=(input.service or None),
        monthly_amount=input.monthly_amount,
        created_at=utcnow_iso(),
    )
    await db.budgets.insert_one(dict(doc.model_dump()))
    actual = await _actual_mtd(ctx.workspace.id, doc.provider, doc.service)
    pct = round(actual / doc.monthly_amount * 100, 1) if doc.monthly_amount > 0 else 0.0
    return m.BudgetWithActual(**doc.model_dump(), actual_mtd=actual, pct_used=pct, status=_status(pct))


@router.delete("/budgets/{budget_id}", status_code=204)
async def delete_budget(budget_id: str, ctx: Ctx = Depends(get_ctx)):
    res = await db.budgets.delete_one({"id": budget_id, "workspace_id": ctx.workspace.id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Budget not found")
