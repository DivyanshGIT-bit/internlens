import type { ApplicationStage } from "../types/api";
import { STAGE_META } from "../lib/formatters";

interface StageBadgeProps {
  stage: ApplicationStage;
  className?: string;
}

export function StageBadge({ stage, className = "" }: StageBadgeProps) {
  const meta = STAGE_META[stage];
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium border ${meta.badgeClass} ${className}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${meta.dotClass}`} />
      {meta.label}
    </span>
  );
}
