import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "motion/react";
import { Check, Lightbulb, Loader2, RotateCcw, Sparkles, X } from "lucide-react";
import { toast } from "sonner";
import { apiGet, apiPatch } from "@/lib/api";
import type { Recommendation, RecommendationList } from "@/lib/types";
import { fmtUSD } from "@/lib/format";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

const IMPACT_BADGE: Record<string, string> = {
  high: "border-red-100 bg-red-50 text-red-700",
  medium: "border-amber-100 bg-amber-50 text-amber-700",
  low: "border-blue-100 bg-blue-50 text-blue-700",
};

const STATUS_BADGE: Record<string, string> = {
  open: "border-blue-100 bg-blue-50 text-blue-700",
  applied: "border-emerald-100 bg-emerald-50 text-emerald-700",
  dismissed: "border-slate-200 bg-slate-100 text-slate-500",
};

export default function Recommendations() {
  const qc = useQueryClient();

  const recs = useQuery({
    queryKey: ["recommendations"],
    queryFn: () => apiGet<RecommendationList>("/recommendations"),
  });

  const setStatus = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      apiPatch<Recommendation>(`/recommendations/${id}`, { status }),
    onSuccess: () => {
      void qc.invalidateQueries();
      toast.success("Recommendation updated");
    },
    onError: () => toast.error("Could not update the recommendation"),
  });

  const items = recs.data?.items ?? [];
  const openSavings = items
    .filter((r) => r.status === "open")
    .reduce((s, r) => s + r.estimated_savings, 0);

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: "easeOut" }}
      className="space-y-6"
      data-testid="recommendations-page"
    >
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-heading text-2xl font-bold tracking-tight text-slate-900">
            Recommendations
          </h1>
          <p className="text-sm text-slate-500">
            Ranked by estimated monthly savings, computed from this workspace's own history
          </p>
        </div>
        <Badge
          variant="secondary"
          className="gap-1.5 border border-emerald-100 bg-emerald-50 px-3 py-1.5 text-sm text-emerald-700"
          data-testid="total-open-savings"
        >
          <Sparkles className="size-3.5" />
          {fmtUSD(openSavings, 0)}/mo identified
        </Badge>
      </div>

      {recs.isPending ? (
        <div
          className="flex h-40 items-center justify-center rounded-xl bg-slate-100 text-slate-400"
          data-testid="recommendations-loading"
        >
          <Loader2 className="size-5 animate-spin" />
        </div>
      ) : recs.isError ? (
        <p className="py-10 text-center text-sm text-slate-500" data-testid="recommendations-error">
          Couldn't load recommendations — try again shortly.
        </p>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center" data-testid="recommendations-empty">
          <Lightbulb className="mx-auto size-8 text-slate-300" />
          <p className="mt-3 text-sm text-slate-500">
            No recommendations yet — import a few months of bills and the engine will have
            material to work with.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          {items.map((r) => (
            <Card
              key={r.id}
              data-testid={`recommendation-card-${r.id}`}
              className={cn(
                "border-slate-200 shadow-xs transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md",
                r.status === "dismissed" && "opacity-60",
              )}
            >
              <CardContent className="px-5">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary" className="uppercase">{r.category}</Badge>
                    <span
                      className={cn(
                        "rounded-full border px-2 py-0.5 text-xs font-medium",
                        IMPACT_BADGE[r.impact] ?? IMPACT_BADGE.low,
                      )}
                    >
                      {r.impact} impact
                    </span>
                    <span
                      className={cn(
                        "rounded-full border px-2 py-0.5 text-xs font-medium",
                        STATUS_BADGE[r.status] ?? STATUS_BADGE.open,
                      )}
                      data-testid={`rec-status-${r.id}`}
                    >
                      {r.status}
                    </span>
                  </div>
                  <p className="whitespace-nowrap font-heading text-lg font-bold tabular-nums text-emerald-600" data-testid={`rec-savings-${r.id}`}>
                    {fmtUSD(r.estimated_savings, 0)}
                    <span className="text-xs font-normal text-slate-400">/mo</span>
                  </p>
                </div>
                <h3 className="mt-3 font-heading font-bold text-slate-900">{r.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{r.description}</p>
                <div className="mt-4 flex justify-end gap-2 border-t border-slate-100 pt-3">
                  {r.status === "open" ? (
                    <>
                      <Button
                        variant="outline"
                        size="sm"
                        data-testid={`rec-dismiss-${r.id}`}
                        onClick={() => setStatus.mutate({ id: r.id, status: "dismissed" })}
                      >
                        <X className="size-3.5" />
                        Dismiss
                      </Button>
                      <Button
                        size="sm"
                        data-testid={`rec-apply-${r.id}`}
                        disabled={setStatus.isPending}
                        onClick={() => setStatus.mutate({ id: r.id, status: "applied" })}
                      >
                        <Check className="size-3.5" />
                        Mark applied
                      </Button>
                    </>
                  ) : (
                    <Button
                      variant="ghost"
                      size="sm"
                      data-testid={`rec-reopen-${r.id}`}
                      onClick={() => setStatus.mutate({ id: r.id, status: "open" })}
                    >
                      <RotateCcw className="size-3.5" />
                      Re-open
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </motion.div>
  );
}
