import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "motion/react";
import { Loader2, Pencil } from "lucide-react";
import { toast } from "sonner";
import { apiGet, apiPut } from "@/lib/api";
import type { MetricsUpsert, UnitEconomics } from "@/lib/types";
import { fmtUSD, fmtUSDCompact, monthLabel } from "@/lib/format";
import KpiCard from "@/components/dashboard/KpiCard";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Bar,
  ComposedChart,
  Line,
  ResponsiveContainer,
  XAxis,
  YAxis,
} from "@/lib/recharts";
import { Tooltip } from "@/lib/recharts";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

interface EditState {
  month: string;
  revenue: string;
  active_customers: string;
  transactions: string;
}

export default function UnitEconomics() {
  const qc = useQueryClient();
  const [editing, setEditing] = useState<EditState | null>(null);

  const ue = useQuery({
    queryKey: ["unit-economics"],
    queryFn: () => apiGet<UnitEconomics>("/unit-economics"),
  });

  const upsert = useMutation({
    mutationFn: (input: MetricsUpsert) => apiPut("/metrics", input),
    onSuccess: () => {
      void qc.invalidateQueries();
      setEditing(null);
      toast.success("Business metrics saved");
    },
    onError: () => toast.error("Could not save the metrics"),
  });

  const latest = ue.data?.latest;
  const chartData = (ue.data?.months ?? []).map((m) => ({
    month: m.month,
    cost: m.cost,
    revenue: m.revenue,
    margin: m.gross_margin_pct,
  }));

  const openEdit = (month: string) => {
    const m = ue.data?.months.find((x) => x.month === month);
    setEditing({
      month,
      revenue: m?.revenue != null ? String(m.revenue) : "",
      active_customers: m?.active_customers != null ? String(m.active_customers) : "",
      transactions: m?.transactions != null ? String(m.transactions) : "",
    });
  };

  const submit = () => {
    if (!editing) return;
    upsert.mutate({
      month: editing.month,
      revenue: Number(editing.revenue || 0),
      active_customers: Number(editing.active_customers || 0),
      transactions: Number(editing.transactions || 0),
    });
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: "easeOut" }}
      className="space-y-6"
      data-testid="unit-economics-page"
    >
      <div>
        <h1 className="font-heading text-2xl font-bold tracking-tight text-slate-900">
          Unit Economics
        </h1>
        <p className="text-sm text-slate-500">
          Cloud cost joined with business inputs — {latest ? `latest: ${monthLabel(latest.month)}` : "add metrics to begin"}
        </p>
      </div>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          testid="kpi-cost-per-customer"
          label="Cost per customer"
          value={latest?.cost_per_customer != null ? fmtUSD(latest.cost_per_customer) : "—"}
          sub="cloud cost ÷ active customers"
        />
        <KpiCard
          testid="kpi-cost-per-transaction"
          label="Cost per transaction"
          value={latest?.cost_per_transaction != null ? `$${latest.cost_per_transaction.toFixed(4)}` : "—"}
          sub="cloud cost ÷ transactions"
        />
        <KpiCard
          testid="kpi-gross-margin"
          label="Gross margin"
          value={latest?.gross_margin_pct != null ? `${latest.gross_margin_pct.toFixed(1)}%` : "—"}
          sub="(revenue − cloud cost) ÷ revenue"
        />
        <KpiCard
          testid="kpi-monthly-revenue"
          label="Revenue"
          value={latest?.revenue != null ? fmtUSD(latest.revenue, 0) : "—"}
          sub="business input for the month"
        />
      </div>

      <Card className="border-slate-200 shadow-xs" data-testid="ue-chart-card">
        <CardHeader>
          <CardTitle className="font-heading">Cost vs revenue vs margin</CardTitle>
          <CardDescription>13-month view; months without business inputs show cost only</CardDescription>
        </CardHeader>
        <CardContent>
          {ue.isPending ? (
            <div
              className="flex h-72 w-full items-center justify-center rounded-xl bg-slate-100 text-slate-400"
              data-testid="ue-loading"
            >
              <Loader2 className="size-5 animate-spin" />
            </div>
          ) : ue.isError ? (
            <p className="py-10 text-center text-sm text-slate-500" data-testid="ue-error">
              Couldn't load unit economics — try again shortly.
            </p>
          ) : (
            <div className="h-72 w-full" data-testid="unit-economics-chart">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={chartData} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                  <XAxis
                    dataKey="month"
                    tickFormatter={(v: string) => monthLabel(v).split(" ")[0]}
                    tick={{ fontSize: 11, fill: "#64748B" }}
                    axisLine={{ stroke: "#E2E8F0" }}
                    tickLine={false}
                  />
                  <YAxis
                    yAxisId="usd"
                    tickFormatter={(v: number) => fmtUSDCompact(v)}
                    tick={{ fontSize: 12, fill: "#64748B" }}
                    axisLine={false}
                    tickLine={false}
                    width={64}
                  />
                  <YAxis
                    yAxisId="pct"
                    orientation="right"
                    tickFormatter={(v: number) => `${v}%`}
                    tick={{ fontSize: 12, fill: "#B45309" }}
                    axisLine={false}
                    tickLine={false}
                    width={44}
                  />
                  <Tooltip
                    formatter={(value: number, name: string) =>
                      name === "Gross margin %" ? [`${value}%`, name] : [fmtUSD(value), name]
                    }
                    labelFormatter={(label: string) => monthLabel(label)}
                    contentStyle={{
                      borderRadius: 12,
                      border: "1px solid #E2E8F0",
                      boxShadow: "0 4px 12px rgba(15, 23, 42, 0.06)",
                      fontSize: 13,
                    }}
                  />
                  <Bar yAxisId="usd" dataKey="revenue" name="Revenue" fill="#10B981" radius={[6, 6, 0, 0]} barSize={14} />
                  <Bar yAxisId="usd" dataKey="cost" name="Cloud cost" fill="#2563EB" radius={[6, 6, 0, 0]} barSize={14} />
                  <Line
                    yAxisId="pct"
                    type="monotone"
                    dataKey="margin"
                    name="Gross margin %"
                    stroke="#F59E0B"
                    strokeWidth={2}
                    dot={false}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="border-slate-200 shadow-xs" data-testid="ue-table-card">
        <CardHeader>
          <CardTitle className="font-heading">Monthly detail</CardTitle>
          <CardDescription>
            Edit the business inputs for any month — unit costs recompute instantly
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="overflow-hidden rounded-xl border border-slate-200" data-testid="metrics-table">
            <Table>
              <TableHeader>
                <TableRow className="bg-slate-50/80">
                  <TableHead>Month</TableHead>
                  <TableHead className="text-right">Revenue</TableHead>
                  <TableHead className="text-right">Customers</TableHead>
                  <TableHead className="text-right">Transactions</TableHead>
                  <TableHead className="text-right">Cloud cost</TableHead>
                  <TableHead className="text-right">Cost / customer</TableHead>
                  <TableHead className="text-right">Margin</TableHead>
                  <TableHead className="w-12" aria-label="Actions" />
                </TableRow>
              </TableHeader>
              <TableBody>
                {(ue.data?.months ?? []).slice().reverse().map((m) => (
                  <TableRow key={m.month} data-testid={`metrics-row-${m.month}`}>
                    <TableCell className="font-medium">{monthLabel(m.month)}</TableCell>
                    <TableCell className="text-right tabular-nums">
                      {m.revenue != null ? fmtUSD(m.revenue, 0) : "—"}
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {m.active_customers ?? "—"}
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {m.transactions?.toLocaleString() ?? "—"}
                    </TableCell>
                    <TableCell className="text-right tabular-nums">{fmtUSD(m.cost)}</TableCell>
                    <TableCell className="text-right tabular-nums">
                      {m.cost_per_customer != null ? fmtUSD(m.cost_per_customer) : "—"}
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {m.gross_margin_pct != null ? `${m.gross_margin_pct.toFixed(1)}%` : "—"}
                    </TableCell>
                    <TableCell>
                      <Button
                        variant="ghost"
                        size="icon-xs"
                        aria-label={`Edit metrics for ${monthLabel(m.month)}`}
                        data-testid={`edit-metrics-${m.month}`}
                        onClick={() => openEdit(m.month)}
                      >
                        <Pencil className="size-3.5" />
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>

      <Dialog open={editing !== null} onOpenChange={(o) => !o && setEditing(null)}>
        <DialogContent data-testid="metrics-dialog" className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>Business metrics — {editing ? monthLabel(editing.month) : ""}</DialogTitle>
            <DialogDescription>
              These inputs join with actual cloud cost to compute your unit economics.
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-2">
            <div className="grid gap-1.5">
              <Label htmlFor="metrics-revenue">Revenue (USD)</Label>
              <Input
                id="metrics-revenue"
                type="number"
                min="0"
                value={editing?.revenue ?? ""}
                onChange={(e) => setEditing((s) => (s ? { ...s, revenue: e.target.value } : s))}
                data-testid="metrics-revenue-input"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="grid gap-1.5">
                <Label htmlFor="metrics-customers">Active customers</Label>
                <Input
                  id="metrics-customers"
                  type="number"
                  min="0"
                  value={editing?.active_customers ?? ""}
                  onChange={(e) =>
                    setEditing((s) => (s ? { ...s, active_customers: e.target.value } : s))
                  }
                  data-testid="metrics-customers-input"
                />
              </div>
              <div className="grid gap-1.5">
                <Label htmlFor="metrics-transactions">Transactions</Label>
                <Input
                  id="metrics-transactions"
                  type="number"
                  min="0"
                  value={editing?.transactions ?? ""}
                  onChange={(e) =>
                    setEditing((s) => (s ? { ...s, transactions: e.target.value } : s))
                  }
                  data-testid="metrics-transactions-input"
                />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button
              data-testid="metrics-save"
              disabled={upsert.isPending || !editing?.revenue}
              onClick={submit}
            >
              {upsert.isPending ? (
                <>
                  <Loader2 className="size-4 animate-spin" />
                  Saving…
                </>
              ) : (
                "Save metrics"
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </motion.div>
  );
}
