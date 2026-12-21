import { Bell, ChevronLeft, ChevronRight, MapPin } from "lucide-react";
import type { ApplicationOut, ApplicationStage } from "../types/api";
import { STAGES, STAGE_META, getDeadlineBadge } from "../lib/formatters";
import { MatchScoreBadge } from "./MatchScoreBadge";

interface ApplicationBoardProps {
  applications: ApplicationOut[];
  onEdit: (app: ApplicationOut) => void;
  onStageChange: (app: ApplicationOut, nextStage: ApplicationStage) => void;
}

export function ApplicationBoard({
  applications,
  onEdit,
  onStageChange,
}: ApplicationBoardProps) {
  const grouped = new Map<ApplicationStage, ApplicationOut[]>();
  for (const stage of STAGES) {
    grouped.set(stage, []);
  }
  for (const app of applications) {
    grouped.get(app.stage)?.push(app);
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6 gap-4">
      {STAGES.map((stage, stageIdx) => {
        const meta = STAGE_META[stage];
        const items = grouped.get(stage) ?? [];

        return (
          <section
            key={stage}
            className={`rounded-xl border border-slate-800 border-t-2 ${meta.columnBorderClass} bg-slate-900/60 flex flex-col min-h-[260px]`}
          >
            <header className="px-3 py-2.5 border-b border-slate-800/80 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className={`h-2 w-2 rounded-full ${meta.dotClass}`} />
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
                  {meta.label}
                </h3>
              </div>
              <span className="font-mono text-xs px-1.5 py-0.5 rounded bg-slate-800 text-slate-300">
                {items.length}
              </span>
            </header>

            <div className="p-2.5 space-y-2.5 flex-1">
              {items.length === 0 ? (
                <div className="h-24 rounded-lg border border-dashed border-slate-800/80 flex items-center justify-center text-xs text-slate-600">
                  Empty
                </div>
              ) : (
                items.map((app) => {
                  const deadline = getDeadlineBadge(app.deadline_at);
                  const prevStage = stageIdx > 0 ? STAGES[stageIdx - 1] : null;
                  const nextStage =
                    stageIdx < STAGES.length - 1 ? STAGES[stageIdx + 1] : null;

                  return (
                    <article
                      key={app.id}
                      className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 hover:border-slate-700 transition-colors"
                    >
                      <button
                        type="button"
                        onClick={() => onEdit(app)}
                        className="w-full text-left"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <h4 className="text-sm font-semibold text-slate-100 leading-snug hover:text-indigo-300 transition-colors">
                            {app.company}
                          </h4>
                          <MatchScoreBadge score={app.match_score} />
                        </div>
                        <p className="mt-0.5 text-xs text-slate-400 line-clamp-2">
                          {app.role}
                        </p>

                        <div className="mt-2 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500">
                          {app.location && (
                            <span className="inline-flex items-center gap-0.5">
                              <MapPin className="h-3 w-3" />
                              {app.location}
                            </span>
                          )}
                          {app.reminder_count > 0 && (
                            <span className="inline-flex items-center gap-0.5 text-amber-300/80">
                              <Bell className="h-3 w-3" />
                              {app.reminder_count}
                            </span>
                          )}
                        </div>

                        {deadline && (
                          <div className="mt-2">
                            <span
                              className={`inline-flex items-center px-2 py-0.5 rounded border text-[11px] font-medium ${deadline.className}`}
                            >
                              {deadline.text}
                            </span>
                          </div>
                        )}
                      </button>

                      <div className="mt-2.5 pt-2 border-t border-slate-800/80 flex items-center justify-between gap-1">
                        <button
                          type="button"
                          disabled={!prevStage}
                          onClick={() => prevStage && onStageChange(app, prevStage)}
                          className="p-1 rounded text-slate-400 hover:text-slate-100 hover:bg-slate-800 disabled:opacity-30 disabled:pointer-events-none"
                          title={prevStage ? `Move to ${STAGE_META[prevStage].label}` : undefined}
                          aria-label="Move to previous stage"
                        >
                          <ChevronLeft className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => onEdit(app)}
                          className="text-[11px] font-medium text-indigo-300 hover:text-indigo-200"
                        >
                          Open
                        </button>
                        <button
                          type="button"
                          disabled={!nextStage}
                          onClick={() => nextStage && onStageChange(app, nextStage)}
                          className="p-1 rounded text-slate-400 hover:text-slate-100 hover:bg-slate-800 disabled:opacity-30 disabled:pointer-events-none"
                          title={nextStage ? `Move to ${STAGE_META[nextStage].label}` : undefined}
                          aria-label="Move to next stage"
                        >
                          <ChevronRight className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </article>
                  );
                })
              )}
            </div>
          </section>
        );
      })}
    </div>
  );
}
