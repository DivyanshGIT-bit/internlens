import { Bell, ExternalLink, Pencil, Trash2 } from "lucide-react";
import type { ApplicationOut, ApplicationStage } from "../types/api";
import { STAGES, STAGE_META, getDeadlineBadge } from "../lib/formatters";
import { MatchScoreBadge } from "./MatchScoreBadge";
import { SkillChips } from "./SkillChips";

interface ApplicationTableProps {
  applications: ApplicationOut[];
  onEdit: (app: ApplicationOut) => void;
  onDelete: (app: ApplicationOut) => void;
  onStageChange: (app: ApplicationOut, nextStage: ApplicationStage) => void;
}

export function ApplicationTable({
  applications,
  onEdit,
  onDelete,
  onStageChange,
}: ApplicationTableProps) {
  if (applications.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center">
        <p className="text-sm font-medium text-slate-300">No applications found</p>
        <p className="mt-1 text-xs text-slate-500">
          Add an application or adjust your stage/search filters.
        </p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-900 border-b border-slate-800 text-xs uppercase tracking-wider text-slate-400">
            <tr>
              <th className="py-3 px-4 font-medium">Company &amp; Role</th>
              <th className="py-3 px-4 font-medium">Stage</th>
              <th className="py-3 px-4 font-medium">Deadline</th>
              <th className="py-3 px-4 font-medium">Match</th>
              <th className="py-3 px-4 font-medium hidden lg:table-cell">Missing Skills</th>
              <th className="py-3 px-4 font-medium text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80">
            {applications.map((app) => {
              const deadlineBadge = getDeadlineBadge(app.deadline_at);
              return (
                <tr
                  key={app.id}
                  className="hover:bg-slate-800/40 transition-colors"
                >
                  <td className="py-3 px-4 align-top">
                    <div className="flex items-start gap-2">
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => onEdit(app)}
                            className="font-semibold text-slate-100 hover:text-indigo-300 transition-colors text-left"
                          >
                            {app.company}
                          </button>
                          {app.source_url && (
                            <a
                              href={app.source_url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-slate-500 hover:text-indigo-300"
                              title="Open posting URL"
                            >
                              <ExternalLink className="h-3.5 w-3.5" />
                            </a>
                          )}
                        </div>
                        <p className="text-xs text-slate-400">{app.role}</p>
                        <div className="mt-1 flex items-center gap-3 text-[11px] text-slate-500">
                          {app.location && <span>{app.location}</span>}
                          {app.reminder_count > 0 && (
                            <span className="inline-flex items-center gap-1 text-amber-300/80">
                              <Bell className="h-3 w-3" />
                              {app.reminder_count}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  </td>

                  <td className="py-3 px-4 align-top">
                    <select
                      value={app.stage}
                      onChange={(e) =>
                        onStageChange(app, e.target.value as ApplicationStage)
                      }
                      aria-label={`Stage for ${app.company}`}
                      className={`text-xs font-medium rounded-full px-2.5 py-1 border bg-slate-900 focus:outline-none focus:ring-2 focus:ring-indigo-500/40 ${STAGE_META[app.stage].badgeClass}`}
                    >
                      {STAGES.map((stage) => (
                        <option
                          key={stage}
                          value={stage}
                          className="bg-slate-900 text-slate-100"
                        >
                          {STAGE_META[stage].label}
                        </option>
                      ))}
                    </select>
                  </td>

                  <td className="py-3 px-4 align-top">
                    {deadlineBadge ? (
                      <span
                        className={`inline-flex items-center px-2 py-0.5 rounded-md border text-xs font-medium ${deadlineBadge.className}`}
                      >
                        {deadlineBadge.text}
                      </span>
                    ) : (
                      <span className="text-xs text-slate-500">—</span>
                    )}
                  </td>

                  <td className="py-3 px-4 align-top">
                    <MatchScoreBadge score={app.match_score} showBar />
                  </td>

                  <td className="py-3 px-4 align-top hidden lg:table-cell max-w-xs">
                    <SkillChips
                      skills={app.missing_skills}
                      variant="missing"
                      maxVisible={3}
                      emptyLabel={app.match_score !== null ? "No gaps!" : "Not matched"}
                    />
                  </td>

                  <td className="py-3 px-4 align-top text-right whitespace-nowrap">
                    <div className="inline-flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => onEdit(app)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-indigo-300 hover:bg-slate-800 transition-colors"
                        title="Edit / Match"
                        aria-label={`Edit ${app.company}`}
                      >
                        <Pencil className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => onDelete(app)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-rose-300 hover:bg-slate-800 transition-colors"
                        title="Delete"
                        aria-label={`Delete ${app.company}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
