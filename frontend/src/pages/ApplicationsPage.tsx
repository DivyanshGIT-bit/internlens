import { useCallback, useEffect, useState } from "react";
import {
  Kanban,
  List,
  Plus,
  RefreshCw,
  Search,
} from "lucide-react";
import type {
  ApplicationOut,
  ApplicationStage,
  ResumeSummary,
} from "../types/api";
import { apiClient } from "../lib/apiClient";
import { STAGES, STAGE_META, extractErrorMessage } from "../lib/formatters";
import { ApplicationBoard } from "../components/ApplicationBoard";
import { ApplicationModal } from "../components/ApplicationModal";
import { ApplicationTable } from "../components/ApplicationTable";

type ViewMode = "table" | "board";

export function ApplicationsPage() {
  const [applications, setApplications] = useState<ApplicationOut[]>([]);
  const [total, setTotal] = useState(0);
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);

  const [viewMode, setViewMode] = useState<ViewMode>("table");
  const [selectedStages, setSelectedStages] = useState<ApplicationStage[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [sortBy, setSortBy] = useState<
    "updated_at" | "deadline_at" | "match_score" | "company"
  >("updated_at");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingApp, setEditingApp] = useState<ApplicationOut | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [appsResp, resumesResp] = await Promise.all([
        apiClient.listApplications({
          stage: selectedStages.length > 0 ? selectedStages : undefined,
          q: searchQuery.trim() || undefined,
          sort_by: sortBy,
          sort_order: sortBy === "deadline_at" || sortBy === "company" ? "asc" : "desc",
          limit: 100,
        }),
        apiClient.listResumes(50),
      ]);
      setApplications(appsResp.items);
      setTotal(appsResp.total);
      setResumes(resumesResp.items);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [selectedStages, searchQuery, sortBy]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      loadData();
    }, searchQuery ? 200 : 0);
    return () => window.clearTimeout(timer);
  }, [loadData, searchQuery]);

  const toggleStage = (stage: ApplicationStage) => {
    setSelectedStages((prev) =>
      prev.includes(stage) ? prev.filter((s) => s !== stage) : [...prev, stage]
    );
  };

  const handleOpenCreate = () => {
    setEditingApp(null);
    setModalOpen(true);
  };

  const handleOpenEdit = (app: ApplicationOut) => {
    setEditingApp(app);
    setModalOpen(true);
  };

  const handleSaved = (saved: ApplicationOut) => {
    setEditingApp(saved);
    loadData();
  };

  const handleStageChange = async (
    app: ApplicationOut,
    nextStage: ApplicationStage
  ) => {
    if (app.stage === nextStage) return;
    // Optimistic update
    setApplications((prev) =>
      prev.map((item) =>
        item.id === app.id ? { ...item, stage: nextStage } : item
      )
    );
    try {
      const updated = await apiClient.updateApplication(app.id, {
        stage: nextStage,
      });
      setApplications((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item))
      );
    } catch (err) {
      setError(extractErrorMessage(err));
      loadData();
    }
  };

  const handleDelete = async (app: ApplicationOut) => {
    if (!window.confirm(`Delete ${app.company} — ${app.role}? Its reminders will also be removed.`)) {
      return;
    }
    try {
      await apiClient.deleteApplication(app.id);
      setApplications((prev) => prev.filter((item) => item.id !== app.id));
      setTotal((prev) => Math.max(0, prev - 1));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-5">
      {/* Toolbar */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex flex-1 flex-col sm:flex-row gap-2.5">
          <div className="relative flex-1 max-w-md">
            <Search className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search company, role, or location..."
              className="w-full rounded-lg border border-slate-800 bg-slate-900 pl-9 pr-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
            />
          </div>

          <select
            value={sortBy}
            onChange={(e) =>
              setSortBy(
                e.target.value as
                  | "updated_at"
                  | "deadline_at"
                  | "match_score"
                  | "company"
              )
            }
            aria-label="Sort applications"
            className="rounded-lg border border-slate-800 bg-slate-900 px-3 py-2 text-sm text-slate-200 focus:border-indigo-500 focus:outline-none"
          >
            <option value="updated_at">Recently Updated</option>
            <option value="deadline_at">Soonest Deadline</option>
            <option value="match_score">Highest Match</option>
            <option value="company">Company (A–Z)</option>
          </select>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <div className="inline-flex rounded-lg border border-slate-800 bg-slate-900 p-0.5">
            <button
              type="button"
              onClick={() => setViewMode("table")}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs font-medium transition-colors ${
                viewMode === "table"
                  ? "bg-slate-800 text-slate-100"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <List className="h-3.5 w-3.5" />
              Table
            </button>
            <button
              type="button"
              onClick={() => setViewMode("board")}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs font-medium transition-colors ${
                viewMode === "board"
                  ? "bg-slate-800 text-slate-100"
                  : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Kanban className="h-3.5 w-3.5" />
              Board
            </button>
          </div>

          <button
            type="button"
            onClick={loadData}
            className="p-2 rounded-lg border border-slate-800 bg-slate-900 text-slate-400 hover:text-slate-100 hover:border-slate-700"
            title="Refresh"
            aria-label="Refresh applications"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          </button>

          <button
            type="button"
            onClick={handleOpenCreate}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3.5 py-2 text-sm font-medium text-white transition-colors"
          >
            <Plus className="h-4 w-4" />
            Add Role
          </button>
        </div>
      </div>

      {/* Stage Filter Pills */}
      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={() => setSelectedStages([])}
          className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
            selectedStages.length === 0
              ? "bg-indigo-500/20 text-indigo-200 border-indigo-500/40"
              : "bg-slate-900 text-slate-400 border-slate-800 hover:text-slate-200"
          }`}
        >
          All ({total})
        </button>
        {STAGES.map((stage) => {
          const active = selectedStages.includes(stage);
          const meta = STAGE_META[stage];
          return (
            <button
              key={stage}
              type="button"
              onClick={() => toggleStage(stage)}
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
                active
                  ? meta.badgeClass
                  : "bg-slate-900 text-slate-400 border-slate-800 hover:text-slate-200"
              }`}
            >
              <span className={`h-1.5 w-1.5 rounded-full ${meta.dotClass}`} />
              {meta.label}
            </button>
          );
        })}
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      {/* View */}
      {loading && applications.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-12 text-center text-sm text-slate-500">
          Loading applications...
        </div>
      ) : viewMode === "table" ? (
        <ApplicationTable
          applications={applications}
          onEdit={handleOpenEdit}
          onDelete={handleDelete}
          onStageChange={handleStageChange}
        />
      ) : (
        <ApplicationBoard
          applications={applications}
          onEdit={handleOpenEdit}
          onStageChange={handleStageChange}
        />
      )}

      <ApplicationModal
        open={modalOpen}
        application={editingApp}
        resumes={resumes}
        onClose={() => setModalOpen(false)}
        onSaved={handleSaved}
        onReminderCreated={loadData}
      />
    </div>
  );
}
