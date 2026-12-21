import { Briefcase, CalendarClock, Target, TrendingUp } from "lucide-react";
import type { ApplicationStatsOut } from "../types/api";

interface StatsCardsProps {
  stats: ApplicationStatsOut | null;
  loading?: boolean;
}

export function StatsCards({ stats, loading = false }: StatsCardsProps) {
  const oaAndInterviews =
    (stats?.by_stage.oa ?? 0) + (stats?.by_stage.interview ?? 0);

  const cards = [
    {
      label: "Total Applications",
      value: stats?.total_applications ?? 0,
      hint: `${stats?.active_applications ?? 0} active in pipeline`,
      icon: Briefcase,
      accent: "text-indigo-300 bg-indigo-500/15 border-indigo-500/30",
    },
    {
      label: `Due in ${stats?.due_within_days ?? 7} Days`,
      value: stats?.due_soon_count ?? 0,
      hint: "Active roles with upcoming deadlines",
      icon: CalendarClock,
      accent: "text-amber-300 bg-amber-500/15 border-amber-500/30",
    },
    {
      label: "OA & Interviews",
      value: oaAndInterviews,
      hint: `${stats?.by_stage.offer ?? 0} offer(s) received`,
      icon: TrendingUp,
      accent: "text-violet-300 bg-violet-500/15 border-violet-500/30",
    },
    {
      label: "Avg Match Score",
      value:
        stats?.average_match_score !== null &&
        stats?.average_match_score !== undefined
          ? `${stats.average_match_score.toFixed(1)}%`
          : "—",
      hint: "Across matched job descriptions",
      icon: Target,
      accent: "text-emerald-300 bg-emerald-500/15 border-emerald-500/30",
    },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <div
            key={card.label}
            className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 flex items-start justify-between gap-3"
          >
            <div className="min-w-0">
              <p className="text-xs font-medium text-slate-400">{card.label}</p>
              <p className="mt-2 text-2xl font-bold font-mono tracking-tight text-slate-100">
                {loading ? "…" : card.value}
              </p>
              <p className="mt-1 text-xs text-slate-500 truncate">{card.hint}</p>
            </div>
            <span
              className={`h-9 w-9 shrink-0 rounded-lg border flex items-center justify-center ${card.accent}`}
            >
              <Icon className="h-4 w-4" />
            </span>
          </div>
        );
      })}
    </div>
  );
}
