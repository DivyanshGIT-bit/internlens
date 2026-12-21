import { useState, type ReactNode } from "react";
import {
  Bell,
  Briefcase,
  FileText,
  LayoutDashboard,
  Menu,
  RefreshCw,
  Sparkles,
  X,
} from "lucide-react";
import type { HealthOut } from "../types/api";

export type NavRoute = "dashboard" | "applications" | "resumes" | "reminders";

interface LayoutProps {
  activeRoute: NavRoute;
  onNavigate: (route: NavRoute) => void;
  health: HealthOut | null;
  healthError: string | null;
  healthLoading: boolean;
  onRefreshHealth: () => void;
  children: ReactNode;
}

const NAV_ITEMS: { id: NavRoute; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "applications", label: "Applications", icon: Briefcase },
  { id: "resumes", label: "Resumes", icon: FileText },
  { id: "reminders", label: "Reminders", icon: Bell },
];

const ROUTE_TITLES: Record<NavRoute, { title: string; subtitle: string }> = {
  dashboard: {
    title: "Dashboard",
    subtitle: "Placement season snapshot & upcoming deadlines",
  },
  applications: {
    title: "Applications",
    subtitle: "Track roles across pipeline stages and match against your resumes",
  },
  resumes: {
    title: "Resumes",
    subtitle: "Upload PDF/TXT/MD resumes and fine-tune extracted skills",
  },
  reminders: {
    title: "Reminders & Digests",
    subtitle: "Manage follow-up alerts and trigger deadline digests",
  },
};

export function Layout({
  activeRoute,
  onNavigate,
  health,
  healthError,
  healthLoading,
  onRefreshHealth,
  children,
}: LayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const isHealthy = health?.status === "ok" && !healthError;
  const pageMeta = ROUTE_TITLES[activeRoute];

  const handleNav = (route: NavRoute) => {
    onNavigate(route);
    setSidebarOpen(false);
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-slate-900 border-r border-slate-800 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="h-16 px-5 border-b border-slate-800 flex items-center justify-between">
          <button
            type="button"
            onClick={() => handleNav("dashboard")}
            className="flex items-center gap-2.5 text-left"
          >
            <span className="h-8 w-8 rounded-lg bg-indigo-500/20 border border-indigo-500/40 flex items-center justify-center text-indigo-300">
              <Sparkles className="h-4 w-4" />
            </span>
            <div>
              <div className="text-sm font-semibold tracking-tight text-slate-100">
                InternLens
              </div>
              <div className="text-[11px] text-slate-400 leading-none">
                Tracker &amp; Matcher
              </div>
            </div>
          </button>

          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = activeRoute === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => handleNav(id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-indigo-500/15 text-indigo-200 border border-indigo-500/30"
                    : "text-slate-400 hover:text-slate-100 hover:bg-slate-800/70 border border-transparent"
                }`}
              >
                <Icon className={`h-4 w-4 ${active ? "text-indigo-400" : ""}`} />
                {label}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 text-xs text-slate-500 space-y-1">
          <div className="flex items-center justify-between">
            <span>Matcher</span>
            <span className="font-mono text-slate-300 uppercase">
              {health?.matcher_provider ?? "—"}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span>Database</span>
            <span
              className={`font-mono ${
                health?.database === "ok" ? "text-emerald-400" : "text-slate-400"
              }`}
            >
              {health?.database ?? "unknown"}
            </span>
          </div>
        </div>
      </aside>

      {/* Main content area */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-20 h-16 px-4 sm:px-6 bg-slate-950/90 backdrop-blur border-b border-slate-800 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="p-2 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <h1 className="text-base sm:text-lg font-semibold text-slate-100 truncate">
                {pageMeta.title}
              </h1>
              <p className="hidden sm:block text-xs text-slate-400 truncate">
                {pageMeta.subtitle}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <div
              className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium border ${
                healthLoading
                  ? "bg-slate-900 border-slate-700 text-slate-300"
                  : isHealthy
                  ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                  : "bg-rose-500/10 border-rose-500/30 text-rose-300"
              }`}
              title={healthError ?? `DB: ${health?.database ?? "—"} | Matcher: ${health?.matcher_provider ?? "—"}`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  healthLoading
                    ? "bg-slate-400 animate-pulse"
                    : isHealthy
                    ? "bg-emerald-400"
                    : "bg-rose-400"
                }`}
              />
              <span>
                {healthLoading ? "Checking API" : isHealthy ? "API Online" : "API Offline"}
              </span>
              {health?.matcher_provider && isHealthy && (
                <span className="hidden md:inline font-mono text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-200 uppercase">
                  {health.matcher_provider}
                </span>
              )}
            </div>
            <button
              type="button"
              onClick={onRefreshHealth}
              className="p-2 rounded-lg border border-slate-800 bg-slate-900 text-slate-400 hover:text-slate-100 hover:border-slate-700 transition-colors"
              title="Re-check API health"
              aria-label="Re-check API health"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${healthLoading ? "animate-spin" : ""}`} />
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
