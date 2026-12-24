import { Cell, Pie, PieChart, ResponsiveContainer } from "@/lib/recharts";
import { Tooltip } from "@/lib/recharts";
import type { ProviderShare } from "@/lib/types";
import { fmtUSD, fmtUSDCompact } from "@/lib/format";

export const PROVIDER_COLORS: Record<string, string> = {
  aws: "#FF9900",
  gcp: "#4285F4",
  azure: "#0089D6",
  k8s: "#326CE5",
  openai: "#10A37F",
  other: "#94A3B8",
};

export function providerColor(name: string): string {
  return PROVIDER_COLORS[name.toLowerCase()] ?? "#64748B";
}

interface Props {
  data: ProviderShare[];
}

// Donut of spend by cloud provider with an HTML legend (color dots + amounts).
export default function ProviderDonutChart({ data }: Props) {
  const total = data.reduce((s, d) => s + d.amount, 0);

  return (
    <div data-testid="provider-donut-chart">
      <div className="relative h-56 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="amount"
              nameKey="provider"
              innerRadius="62%"
              outerRadius="88%"
              paddingAngle={2}
              strokeWidth={0}
            >
              {data.map((d) => (
                <Cell key={d.provider} fill={providerColor(d.provider)} />
              ))}
            </Pie>
            <Tooltip
              formatter={(value: number, name: string) => [fmtUSD(value), name.toUpperCase()]}
              contentStyle={{
                borderRadius: 12,
                border: "1px solid #E2E8F0",
                boxShadow: "0 4px 12px rgba(15, 23, 42, 0.06)",
                fontSize: 13,
              }}
            />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <p className="text-xs text-slate-500">Trailing 3 months</p>
          <p className="font-heading text-xl font-bold text-slate-900 tabular-nums">
            {fmtUSDCompact(total)}
          </p>
        </div>
      </div>
      <ul className="mt-4 grid grid-cols-2 gap-2">
        {data.map((d) => (
          <li
            key={d.provider}
            className="flex items-center justify-between gap-2 text-sm"
            data-testid={`provider-legend-${d.provider}`}
          >
            <span className="flex items-center gap-2 text-slate-600">
              <span
                className="size-2.5 rounded-full"
                style={{ backgroundColor: providerColor(d.provider) }}
                aria-hidden
              />
              <span className="uppercase">{d.provider}</span>
            </span>
            <span className="font-medium text-slate-900 tabular-nums">
              {total > 0 ? `${Math.round((d.amount / total) * 100)}%` : "—"}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
