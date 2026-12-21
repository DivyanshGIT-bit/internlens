import { getMatchScoreMeta } from "../lib/formatters";

interface MatchScoreBadgeProps {
  score: number | null | undefined;
  showBar?: boolean;
}

export function MatchScoreBadge({ score, showBar = false }: MatchScoreBadgeProps) {
  const meta = getMatchScoreMeta(score);

  if (!showBar) {
    return (
      <span
        className={`inline-flex items-center font-mono text-xs font-semibold px-2 py-0.5 rounded-md border ${meta.badgeClass}`}
      >
        {meta.label}
      </span>
    );
  }

  return (
    <div className="flex items-center gap-2">
      <span
        className={`inline-flex items-center font-mono text-xs font-semibold px-2 py-0.5 rounded-md border ${meta.badgeClass}`}
      >
        {meta.label}
      </span>
      <div className="w-16 h-1.5 rounded-full bg-slate-800 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all ${meta.barClass}`}
          style={{ width: `${Math.max(0, Math.min(100, score ?? 0))}%` }}
        />
      </div>
    </div>
  );
}
