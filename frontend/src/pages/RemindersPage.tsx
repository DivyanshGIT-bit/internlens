import { useCallback, useEffect, useState } from "react";
import {
  Ban,
  CalendarClock,
  CheckCircle2,
  Loader2,
  Play,
  RefreshCw,
  Send,
  Trash2,
} from "lucide-react";
import type {
  ApplicationOut,
  DigestOut,
  DigestRunOut,
  ReminderChannel,
  ReminderOut,
  ReminderStatus,
} from "../types/api";
import { apiClient } from "../lib/apiClient";
import {
  CHANNEL_OPTIONS,
  REMINDER_STATUS_META,
  extractErrorMessage,
  formatDateTime,
  fromDateTimeLocalInput,
  toDateTimeLocalInput,
} from "../lib/formatters";

const STATUS_FILTERS: (ReminderStatus | "all")[] = [
  "all",
  "pending",
  "sent",
  "failed",
  "cancelled",
];

export function RemindersPage() {
  const [reminders, setReminders] = useState<ReminderOut[]>([]);
  const [applicationsMap, setApplicationsMap] = useState<Record<string, ApplicationOut>>({});
  const [statusFilter, setStatusFilter] = useState<ReminderStatus | "all">("all");

  const [digest, setDigest] = useState<DigestOut | null>(null);
  const [windowDays, setWindowDays] = useState(7);
  const [digestChannel, setDigestChannel] = useState<ReminderChannel>("console");
  const [lastRun, setLastRun] = useState<DigestRunOut | null>(null);

  const [rescheduleId, setRescheduleId] = useState<string | null>(null);
  const [rescheduleLocal, setRescheduleLocal] = useState("");

  const [loading, setLoading] = useState(true);
  const [processingDue, setProcessingDue] = useState(false);
  const [runningDigest, setRunningDigest] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [remResp, appsResp, digResp] = await Promise.all([
        apiClient.listReminders({
          status: statusFilter === "all" ? undefined : statusFilter,
          limit: 100,
        }),
        apiClient.listApplications({ limit: 100 }),
        apiClient.previewDigest(windowDays),
      ]);
      setReminders(remResp.items);
      const map: Record<string, ApplicationOut> = {};
      for (const app of appsResp.items) {
        map[app.id] = app;
      }
      setApplicationsMap(map);
      setDigest(digResp);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [statusFilter, windowDays]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCancel = async (rem: ReminderOut) => {
    setError(null);
    try {
      await apiClient.updateReminder(rem.id, { status: "cancelled" });
      loadData();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleStartReschedule = (rem: ReminderOut) => {
    setRescheduleId(rem.id);
    setRescheduleLocal(toDateTimeLocalInput(rem.remind_at));
  };

  const handleSaveReschedule = async (rem: ReminderOut) => {
    const iso = fromDateTimeLocalInput(rescheduleLocal);
    if (!iso) {
      setError("Pick a valid date/time to reschedule.");
      return;
    }
    setError(null);
    try {
      await apiClient.updateReminder(rem.id, {
        remind_at: iso,
        status: "pending",
      });
      setRescheduleId(null);
      setFeedback("Reminder rescheduled.");
      loadData();
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleDelete = async (rem: ReminderOut) => {
    if (!window.confirm("Delete this reminder?")) return;
    try {
      await apiClient.deleteReminder(rem.id);
      setReminders((prev) => prev.filter((item) => item.id !== rem.id));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleProcessDue = async () => {
    setProcessingDue(true);
    setError(null);
    setFeedback(null);
    try {
      const result = await apiClient.processDueReminders(false);
      setFeedback(
        `Processed ${result.found} due reminder(s): ${result.sent} sent, ${result.failed} failed.`
      );
      loadData();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setProcessingDue(false);
    }
  };

  const handleRunDigest = async () => {
    setRunningDigest(true);
    setError(null);
    setFeedback(null);
    try {
      const result = await apiClient.runDigest({
        window_days: windowDays,
        channel: digestChannel,
        dry_run: false,
      });
      setLastRun(result);
      setDigest(result);
      setFeedback(
        result.dispatched
          ? `Digest dispatched via ${result.channel}: ${result.dispatch_detail ?? "ok"}`
          : `Digest generated but not dispatched: ${result.dispatch_detail ?? "channel unconfigured"}`
      );
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setRunningDigest(false);
    }
  };

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </div>
      )}
      {feedback && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          {feedback}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-5 gap-6">
        {/* Reminders Queue */}
        <section className="xl:col-span-3 rounded-xl border border-slate-800 bg-slate-900/70 overflow-hidden flex flex-col">
          <header className="px-5 py-4 border-b border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-100">
                Reminders Queue
              </h2>
              <p className="text-xs text-slate-400">
                Schedule reminders from any application card
              </p>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={processingDue}
                onClick={handleProcessDue}
                className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/15 hover:bg-amber-500/25 disabled:opacity-50 px-3 py-1.5 text-xs font-medium text-amber-200 transition-colors"
              >
                {processingDue ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Play className="h-3.5 w-3.5" />
                )}
                Process Due
              </button>
              <button
                type="button"
                onClick={loadData}
                className="p-2 rounded-lg border border-slate-800 text-slate-400 hover:text-slate-100 hover:bg-slate-800"
                aria-label="Refresh reminders"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              </button>
            </div>
          </header>

          {/* Status Filter Pills */}
          <div className="px-5 py-2.5 border-b border-slate-800/80 flex flex-wrap gap-1.5">
            {STATUS_FILTERS.map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStatusFilter(st)}
                className={`px-2.5 py-1 rounded-full text-xs font-medium capitalize border transition-colors ${
                  statusFilter === st
                    ? "bg-indigo-500/20 text-indigo-200 border-indigo-500/40"
                    : "bg-slate-950 text-slate-400 border-slate-800 hover:text-slate-200"
                }`}
              >
                {st}
              </button>
            ))}
          </div>

          {loading && reminders.length === 0 ? (
            <div className="p-10 text-center text-xs text-slate-500">
              Loading reminders...
            </div>
          ) : reminders.length === 0 ? (
            <div className="p-10 text-center text-xs text-slate-500">
              No reminders matching this filter.
            </div>
          ) : (
            <ul className="divide-y divide-slate-800/80">
              {reminders.map((rem) => {
                const app = applicationsMap[rem.application_id];
                const meta = REMINDER_STATUS_META[rem.status];
                const isRescheduling = rescheduleId === rem.id;

                return (
                  <li key={rem.id} className="p-4 space-y-2.5 hover:bg-slate-800/25">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-semibold text-slate-100">
                            {app ? `${app.company} — ${app.role}` : "Application"}
                          </span>
                          <span
                            className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium border ${meta.badgeClass}`}
                          >
                            {meta.label}
                          </span>
                          <span className="font-mono text-[11px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">
                            {rem.channel}
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-slate-300">{rem.message}</p>
                        <p className="mt-1 text-[11px] font-mono text-slate-500">
                          Remind at: {formatDateTime(rem.remind_at)}
                          {rem.sent_at && ` · Sent: ${formatDateTime(rem.sent_at)}`}
                        </p>
                      </div>

                      <div className="flex items-center gap-1 shrink-0">
                        <button
                          type="button"
                          onClick={() => handleStartReschedule(rem)}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-indigo-300 hover:bg-slate-800"
                          title="Reschedule"
                          aria-label="Reschedule reminder"
                        >
                          <CalendarClock className="h-4 w-4" />
                        </button>
                        {rem.status === "pending" && (
                          <button
                            type="button"
                            onClick={() => handleCancel(rem)}
                            className="p-1.5 rounded-lg text-slate-400 hover:text-amber-300 hover:bg-slate-800"
                            title="Cancel reminder"
                            aria-label="Cancel reminder"
                          >
                            <Ban className="h-4 w-4" />
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => handleDelete(rem)}
                          className="p-1.5 rounded-lg text-slate-400 hover:text-rose-300 hover:bg-slate-800"
                          title="Delete reminder"
                          aria-label="Delete reminder"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </div>

                    {isRescheduling && (
                      <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-800">
                        <input
                          type="datetime-local"
                          value={rescheduleLocal}
                          onChange={(e) => setRescheduleLocal(e.target.value)}
                          className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs text-slate-100 focus:outline-none"
                        />
                        <button
                          type="button"
                          onClick={() => handleSaveReschedule(rem)}
                          className="px-3 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white"
                        >
                          Save
                        </button>
                        <button
                          type="button"
                          onClick={() => setRescheduleId(null)}
                          className="px-3 py-1 rounded-lg border border-slate-700 text-xs text-slate-300 hover:bg-slate-800"
                        >
                          Close
                        </button>
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        {/* Digest Preview & Runner */}
        <section className="xl:col-span-2 rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4 h-fit">
          <div>
            <h2 className="text-sm font-semibold text-slate-100">
              Deadline Digest
            </h2>
            <p className="text-xs text-slate-400">
              Preview upcoming deadlines and dispatch a digest on demand
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <label className="block">
              <span className="text-xs text-slate-400">Window (days)</span>
              <input
                type="number"
                min={1}
                max={90}
                value={windowDays}
                onChange={(e) =>
                  setWindowDays(Math.max(1, Math.min(90, Number(e.target.value) || 7)))
                }
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:outline-none"
              />
            </label>

            <label className="block">
              <span className="text-xs text-slate-400">Channel</span>
              <select
                value={digestChannel}
                onChange={(e) => setDigestChannel(e.target.value as ReminderChannel)}
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:outline-none"
              >
                {CHANNEL_OPTIONS.map((ch) => (
                  <option key={ch.value} value={ch.value}>
                    {ch.label}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <button
            type="button"
            disabled={runningDigest}
            onClick={handleRunDigest}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2.5 text-sm font-semibold text-white transition-colors"
          >
            {runningDigest ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
            Run Digest Now
          </button>

          {digest && (
            <div className="space-y-2 pt-2 border-t border-slate-800">
              <div className="flex items-center justify-between text-[11px] text-slate-500 font-mono">
                <span>
                  {digest.upcoming_deadlines.length} deadline(s) ·{" "}
                  {digest.pending_reminders.length} reminder(s)
                </span>
                <span>{formatDateTime(digest.generated_at)}</span>
              </div>
              <pre className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-xs font-mono text-slate-300 whitespace-pre-wrap max-h-72 overflow-y-auto leading-relaxed">
                {digest.summary_text}
              </pre>
            </div>
          )}

          {lastRun && (
            <p className="text-[11px] font-mono text-slate-500">
              Last run: {lastRun.dispatched ? "dispatched" : "not dispatched"} via{" "}
              {lastRun.channel}
            </p>
          )}
        </section>
      </div>
    </div>
  );
}
