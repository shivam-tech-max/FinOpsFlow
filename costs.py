"""Cost records: manual entry, CSV bill import, facets, and the dashboard summary."""

import csv
import io
from collections import defaultdict
from datetime import date, datetime

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile

from lib.bootstrap import month_keys, new_id, utcnow_iso
from lib.ctx import Ctx, get_ctx
from lib.db import db
from models import models as m

router = APIRouter()

MAX_CSV_BYTES = 10 * 1024 * 1024

# Canonical column -> accepted header spellings (normalized).
COLUMN_ALIASES: dict[str, set[str]] = {
    "date": {"date", "usage_date", "usagestartdate", "day", "invoice_date",
             "usage_start_date", "line_item_usage_start_date"},
    "provider": {"provider", "cloud", "vendor", "platform", "cloud_provider"},
    "service": {"service", "servicename", "service_name", "product", "productname",
                "product_name", "product_servicename"},
    "region": {"region", "location", "zone", "availability_zone", "region_code"},
    "amount": {"amount", "cost", "unblended_cost", "blended_cost", "amortized_cost",
               "total_cost", "totalcost", "charges", "charge", "spend"},
}


def _norm(header: str) -> str:
    return header.strip().lower().replace(" ", "_").replace("-", "_")


def _map_headers(fieldnames: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for raw in fieldnames:
        n = _norm(raw)
        for target, aliases in COLUMN_ALIASES.items():
            if n in aliases and target not in mapping:
                mapping[raw] = target
    return mapping


def _parse_date(v: str) -> str | None:
    v = v.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d-%m-%Y", "%Y/%m/%d", "%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(v, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def _parse_amount(v: str) -> float | None:
    v = v.strip().replace("$", "").replace(",", "").replace(" ", "")
    if not v:
        return None
    try:
        amt = float(v)
    except ValueError:
        return None
    return amt if amt >= 0 else None


async def _scoped_sum(workspace_id: str, query: dict) -> float:
    q = {"workspace_id": workspace_id, **query}
    pipeline = [{"$match": q}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]
    rows = await db.cost_records.aggregate(pipeline).to_list(1)
    return round(rows[0]["total"], 2) if rows else 0.0


@router.get("/costs", response_model=m.CostList)
async def list_costs(
    ctx: Ctx = Depends(get_ctx),
    provider: str | None = None,
    service: str | None = None,
    region: str | None = None,
    date_from: str | None = Query(None, alias="from", pattern=m.DATE_RE),
    date_to: str | None = Query(None, alias="to", pattern=m.DATE_RE),
    limit: int = Query(200, ge=1, le=1000),
):
    query: dict = {"workspace_id": ctx.workspace.id}
    if provider:
        query["provider"] = provider
    if service:
        query["service"] = service
    if region:
        query["region"] = region
    if date_from or date_to:
        rng: dict = {}
        if date_from:
            rng["$gte"] = date_from
        if date_to:
            rng["$lte"] = date_to
        query["date"] = rng

    total = await db.cost_records.count_documents(query)
    docs = await db.cost_records.find(query, {"_id": 0}).sort("date", -1).limit(limit).to_list(limit)
    sum_amount = await _scoped_sum(ctx.workspace.id, {k: v for k, v in query.items() if k != "workspace_id"})
    return m.CostList(
        items=[m.CostRecord(**d) for d in docs],
        total=total,
        sum_amount=sum_amount,
    )


@router.post("/costs", response_model=m.CostRecord, status_code=201)
async def create_cost(input: m.CostCreate, ctx: Ctx = Depends(get_ctx)):
    rec = m.CostRecord(
        workspace_id=ctx.workspace.id,
        created_at=utcnow_iso(),
        **input.model_dump(),
    )
    await db.cost_records.insert_one(dict(rec.model_dump()))
    return rec


@router.delete("/costs/{record_id}", status_code=204)
async def delete_cost(record_id: str, ctx: Ctx = Depends(get_ctx)):
    res = await db.cost_records.delete_one({"id": record_id, "workspace_id": ctx.workspace.id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Cost record not found")


@router.get("/costs/facets", response_model=m.Facets)
async def cost_facets(ctx: Ctx = Depends(get_ctx)):
    scope = {"workspace_id": ctx.workspace.id}
    return m.Facets(
        providers=sorted(await db.cost_records.distinct("provider", scope)),
        services=sorted(await db.cost_records.distinct("service", scope)),
        regions=sorted(await db.cost_records.distinct("region", scope)),
    )


@router.post("/costs/import", response_model=m.ImportResult)
async def import_costs(file: UploadFile = File(...), ctx: Ctx = Depends(get_ctx)):
    data = await file.read()
    if len(data) > MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail="CSV larger than 10 MB")

    text = data.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=422, detail="CSV has no header row")

    mapping = _map_headers(reader.fieldnames)
    missing = [c for c in ("date", "amount") if c not in mapping.values()]
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"CSV is missing required column(s): {', '.join(missing)}. "
                   f"Expected headers like date, provider, service, region, amount.",
        )

    import_id = new_id()
    docs: list[dict] = []
    errors: list[str] = []
    failed = 0

    for line_no, row in enumerate(reader, start=2):
        vals = {target: (row.get(raw) or "").strip() for raw, target in mapping.items()}
        if not any(vals.values()):
            continue  # fully blank line
        d = _parse_date(vals.get("date", ""))
        amt = _parse_amount(vals.get("amount", ""))
        if d is None or amt is None:
            failed += 1
            if len(errors) < 10:
                errors.append(f"line {line_no}: invalid {'date' if d is None else 'amount'} value")
            continue
        docs.append({
            "id": new_id(),
            "workspace_id": ctx.workspace.id,
            "provider": (vals.get("provider") or "other").lower()[:40],
            "service": (vals.get("service") or "Other")[:80],
            "region": (vals.get("region") or "unknown")[:60],
            "date": d,
            "amount": amt,
            "currency": "USD",
            "source": "csv",
            "import_id": import_id,
            "created_at": utcnow_iso(),
        })

    for i in range(0, len(docs), 1000):
        await db.cost_records.insert_many([dict(d) for d in docs[i:i + 1000]])

    result = {
        "id": import_id,
        "workspace_id": ctx.workspace.id,
        "filename": file.filename or "upload.csv",
        "imported": len(docs),
        "failed": failed,
        "created_by": ctx.user_id,
        "created_at": utcnow_iso(),
    }
    await db.csv_imports.insert_one(dict(result))
    return m.ImportResult(id=import_id, imported=len(docs), failed=failed, errors=errors)


@router.get("/costs/summary", response_model=m.Summary)
async def cost_summary(ctx: Ctx = Depends(get_ctx)):
    today = date.today()
    cur = today.strftime("%Y-%m")
    prev = month_keys(today, 2)[0]
    months = month_keys(today, 13)  # 12 full months + current partial
    prev3 = months[-4:-1]  # last 3 full months

    by_month: dict[str, float] = {mk: 0.0 for mk in months}
    by_provider: dict[str, float] = defaultdict(float)
    by_service: dict[str, float] = defaultdict(float)
    svc_month: dict[tuple[str, str], float] = defaultdict(float)
    mtd = prev_mtd = 0.0
    total_records = 0

    async for d in db.cost_records.find(
        {"workspace_id": ctx.workspace.id}, {"_id": 0, "date": 1, "provider": 1, "service": 1, "amount": 1}
    ):
        amount = float(d["amount"])
        mk = str(d["date"])[:7]
        total_records += 1
        if mk in by_month:
            by_month[mk] += amount
        if mk == cur:
            mtd += amount
        if mk in prev3:
            by_provider[d["provider"]] += amount
            by_service[d["service"]] += amount
            svc_month[(d["service"], mk)] += amount

    # month-to-date vs the same number of days last month
    prev_mtd = 0.0
    cutoff = f"{today.day:02d}"
    async for d in db.cost_records.find(
        {"workspace_id": ctx.workspace.id, "date": {"$gte": f"{prev}-01", "$lte": f"{prev}-{cutoff}"}},
        {"_id": 0, "service": 1, "amount": 1},
    ):
        prev_mtd += float(d["amount"])
    mtd = round(mtd, 2)
    prev_mtd = round(prev_mtd, 2)

    full_month_totals = {mk: by_month[mk] for mk in prev3}
    forecast_month = round(sum(full_month_totals.values()) / max(len(full_month_totals), 1), 2)
    last_month_spend = round(by_month[prev], 2)
    mtd_delta_pct = round((mtd - prev_mtd) / prev_mtd * 100, 1) if prev_mtd > 0 else None

    top_service = max(by_service, key=by_service.get) if by_service else "—"

    # current-MTD top services with delta vs the same period last month
    cur_mtd_by_svc: dict[str, float] = defaultdict(float)
    async for d in db.cost_records.find(
        {"workspace_id": ctx.workspace.id, "date": {"$gte": f"{cur}-01", "$lte": today.isoformat()}},
        {"_id": 0, "service": 1, "amount": 1},
    ):
        cur_mtd_by_svc[d["service"]] += float(d["amount"])
    prev_mtd_by_svc: dict[str, float] = defaultdict(float)
    cutoff = f"{today.day:02d}"
    async for d in db.cost_records.find(
        {"workspace_id": ctx.workspace.id, "date": {"$gte": f"{prev}-01", "$lte": f"{prev}-{cutoff}"}},
        {"_id": 0, "service": 1, "amount": 1},
    ):
        prev_mtd_by_svc[d["service"]] += float(d["amount"])

    top_services = []
    for svc, amt in sorted(cur_mtd_by_svc.items(), key=lambda kv: kv[1], reverse=True)[:6]:
        base = prev_mtd_by_svc.get(svc, 0.0)
        delta = round((amt - base) / base * 100, 1) if base > 0 else None
        top_services.append(m.ServiceSpend(service=svc, amount=round(amt, 2), delta_pct=delta))

    return m.Summary(
        mtd_spend=mtd,
        prev_mtd=prev_mtd,
        mtd_delta_pct=mtd_delta_pct,
        forecast_month=forecast_month,
        last_month_spend=last_month_spend,
        top_service=top_service,
        by_provider=sorted(
            [m.ProviderShare(provider=p, amount=round(a, 2)) for p, a in by_provider.items()],
            key=lambda x: x.amount, reverse=True,
        ),
        by_month=[m.MonthSpend(month=mk, amount=round(by_month[mk], 2), partial=(mk == cur)) for mk in months],
        top_services=top_services,
        total_records=total_records,
    )
