import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "motion/react";
import { Loader2, Plus, Target, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { apiDelete, apiGet, apiPost } from "@/lib/api";
import type { BudgetCreate, BudgetWithActual } from "@/lib/types";
import { fmtUSD } from "@/lib/format";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn } from "@/lib/utils";

const EMPTY_FORM: BudgetCreate = {
  name: "",
  provider: null,
  service: null,
  monthly_amount: 0,
};

const STATUS_BADGE: Record<string, { label: string; cls: string }> = {
  ok: { label: "On track", cls: "border-emerald-100 bg-emerald-50 text-emerald-700" },
  warning: { label: "80%+ used", cls: "border-amber-100 bg-amber-50 text-amber-700" },
  over: { label: "Over budget", cls: "border-red-100 bg-red-50 text-red-700" },
};

export default function Budgets() {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState<BudgetCreate>(EMPTY_FORM);

  const budgets = useQuery({
    queryKey: ["budgets"],
    queryFn: () => apiGet<BudgetWithActual[]>("/budgets"),
  });

  const facets = useQuery({
    queryKey: ["costs-facets"],
    queryFn: () => apiGet<{ providers: string[]; services: string[]; regions: string[] }>("/costs/facets"),
  });

  const create = useMutation({
    mutationFn: (input: BudgetCreate) => apiPost("/budgets", input),
    onSuccess: () => {
      void qc.invalidateQueries();
      setOpen(false);
      setForm(EMPTY_FORM);
      toast.success("Budget created");
    },
    onError: () => toast.error("Could not create the budget"),
  });

  const remove = useMutation({
    mutationFn: (id: string) => apiDelete(`/budgets/${id}`),
    onSuccess: () => {
      void qc.invalidateQueries();
      toast.success("Budget deleted");
    },
    onError: () => toast.error("Could not delete the budget"),
  });

  const items = budgets.data ?? [];

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: "easeOut" }}
      className="space-y-6"
      data-testid="budgets-page"
    >
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-heading text-2xl font-bold tracking-tight text-slate-900">Budgets</h1>
          <p className="text-sm text-slate-500">
            Monthly targets vs month-to-date spend — alerts fire at 80% and 100%
          </p>
        </div>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger
            render={
              <Button data-testid="create-budget-button">
                <Plus className="size-4" />
                New budget
              </Button>
            }
          />
          <DialogContent data-testid="create-budget-dialog" className="sm:max-w-md">
            <DialogHeader>
              <DialogTitle>Create a budget</DialogTitle>
              <DialogDescription>
                Scope it to a provider and/or service, or leave both open for company-wide.
              </DialogDescription>
            </DialogHeader>
            <div className="grid gap-4 py-2">
              <div className="grid gap-1.5">
                <Label htmlFor="budget-name">Name</Label>
                <Input
                  id="budget-name"
                  value={form.name}
                  onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                  placeholder="e.g. AWS production"
                  data-testid="budget-name-input"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="grid gap-1.5">
                  <Label htmlFor="budget-provider">Provider scope</Label>
                  <Select
                    value={form.provider ?? ""}
                    onValueChange={(v: string) =>
                      setForm((f) => ({ ...f, provider: v === "" ? null : v }))
                    }
                  >
                    <SelectTrigger id="budget-provider" data-testid="budget-provider-select">
                      <SelectValue>{form.provider ? form.provider.toUpperCase() : "All"}</SelectValue>
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="">All providers</SelectItem>
                      {(facets.data?.providers ?? ["aws", "gcp", "azure", "k8s"]).map((p) => (
                        <SelectItem key={p} value={p}>
                          {p.toUpperCase()}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="grid gap-1.5">
                  <Label htmlFor="budget-amount">Monthly limit (USD)</Label>
                  <Input
                    id="budget-amount"
                    type="number"
                    min="1"
                    value={form.monthly_amount === 0 ? "" : form.monthly_amount}
                    onChange={(e) =>
                      setForm((f) => ({ ...f, monthly_amount: Number(e.target.value || 0) }))
                    }
                    data-testid="budget-amount-input"
                  />
                </div>
              </div>
              <div className="grid gap-1.5">
                <Label htmlFor="budget-service">Service scope (optional)</Label>
                <Input
                  id="budget-service"
                  value={form.service ?? ""}
                  onChange={(e) =>
                    setForm((f) => ({ ...f, service: e.target.value === "" ? null : e.target.value }))
                  }
                  placeholder="Leave empty for all services"
                  data-testid="budget-service-input"
                />
              </div>
            </div>
            <DialogFooter>
              <Button
                data-testid="create-budget-submit"
                disabled={!form.name.trim() || form.monthly_amount <= 0 || create.isPending}
                onClick={() => create.mutate({ ...form, name: form.name.trim() })}
              >
                {create.isPending ? (
                  <>
                    <Loader2 className="size-4 animate-spin" />
                    Creating…
                  </>
                ) : (
                  "Create budget"
                )}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      {budgets.isPending ? (
        <div
          className="flex h-40 items-center justify-center rounded-xl bg-slate-100 text-slate-400"
          data-testid="budgets-loading"
        >
          <Loader2 className="size-5 animate-spin" />
        </div>
      ) : budgets.isError ? (
        <p className="py-10 text-center text-sm text-slate-500" data-testid="budgets-error">
          Couldn't load budgets — try again shortly.
        </p>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center" data-testid="budgets-empty">
          <Target className="mx-auto size-8 text-slate-300" />
          <p className="mt-3 text-sm text-slate-500">
            No budgets yet. Create one to start watching this month's spend.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {items.map((b) => {
            const badge = STATUS_BADGE[b.status] ?? STATUS_BADGE.ok;
            const width = Math.min(Math.max(b.pct_used, 0), 100);
            return (
              <Card
                key={b.id}
                data-testid={`budget-card-${b.id}`}
                className="border-slate-200 shadow-xs transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md"
              >
                <CardContent className="px-5">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-heading font-bold text-slate-900">{b.name}</p>
                      <div className="mt-1 flex flex-wrap gap-1.5">
                        <Badge variant="secondary" className="uppercase">
                          {b.provider ?? "all providers"}
                        </Badge>
                        {b.service && (
                          <Badge variant="secondary">{b.service}</Badge>
                        )}
                      </div>
                    </div>
                    <span
                      className={cn("rounded-full border px-2 py-0.5 text-xs font-medium", badge.cls)}
                      data-testid={`budget-status-${b.id}`}
                    >
                      {badge.label}
                    </span>
                  </div>

                  <div className="mt-4 flex items-baseline justify-between text-sm">
                    <span className="font-semibold tabular-nums text-slate-900" data-testid={`budget-actual-${b.id}`}>
                      {fmtUSD(b.actual_mtd)}
                    </span>
                    <span className="text-slate-500 tabular-nums">of {fmtUSD(b.monthly_amount, 0)}</span>
                  </div>
                  <div
                    className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100"
                    role="progressbar"
                    aria-valuenow={Math.round(b.pct_used)}
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-label={`${b.name} budget usage`}
                    data-testid={`budget-progress-${b.id}`}
                  >
                    <div
                      className={cn(
                        "h-full rounded-full transition-all duration-300",
                        b.status === "over"
                          ? "bg-red-500"
                          : b.status === "warning"
                            ? "bg-amber-500"
                            : "bg-emerald-500",
                      )}
                      style={{ width: `${width}%` }}
                    />
                  </div>
                  <p className="mt-1.5 text-xs text-slate-500 tabular-nums">
                    {b.pct_used.toFixed(0)}% of the monthly limit used
                  </p>

                  <div className="mt-4 flex justify-end border-t border-slate-100 pt-3">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-slate-400 hover:text-red-600"
                      data-testid={`budget-delete-${b.id}`}
                      onClick={() => remove.mutate(b.id)}
                    >
                      <Trash2 className="size-3.5" />
                      Delete
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </motion.div>
  );
}

