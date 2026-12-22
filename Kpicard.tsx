import type { ReactNode } from "react";
import { ArrowDownRight, ArrowUpRight } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface KpiCardProps {
  label: string;
  value: string;
  delta?: number | null;
  deltaLabel?: string;
  sub?: string;
  icon?: ReactNode;
  // for spend-like metrics a negative delta is good news
  invertDelta?: boolean;
  testid: string;
}

// Compact metric card: current value, delta badge, sub-text.
export default function KpiCard({
  label,
  value,
  delta,
  deltaLabel,
  sub,
  icon,
  invertDelta,
  testid,
}: KpiCardProps) {
  const hasDelta = delta !== null && delta !== undefined;
  const good = hasDelta ? (invertDelta ? delta < 0 : delta > 0) : null;
  return (
    <Card
      data-testid={testid}
      className="border-slate-200 shadow-xs transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md"
    >
      <CardContent className="px-5">
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs font-medium tracking-wide text-slate-500 uppercase">{label}</p>
          {icon && <span className="text-slate-400">{icon}</span>}
        </div>
        <div className="mt-2 flex items-baseline gap-2">
          <p className="font-heading text-2xl font-bold tracking-tight text-slate-900 tabular-nums">
            {value}
          </p>
          {hasDelta && (
            <span
              className={cn(
                "inline-flex items-center gap-0.5 rounded-full px-1.5 py-0.5 text-xs font-medium",
                good === null
                  ? "bg-slate-100 text-slate-600"
                  : good
                    ? "bg-emerald-50 text-emerald-700"
                    : "bg-red-50 text-red-700",
              )}
              data-testid={`${testid}-delta`}
            >
              {delta > 0 ? (
                <ArrowUpRight className="size-3" />
              ) : delta < 0 ? (
                <ArrowDownRight className="size-3" />
              ) : null}
              {deltaLabel ?? `${delta > 0 ? "+" : ""}${delta.toFixed(1)}%`}
            </span>
          )}
        </div>
        {sub && <p className="mt-1 text-xs text-slate-500">{sub}</p>}
      </CardContent>
    </Card>
  );
}
