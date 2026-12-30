import { Link } from "react-router-dom";
import { SignUp } from "@clerk/react";
import { Zap } from "lucide-react";

// Branded split sign-up: the workspace is created and seeded with demo data
// automatically on first sign-in, so the app is alive immediately.
export default function SignUpPage() {
  return (
    <div className="flex min-h-svh bg-slate-50" data-testid="sign-up-page">
      <div className="hidden w-1/2 flex-col justify-between bg-[#0B132B] p-12 text-slate-100 lg:flex">
        <Link to="/" className="flex items-center gap-2" data-testid="sign-up-logo">
          <span className="flex size-8 items-center justify-center rounded-lg bg-blue-600 text-white">
            <Zap className="size-4" />
          </span>
          <span className="font-heading text-lg font-bold tracking-tight">FinOpsFlow</span>
        </Link>
        <div>
          <h2 className="font-heading text-3xl font-bold tracking-tight">
            Your workspace is ready before you finish signing up.
          </h2>
          <ul className="mt-8 space-y-4 text-sm text-slate-300">
            {[
              "13 months of realistic multi-cloud cost history, pre-seeded",
              "Budgets with live 80%/100% alert thresholds",
              "Unit economics computed the moment you add business metrics",
              "A ranked savings engine built on your own numbers",
            ].map((t) => (
              <li key={t} className="flex gap-3">
                <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-blue-500" />
                {t}
              </li>
            ))}
          </ul>
        </div>
        <p className="text-xs text-slate-500">
          Every workspace is isolated — your data is never shared across accounts.
        </p>
      </div>
      <div className="flex flex-1 items-center justify-center p-6">
        <SignUp routing="path" path="/sign-up" signInUrl="/sign-in" />
      </div>
    </div>
  );
}
