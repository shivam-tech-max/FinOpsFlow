import { useState } from "react";
import type { ReactNode } from "react";
import { Link, NavLink, Navigate } from "react-router-dom";
import { Show, UserButton } from "@clerk/react";
import { Calculator, LayoutDashboard, Lightbulb, Menu, ReceiptText, Target, Zap } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import WorkspaceSwitcher from "@/components/layout/WorkspaceSwitcher";
import { cn } from "@/lib/utils";

const NAV = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard, testid: "nav-dashboard" },
  { to: "/costs", label: "Cost Explorer", icon: ReceiptText, testid: "nav-costs" },
  { to: "/unit-economics", label: "Unit Economics", icon: Calculator, testid: "nav-unit-economics" },
  { to: "/budgets", label: "Budgets", icon: Target, testid: "nav-budgets" },
  { to: "/recommendations", label: "Recommendations", icon: Lightbulb, testid: "nav-recommendations" },
];

// Signed-in-only pages: send signed-out visitors to /sign-in with React Router.
export function RequireAuth({ children }: { children: ReactNode }) {
  return (
    <>
      <Show when="signed-in">{children}</Show>
      <Show when="signed-out">
        <Navigate to="/sign-in" replace />
      </Show>
    </>
  );
}

function NavLinks({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav className="flex flex-col gap-1 px-3" data-testid="app-nav" aria-label="Primary">
      {NAV.map(({ to, label, icon: Icon, testid }) => (
        <NavLink
          key={to}
          to={to}
          data-testid={testid}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              "flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors duration-150",
              isActive
                ? "bg-blue-600 text-white"
                : "text-slate-300 hover:bg-slate-800 hover:text-white",
            )
          }
        >
          <Icon className="size-4 shrink-0" />
          {label}
        </NavLink>
      ))}
    </nav>
  );
}

// App shell: dark sidebar + sticky topbar (workspace switcher, user menu).
export default function AppLayout({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen bg-slate-50" data-testid="app-layout">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col border-r border-slate-800 bg-[#0B132B] md:flex">
        <div className="flex h-16 items-center border-b border-slate-800 px-5">
          <Link to="/dashboard" className="flex items-center gap-2" data-testid="sidebar-logo">
            <span className="flex size-8 items-center justify-center rounded-lg bg-blue-600 text-white">
              <Zap className="size-4" />
            </span>
            <span className="font-heading text-lg font-bold tracking-tight text-white">
              FinOpsFlow
            </span>
          </Link>
        </div>
        <div className="flex-1 py-4">
          <NavLinks />
        </div>
        <div className="border-t border-slate-800 px-5 py-4 text-xs text-slate-400">
          Cloud Cost Intelligence
        </div>
      </aside>

      <div className="flex min-h-screen flex-col md:pl-64">
        <header
          className="sticky top-0 z-20 flex h-16 items-center justify-between gap-3 border-b border-slate-200 bg-white/90 px-4 backdrop-blur-md md:px-6"
          data-testid="topbar"
        >
          <div className="flex items-center gap-2">
            <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
              <SheetTrigger
                render={
                  <Button
                    variant="outline"
                    size="icon"
                    className="md:hidden"
                    data-testid="mobile-menu-button"
                    aria-label="Open navigation"
                  >
                    <Menu className="size-4" />
                  </Button>
                }
              />
              <SheetContent side="left" className="w-64 border-slate-800 bg-[#0B132B] p-0">
                <SheetTitle className="px-5 pt-5 font-heading text-lg font-bold text-white">
                  FinOpsFlow
                </SheetTitle>
                <div className="py-4">
                  <NavLinks onNavigate={() => setMobileOpen(false)} />
                </div>
              </SheetContent>
            </Sheet>
            <WorkspaceSwitcher />
          </div>
          <div className="flex items-center gap-3">
            <UserButton />
          </div>
        </header>
        <main className="flex-1 p-4 md:p-6">
          <div className="mx-auto w-full max-w-7xl">{children}</div>
        </main>
      </div>
    </div>
  );
}
