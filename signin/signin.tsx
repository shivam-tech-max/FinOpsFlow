import { Link } from "react-router-dom";
import { SignIn } from "@clerk/react";
import { ShieldCheck, Zap } from "lucide-react";

// Branded split sign-in: positioning panel left (desktop only), Clerk form right.
export default function SignInPage() {
  return (
    <div className="flex min-h-svh bg-slate-50" data-testid="sign-in-page">
      <div className="hidden w-1/2 flex-col justify-between bg-[#0B132B] p-12 text-slate-100 lg:flex">
        <Link to="/" className="flex items-center gap-2" data-testid="sign-in-logo">
          <span className="flex size-8 items-center justify-center rounded-lg bg-blue-600 text-white">
            <Zap className="size-4" />
          </span>
          <span className="font-heading text-lg font-bold tracking-tight">FinOpsFlow</span>
        </Link>
        <div>
          <blockquote className="font-heading text-2xl font-bold leading-snug tracking-tight">
            "We finally answer the unit-economics question in the board meeting —
            cost per customer, per month, per cloud."
          </blockquote>
          <p className="mt-4 text-sm text-slate-400">
            FinOpsFlow joins cloud bills with business metrics, so spend stops being a
            mystery line and starts being a decision.
          </p>
          <dl className="mt-10 grid grid-cols-3 gap-6 border-t border-slate-800 pt-8">
            {[
              ["3 clouds", "AWS · GCP · Azure"],
              ["13 months", "of trend in view"],
              ["80% / 100%", "budget alert thresholds"],
            ].map(([v, k]) => (
              <div key={k}>
                <dt className="font-heading text-xl font-bold">{v}</dt>
                <dd className="text-xs text-slate-400">{k}</dd>
              </div>
            ))}
          </dl>
        </div>
        <p className="flex items-center gap-2 text-xs text-slate-500">
          <ShieldCheck className="size-3.5" />
          Secured sessions · workspace-isolated data
        </p>
      </div>
      <div className="flex flex-1 items-center justify-center p-6">
        <SignIn routing="path" path="/sign-in" signUpUrl="/sign-up" withSignUp />
      </div>
    </div>
  );
}
