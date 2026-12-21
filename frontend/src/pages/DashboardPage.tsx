import { useCallback, useEffect, useState } from "react";
import {
  ArrowRight,
  Bell,
  CalendarClock,
  FileUp,
  Plus,
  RefreshCw,
} from "lucide-react";
import type { ApplicationStatsOut } from "../types/api";
import { apiClient } from "../lib/apiClient";
import {
  STAGES,
  STAGE_META,
  extractErrorMessage,
  formatDate,
} from "../lib/formatters";
import { MatchScoreBadge } from "../components/MatchScoreBadge";
import { StageBadge } from "../components/StageBadge";
import { StatsCards } from "../components/StatsCards";
import type { NavRoute } from "../components/Layout";

interface DashboardPageProps {
  onNavigate: (route: NavRoute) => void;
}

export function DashboardPage({ onNavigate }: DashboardPageProps) {
  const [stats, setStats] = useState<ApplicationStatsOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadStats = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.getApplicationStats(7);
      setStats(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadStats();
  }, [loadStats]);

  const maxStageCount = Math.max(
    1,
    ...STAGES.map((stage) => stats?.by_stage[stage] ?? 0)
  );

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200 flex items-center justify-between gap-3">
          <span>{error}</span>
          <button
            type="button"
            onClick={loadStats}
            className="text-xs font-medium underline hover:text-white"
          >
            Retry
          </button>
        </div>
      )}

      {/* Top Metrics */}
      <StatsCards stats={stats} loading={loading} />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Stage Breakdown */}
        <section className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-100">
                Pipeline Breakdown
              </h2>
              <p className="text-xs text-slate-400">
                Distribution of applications across all 6 stages
              </p>
            </div>
            <button
              type="button"
              onClick={loadStats}
              className="p-2 rounded-lg border border-slate-800 text-slate-400 hover:text-slate-100 hover:bg-slate-800"
              aria-label="Refresh stats"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            </button>
          </div>

          <div className="space-y-3">
            {STAGES.map((stage) => {
              const count = stats?.by_stage[stage] ?? 0;
              const pct = Math.round((count / maxStageCount) * 100);
              const meta = STAGE_META[stage];

              return (
                <div key={stage} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="inline-flex items-center gap-2 font-medium text-slate-300">
                      <span className={`h-2 w-2 rounded-full ${meta.dotClass}`} />
                      {meta.label}
                    </span>
                    <span className="font-mono text-slate-300">{count}</span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all duration-300 ${meta.barClass}`}
                      style={{ width: `${count > 0 ? Math.max(6, pct) : 0}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Quick Actions */}
        <section className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 flex flex-col gap-3">
          <div>
            <h2 className="text-sm font-semibold text-slate-100">Quick Actions</h2>
            <p className="text-xs text-slate-400">
              Jump directly to common workflows
            </p>
          </div>

          <button
            type="button"
            onClick={() => onNavigate("applications")}
            className="w-full rounded-xl border border-indigo-500/30 bg-indigo-500/10 hover:bg-indigo-500/20 p-3.5 flex items-center justify-between text-left transition-colors"
          >
            <span className="flex items-center gap-3">
              <Plus className="h-4 w-4 text-indigo-300" />
              <span>
                <span className="block text-sm font-medium text-indigo-100">
                  Manage Applications
                </span>
                <span className="block text-xs text-indigo-300/70">
                  Add roles, switch board/table &amp; match JDs
                </span>
              </span>
            </span>
            <ArrowRight className="h-4 w-4 text-indigo-300" />
          </button>

          <button
            type="button"
            onClick={() => onNavigate("resumes")}
            className="w-full rounded-xl border border-slate-800 bg-slate-950/60 hover:bg-slate-800/70 p-3.5 flex items-center justify-between text-left transition-colors"
          >
            <span className="flex items-center gap-3">
              <FileUp className="h-4 w-4 text-emerald-400" />
              <span>
                <span className="block text-sm font-medium text-slate-200">
                  Upload Resume
                </span>
                <span className="block text-xs text-slate-500">
                  Extract PDF text &amp; edit B.Tech. skills
                </span>
              </span>
            </span>
            <ArrowRight className="h-4 w-4 text-slate-500" />
          </button>

          <button
            type="button"
            onClick={() => onNavigate("reminders")}
            className="w-full rounded-xl border border-slate-800 bg-slate-950/60 hover:bg-slate-800/70 p-3.5 flex items-center justify-between text-left transition-colors"
          >
            <span className="flex items-center gap-3">
              <Bell className="h-4 w-4 text-amber-400" />
              <span>
                <span className="block text-sm font-medium text-slate-200">
                  Reminders &amp; Digest
                </span>
                <span className="block text-xs text-slate-500">
                  Preview upcoming deadlines &amp; run digest
                </span>
              </span>
            </span>
            <ArrowRight className="h-4 w-4 text-slate-500" />
          </button>
        </section>
      </div>

      {/* Upcoming Deadlines */}
      <section className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <CalendarClock className="h-4 w-4 text-amber-400" />
            <h2 className="text-sm font-semibold text-slate-100">
              Upcoming Deadlines (Next {stats?.due_within_days ?? 7} Days)
            </h2>
          </div>
          <button
            type="button"
            onClick={() => onNavigate("reminders")}
            className="text-xs font-medium text-indigo-300 hover:text-indigo-200"
          >
            Open digest →
          </button>
        </div>

        {loading ? (
          <div className="p-8 text-center text-xs text-slate-500">
            Loading deadlines...
          </div>
        ) : !stats || stats.upcoming_deadlines.length === 0 ? (
          <div className="p-8 text-center text-xs text-slate-500">
            No active deadlines in the next 7 days.
          </div>
        ) : (
          <ul className="divide-y divide-slate-800/80">
            {stats.upcoming_deadlines.map((item) => (
              <li
                key={item.id}
                className="px-5 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 hover:bg-slate-800/30 transition-colors"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-sm text-slate-100 truncate">
                      {item.company}
                    </span>
                    <StageBadge stage={item.stage} />
                  </div>
                  <p className="text-xs text-slate-400 truncate">{item.role}</p>
                </div>

                <div className="flex items-center gap-3 shrink-0">
                  <MatchScoreBadge score={item.match_score} />
                  <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-mono border border-amber-500/30 bg-amber-500/15 text-amber-300">
                    {item.days_remaining === 0
                      ? "Today"
                      : `${item.days_remaining}d left`}{" "}
                    · {formatDate(item.deadline_at)}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
