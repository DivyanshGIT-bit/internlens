import { X } from "lucide-react";

type ChipVariant = "matched" | "missing" | "parsed";

interface SkillChipsProps {
  skills: string[];
  variant?: ChipVariant;
  maxVisible?: number;
  emptyLabel?: string;
  onRemove?: (skill: string) => void;
}

const VARIANT_CLASSES: Record<ChipVariant, string> = {
  matched: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  missing: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  parsed: "bg-indigo-500/15 text-indigo-200 border-indigo-500/30",
};

export function SkillChips({
  skills,
  variant = "parsed",
  maxVisible,
  emptyLabel,
  onRemove,
}: SkillChipsProps) {
  if (skills.length === 0) {
    return emptyLabel ? (
      <span className="text-xs text-slate-500 italic">{emptyLabel}</span>
    ) : null;
  }

  const visible = maxVisible ? skills.slice(0, maxVisible) : skills;
  const hiddenCount = maxVisible ? Math.max(0, skills.length - maxVisible) : 0;

  return (
    <div className="flex flex-wrap gap-1.5">
      {visible.map((skill) => (
        <span
          key={skill}
          className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md border text-xs font-mono ${VARIANT_CLASSES[variant]}`}
        >
          <span>{skill}</span>
          {onRemove && (
            <button
              type="button"
              onClick={() => onRemove(skill)}
              className="hover:text-white transition-colors"
              aria-label={`Remove ${skill}`}
            >
              <X className="h-3 w-3" />
            </button>
          )}
        </span>
      ))}
      {hiddenCount > 0 && (
        <span className="inline-flex items-center px-2 py-0.5 rounded-md border border-slate-700 bg-slate-800 text-xs font-mono text-slate-400">
          +{hiddenCount} more
        </span>
      )}
    </div>
  );
}
