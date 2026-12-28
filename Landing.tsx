import { Link } from "react-router-dom";
import { Show } from "@clerk/react";
import {
  ArrowRight,
  BellRing,
  Check,
  Cloud,
  Gauge,
  Lightbulb,
  Zap,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

const HERO_TREND = [28, 31, 30, 34, 33, 37, 36, 41, 40, 45, 44, 48];

function HeroSparkline() {
  const w = 260;
  const h = 56;
  const max = Math.max(...HERO_TREND);
  const pts = HERO_TREND.map((v, i) => {
    const x = (i / (HERO_TREND.length - 1)) * w;
    const y = h - (v / max) * h * 0.9;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="h-14 w-full" aria-hidden>
      <polyline
        points={pts.join(" ")}
        fill="none"
        stroke="#2563EB"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

const FEATURES = [
  {
    span: "md:col-span-8",
    icon: Cloud,
    title: "Cost intelligence across every cloud",
    copy: "One ledger for AWS, GCP, Azure and Kubernetes spend. Import bills as CSV, add records by hand, and slice by provider, service, region or month — every number traced to its source row.",
    image:
      "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2NzF8MHwxfHNlYXJjaHwxfHxjbG91ZCUyMHNlcnZlciUyMHRlY2hub2xvZ3klMjBkYXRhJTIwY2VudGVyfGVufDB8fHx8MTc5Nzc3MjE3M3ww&ixlib=rb-4.1.0&q=85",
    testid: "feature-cost-intelligence",
  },
  {
    span: "md:col-span-4",
    icon: Gauge,
    title: "Unit economics engine",
    copy: "Join cloud cost with revenue, customers and transactions to see cost-per-customer, cost-per-transaction and gross margin — per month, with trends.",
    dark: true,
    testid: "feature-unit-economics",
  },
  {
    span: "md:col-span-4",
    icon: BellRing,
    title: "Budgets & alerts",
    copy: "Monthly budgets scoped to a provider or service. Alerts fire at 80% and 100%, and cost spikes are flagged automatically.",
    testid: "feature-budgets",
  },
  {
    span: "md:col-span-8",
    icon: Lightbulb,
    title: "Savings recommendations, computed from your own data",
    copy: "A rules engine reads your history and quantifies the moves that matter: commitment discounts, storage lifecycle tiering, egress optimization, runaway growth and vendor concentration — each with an estimated monthly saving.",
    testid: "feature-recommendations",
  },
];

const STEPS = [
  {
    n: "01",
    title: "Bring your bills in",
    copy: "Drag in a CSV export from AWS, GCP or Azure — or add records by hand. Historical data lands instantly.",
  },
  {
    n: "02",
    title: "See the real unit costs",
    copy: "Add monthly revenue, customers and transactions; FinOpsFlow computes cost-per-customer and margin per month.",
  },
  {
    n: "03",
    title: "Act on ranked savings",
    copy: "Budget alerts watch the month while the recommendations engine ranks where the next dollar of savings lives.",
  },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900" data-testid="landing-page">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-slate-200/70 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
          <Link to="/" className="flex items-center gap-2" data-testid="landing-logo">
            <span className="flex size-8 items-center justify-center rounded-lg bg-blue-600 text-white">
              <Zap className="size-4" />
            </span>
            <span className="font-heading text-lg font-bold tracking-tight">FinOpsFlow</span>
          </Link>
          <nav className="hidden items-center gap-8 text-sm text-slate-600 md:flex">
            <a href="#features" className="transition-colors hover:text-slate-900">Features</a>
            <a href="#how" className="transition-colors hover:text-slate-900">How it works</a>
            <a href="#pricing-cta" className="transition-colors hover:text-slate-900">Pricing</a>
          </nav>
          <div className="flex items-center gap-2">
            <Show when="signed-in">
              <Link to="/dashboard" data-testid="nav-open-dashboard">
                <Button className="gap-1.5">
                  Open dashboard
                  <ArrowRight className="size-4" />
                </Button>
              </Link>
            </Show>
            <Show when="signed-out">
              <Link
                to="/sign-in"
                data-testid="nav-sign-in"
                className="rounded-lg px-3 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100"
              >
                Sign in
              </Link>
              <Link to="/sign-up" data-testid="nav-get-started">
                <Button data-testid="nav-get-started-button" className="gap-1.5">
                  Get started
                  <ArrowRight className="size-4" />
                </Button>
              </Link>
            </Show>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="border-b border-slate-100 bg-gradient-to-b from-white to-slate-50">
        <div className="mx-auto grid max-w-7xl grid-cols-1 items-center gap-12 px-6 pb-16 pt-20 lg:grid-cols-12">
          <div className="lg:col-span-6">
            <Badge variant="secondary" className="mb-5 gap-1.5 border border-blue-100 bg-blue-50 px-2.5 py-1 text-blue-700">
              <Cloud className="size-3.5" />
              Cloud Cost Intelligence &amp; Unit Economics
            </Badge>
            <h1 className="font-heading text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl md:text-[3.5rem] md:leading-[1.05]">
              Know what every dollar of cloud spend buys.
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-slate-600">
              FinOpsFlow turns raw cloud bills into decisions: a single cost ledger across
              providers, unit economics tied to your business metrics, budgets that warn
              before they breach, and savings ranked by real dollars.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to="/sign-up" data-testid="hero-cta-primary">
                <Button size="lg" className="gap-2">
                  Start free
                  <ArrowRight className="size-4" />
                </Button>
              </Link>
              <Link to="/sign-in" data-testid="hero-cta-secondary">
                <Button size="lg" variant="outline">
                  Explore a live workspace
                </Button>
              </Link>
            </div>
            <ul className="mt-6 flex flex-wrap gap-x-6 gap-y-2 text-sm text-slate-500">
              {["No credit card", "Workspace isolation built in", "CSV import in minutes"].map((t) => (
                <li key={t} className="flex items-center gap-1.5">
                  <Check className="size-4 text-emerald-600" />
                  {t}
                </li>
              ))}
            </ul>
          </div>

          {/* KPI preview card */}
          <div className="lg:col-span-6">
            <div
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xl shadow-slate-200/60 transition-transform duration-200 hover:-translate-y-0.5"
              data-testid="hero-kpi-preview"
            >
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                    Sample workspace · month to date
                  </p>
                  <p className="mt-1 font-heading text-3xl font-bold tracking-tight tabular-nums">
                    $15,284.10
                  </p>
                </div>
                <span className="inline-flex items-center gap-0.5 rounded-full bg-emerald-50 px-2 py-1 text-xs font-medium text-emerald-700">
                  ▼ 4.2% vs last month
                </span>
              </div>
              <HeroSparkline />
              <div className="mt-4 grid grid-cols-3 gap-3 border-t border-slate-100 pt-4 text-center">
                {[
                  { k: "Cost / customer", v: "$104.20" },
                  { k: "Gross margin", v: "63.8%" },
                  { k: "Savings found", v: "$2,910/mo" },
                ].map((s) => (
                  <div key={s.k}>
                    <p className="text-xs text-slate-500">{s.k}</p>
                    <p className="font-heading text-sm font-bold tabular-nums">{s.v}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Provider ribbon */}
        <div className="border-t border-slate-100 bg-white/60">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-center gap-x-10 gap-y-2 px-6 py-4 text-xs font-semibold uppercase tracking-widest text-slate-400">
            <span className="normal-case tracking-normal text-slate-400">Runs on data from</span>
            {["AWS", "Google Cloud", "Azure", "Kubernetes"].map((p) => (
              <span key={p} data-testid={`ribbon-${p.toLowerCase().replace(" ", "-")}`}>{p}</span>
            ))}
          </div>
        </div>
      </section>

      {/* Feature bento */}
      <section id="features" className="mx-auto max-w-7xl px-6 py-20">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="font-heading text-3xl font-bold tracking-tight sm:text-4xl">
            Everything a FinOps practice needs, in one place
          </h2>
          <p className="mt-3 text-slate-600">
            Built for teams who answer for cloud spend — from the first bill to the boardroom.
          </p>
        </div>
        <div className="my-16 grid grid-cols-1 gap-6 md:grid-cols-12">
          {FEATURES.map(({ span, icon: Icon, title, copy, image, dark, testid }) => (
            <article
              key={testid}
              data-testid={testid}
              className={`rounded-2xl border p-8 shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:shadow-md ${
                dark
                  ? "border-slate-800 bg-slate-900 text-white"
                  : "border-slate-200 bg-white"
              } ${span}`}
            >
              <span
                className={`flex size-10 items-center justify-center rounded-lg ${
                  dark ? "bg-blue-600 text-white" : "bg-blue-50 text-blue-600"
                }`}
              >
                <Icon className="size-5" />
              </span>
              <h3 className="mt-4 font-heading text-lg font-bold tracking-tight">{title}</h3>
              <p className={`mt-2 text-sm leading-relaxed ${dark ? "text-slate-300" : "text-slate-600"}`}>
                {copy}
              </p>
              {image && (
                <img
                  src={image}
                  alt="Cloud data center infrastructure"
                  className="mt-6 h-44 w-full rounded-xl border border-slate-100 object-cover"
                  loading="lazy"
                />
              )}
            </article>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="border-y border-slate-100 bg-white">
        <div className="mx-auto max-w-7xl px-6 py-20">
          <h2 className="font-heading text-3xl font-bold tracking-tight">Up and running in minutes</h2>
          <div className="mt-10 grid grid-cols-1 gap-8 md:grid-cols-3">
            {STEPS.map((s) => (
              <div key={s.n} className="relative rounded-2xl border border-slate-200 bg-slate-50/60 p-6" data-testid={`step-${s.n}`}>
                <span className="font-mono text-sm font-semibold text-blue-600">{s.n}</span>
                <h3 className="mt-2 font-heading text-lg font-bold">{s.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{s.copy}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA band */}
      <section id="pricing-cta" className="mx-auto max-w-7xl px-6 py-20">
        <div className="relative overflow-hidden rounded-3xl bg-[#0B132B] px-8 py-14 text-center text-white">
          <div
            className="pointer-events-none absolute inset-0 opacity-20"
            style={{
              backgroundImage:
                "url(https://images.unsplash.com/photo-1506399558188-acca6f8cbf41?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2NzF8MHwxfHNlYXJjaHwyfHxjbG91ZCUyMHNlcnZlciUyMHRlY2hub2xvZ3klMjBkYXRhJTIwY2VudGVyfGVufDB8fHx8MTc5Nzc3MjE3M3ww&ixlib=rb-4.1.0&q=85)",
              backgroundSize: "cover",
              backgroundPosition: "center",
            }}
            aria-hidden
          />
          <div className="relative">
            <h2 className="font-heading text-3xl font-bold tracking-tight sm:text-4xl">
              Start your first workspace today
            </h2>
            <p className="mx-auto mt-3 max-w-xl text-slate-300">
              Sign up and FinOpsFlow opens with a fully-populated demo workspace — every chart,
              budget and recommendation live from the first minute.
            </p>
            <Link to="/sign-up" data-testid="landing-cta-button" className="mt-8 inline-block">
              <Button size="lg" className="gap-2">
                Create your workspace
                <ArrowRight className="size-4" />
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 px-6 py-8 text-sm text-slate-500 sm:flex-row">
          <span className="flex items-center gap-2">
            <span className="flex size-6 items-center justify-center rounded-md bg-blue-600 text-white">
              <Zap className="size-3" />
            </span>
            FinOpsFlow — Cloud Cost Intelligence &amp; Unit Economics Engine
          </span>
          <span>© {new Date().getFullYear()} FinOpsFlow. All rights reserved.</span>
        </div>
      </footer>
    </div>
  );
}

