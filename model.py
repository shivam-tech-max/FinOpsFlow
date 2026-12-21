"""Pydantic v2 request/response models. Hand-mirror each of these in
frontend/src/lib/types.ts — nothing infers across the HTTP boundary."""

import uuid

from pydantic import BaseModel, Field

DATE_RE = r"^\d{4}-\d{2}-\d{2}$"
MONTH_RE = r"^\d{4}-\d{2}$"


def new_id() -> str:
    return str(uuid.uuid4())


# --- workspaces -----------------------------------------------------------

class Workspace(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str
    owner_id: str
    created_at: str


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class WorkspaceList(BaseModel):
    workspaces: list[Workspace]
    active_id: str


# --- cost records -----------------------------------------------------------

class CostRecord(BaseModel):
    id: str = Field(default_factory=new_id)
    workspace_id: str
    provider: str
    service: str
    region: str
    date: str = Field(pattern=DATE_RE)
    amount: float = Field(ge=0)
    currency: str = "USD"
    source: str = "manual"  # seed | manual | csv
    import_id: str | None = None
    created_at: str


class CostCreate(BaseModel):
    provider: str = Field(min_length=1, max_length=40)
    service: str = Field(min_length=1, max_length=80)
    region: str = Field(default="unknown", max_length=60)
    date: str = Field(pattern=DATE_RE)
    amount: float = Field(ge=0)


class CostList(BaseModel):
    items: list[CostRecord]
    total: int
    sum_amount: float


class Facets(BaseModel):
    providers: list[str]
    services: list[str]
    regions: list[str]


class ProviderShare(BaseModel):
    provider: str
    amount: float


class MonthSpend(BaseModel):
    month: str
    amount: float
    partial: bool = False


class ServiceSpend(BaseModel):
    service: str
    amount: float
    delta_pct: float | None = None


class Summary(BaseModel):
    mtd_spend: float
    prev_mtd: float
    mtd_delta_pct: float | None = None
    forecast_month: float
    last_month_spend: float
    top_service: str
    by_provider: list[ProviderShare]
    by_month: list[MonthSpend]
    top_services: list[ServiceSpend]
    total_records: int


class ImportResult(BaseModel):
    id: str
    imported: int
    failed: int
    errors: list[str]


# --- budgets & alerts -------------------------------------------------------

class Budget(BaseModel):
    id: str = Field(default_factory=new_id)
    workspace_id: str
    name: str
    provider: str | None = None
    service: str | None = None
    monthly_amount: float = Field(gt=0)
    created_at: str


class BudgetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    provider: str | None = None
    service: str | None = None
    monthly_amount: float = Field(gt=0)


class BudgetWithActual(Budget):
    actual_mtd: float
    pct_used: float
    status: str  # ok | warning | over


class Alert(BaseModel):
    id: str
    type: str  # budget | anomaly
    severity: str  # info | warning | danger
    title: str
    message: str


class AlertList(BaseModel):
    alerts: list[Alert]


# --- unit economics ---------------------------------------------------------

class MonthMetrics(BaseModel):
    id: str = Field(default_factory=new_id)
    workspace_id: str
    month: str = Field(pattern=MONTH_RE)
    revenue: float = Field(ge=0)
    active_customers: int = Field(ge=0)
    transactions: int = Field(ge=0)
    updated_at: str


class MetricsUpsert(BaseModel):
    month: str = Field(pattern=MONTH_RE)
    revenue: float = Field(ge=0)
    active_customers: int = Field(ge=0)
    transactions: int = Field(ge=0)


class UnitMonth(BaseModel):
    month: str
    cost: float
    revenue: float | None = None
    active_customers: int | None = None
    transactions: int | None = None
    cost_per_customer: float | None = None
    cost_per_transaction: float | None = None
    gross_margin_pct: float | None = None


class UnitEconomics(BaseModel):
    months: list[UnitMonth]
    latest: UnitMonth | None = None


# --- recommendations --------------------------------------------------------

class Recommendation(BaseModel):
    id: str = Field(default_factory=new_id)
    workspace_id: str
    key: str
    title: str
    category: str
    description: str
    estimated_savings: float
    impact: str  # high | medium | low
    status: str  # open | applied | dismissed
    created_at: str


class RecommendationList(BaseModel):
    items: list[Recommendation]


class RecommendationStatus(BaseModel):
    status: str = Field(pattern=r"^(open|applied|dismissed)$")
