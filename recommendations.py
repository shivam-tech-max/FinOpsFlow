"""Savings recommendations: a rule-based engine over the workspace's own cost
history. Rules fire on real data (compute share, storage tiers, egress, sustained
growth, concentration) and results persist so Apply/Dismiss state survives."""

from collections import defaultdict
from datetime import date

from fastapi import APIRouter, Depends, HTTPException

from lib.bootstrap import month_keys, new_id, utcnow_iso
from lib.ctx import Ctx, get_ctx
from lib.db import db
from models import models as m

router = APIRouter()

COMPUTE_KEYS = ("ec2", "eks", "kubernetes", "compute engine", "virtual machines", "lambda")
STORAGE_KEYS = ("s3", "storage", "blob")
EGRESS_KEYS = ("cloudfront", "data transfer", "egress", "nat gateway")


def _impact(savings: float) -> str:
    if savings > 1500:
        return "high"
    if savings > 500:
        return "medium"
    return "low"


def run_engine(records: list[dict], today: date) -> list[dict]:
    months3 = month_keys(today, 4)[:-1]  # last 3 full months, oldest first
    cur = months3[-1]

    svc_month: dict[tuple[str, str], float] = defaultdict(float)
    total3 = 0.0
    for d in records:
        mk = str(d["date"])[:7]
        if mk in months3:
            svc_month[(d["service"], mk)] += float(d["amount"])
            total3 += float(d["amount"])

    services = sorted({s for s, _ in svc_month})
    recs: list[dict] = []

    for svc in services:
        m1 = svc_month.get((svc, months3[0]), 0.0)
        m2 = svc_month.get((svc, months3[1]), 0.0)
        m3 = svc_month.get((svc, months3[2]), 0.0)
        avg3 = (m1 + m2 + m3) / 3
        s = svc.lower()

        if any(k in s for k in COMPUTE_KEYS) and avg3 > 400:
            recs.append({
                "key": f"rightsizing-{svc}",
                "title": f"Convert {svc} to Savings Plans / Reserved Instances",
                "category": "Commitment discount",
                "description": f"{svc} averaged ${avg3:,.0f}/month over the last 3 months of steady compute. "
                               f"A 1-year commitment typically cuts on-demand rates by ~18%.",
                "estimated_savings": round(avg3 * 0.18, 2),
            })
        if any(k in s for k in STORAGE_KEYS) and avg3 > 250:
            recs.append({
                "key": f"lifecycle-{svc}",
                "title": f"Apply lifecycle tiering to {svc}",
                "category": "Storage",
                "description": f"{svc} holds ${avg3:,.0f}/month of storage. Moving infrequently-accessed "
                               f"objects to cold tiers and expiring stale data saves ~25%.",
                "estimated_savings": round(avg3 * 0.25, 2),
            })
        if any(k in s for k in EGRESS_KEYS) and avg3 > 200:
            recs.append({
                "key": f"egress-{svc}",
                "title": f"Optimize egress on {svc}",
                "category": "Network",
                "description": f"{svc} averaged ${avg3:,.0f}/month. CDN caching and compression "
                               f"typically trims transfer charges by ~15%.",
                "estimated_savings": round(avg3 * 0.15, 2),
            })
        if m1 > 0 and m2 > 0:
            g1 = (m2 - m1) / m1
            g2 = (m3 - m2) / m2
            if g1 > 0.35 and g2 > 0.35:
                recs.append({
                    "key": f"growth-{svc}",
                    "title": f"Investigate sustained growth in {svc}",
                    "category": "Anomaly",
                    "description": f"{svc} grew {(g1 * 100):.0f}% then {(g2 * 100):.0f}% month-over-month "
                                   f"(now ${m3:,.0f}/month). Tag owners and confirm the workload is intentional.",
                    "estimated_savings": round(max(m3 - m1, 0.0), 2),
                })

    if total3 > 2000 and services:
        top = max(services, key=lambda s: sum(svc_month.get((s, mk), 0.0) for mk in months3))
        top_amt = sum(svc_month.get((top, mk), 0.0) for mk in months3)
        if top_amt / total3 > 0.4:
            recs.append({
                "key": "concentration-edp",
                "title": f"Negotiate committed pricing — {top} is {top_amt / total3 * 100:.0f}% of spend",
                "category": "Negotiation",
                "description": f"A single service holds {top_amt / total3 * 100:.0f}% of your 3-month spend. "
                               f"Vendors discount concentrated, committed workloads — an EDP/private pricing "
                               f"agreement typically yields 4-8%.",
                "estimated_savings": round(total3 * 0.04, 2),
            })

    for r in recs:
        r["impact"] = _impact(r["estimated_savings"])
        r["estimated_savings"] = round(r["estimated_savings"], 2)
    recs.sort(key=lambda r: r["estimated_savings"], reverse=True)
    return recs


@router.get("/recommendations", response_model=m.RecommendationList)
async def list_recommendations(ctx: Ctx = Depends(get_ctx)):
    records = await db.cost_records.find(
        {"workspace_id": ctx.workspace.id}, {"_id": 0, "date": 1, "service": 1, "amount": 1}
    ).to_list(200000)

    for r in run_engine(records, date.today()):
        await db.recommendations.update_one(
            {"workspace_id": ctx.workspace.id, "key": r["key"]},
            {
                "$set": {
                    "title": r["title"],
                    "category": r["category"],
                    "description": r["description"],
                    "estimated_savings": r["estimated_savings"],
                    "impact": r["impact"],
                },
                "$setOnInsert": {
                    "id": new_id(),
                    "workspace_id": ctx.workspace.id,
                    "status": "open",
                    "created_at": utcnow_iso(),
                },
            },
            upsert=True,
        )

    docs = await db.recommendations.find({"workspace_id": ctx.workspace.id}, {"_id": 0}).to_list(200)
    docs.sort(key=lambda d: (0 if d["status"] == "open" else 1, -d["estimated_savings"]))
    return m.RecommendationList(items=[m.Recommendation(**d) for d in docs])


@router.patch("/recommendations/{rec_id}", response_model=m.Recommendation)
async def set_recommendation_status(rec_id: str, input: m.RecommendationStatus, ctx: Ctx = Depends(get_ctx)):
    doc = await db.recommendations.find_one_and_update(
        {"id": rec_id, "workspace_id": ctx.workspace.id},
        {"$set": {"status": input.status}},
        return_document=True,  # pymongo ReturnDocument.AFTER
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    return m.Recommendation(**doc)
