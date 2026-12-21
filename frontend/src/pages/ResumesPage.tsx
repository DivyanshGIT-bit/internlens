import { useCallback, useEffect, useState } from "react";
import {
  FileText,
  Loader2,
  Plus,
  RefreshCw,
  Trash2,
} from "lucide-react";
import type { ResumeOut, ResumeSummary } from "../types/api";
import { apiClient } from "../lib/apiClient";
import { extractErrorMessage, formatDateTime } from "../lib/formatters";
import { ResumeUpload } from "../components/ResumeUpload";
import { SkillChips } from "../components/SkillChips";

export function ResumesPage() {
  const [resumes, setResumes] = useState<ResumeSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [selectedDetail, setSelectedDetail] = useState<ResumeOut | null>(null);

  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [titleDraft, setTitleDraft] = useState("");
  const [newSkill, setNewSkill] = useState("");

  const loadList = useCallback(async (preferredId?: string) => {
    setLoadingList(true);
    setError(null);
    try {
      const resp = await apiClient.listResumes(50);
      setResumes(resp.items);
      const nextId = preferredId ?? selectedId ?? resp.items[0]?.id ?? null;
      if (nextId && resp.items.some((r) => r.id === nextId)) {
        setSelectedId(nextId);
      } else {
        setSelectedId(resp.items[0]?.id ?? null);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoadingList(false);
    }
  }, [selectedId]);

  useEffect(() => {
    loadList();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!selectedId) {
      setSelectedDetail(null);
      return;
    }
    let cancelled = false;
    setLoadingDetail(true);
    apiClient
      .getResume(selectedId)
      .then((detail) => {
        if (!cancelled) {
          setSelectedDetail(detail);
          setTitleDraft(detail.title);
        }
      })
      .catch((err) => {
        if (!cancelled) setError(extractErrorMessage(err));
      })
      .finally(() => {
        if (!cancelled) setLoadingDetail(false);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId]);

  const handleUploaded = (resume: ResumeOut) => {
    setSelectedDetail(resume);
    setTitleDraft(resume.title);
    setSelectedId(resume.id);
    loadList(resume.id);
  };

  const syncUpdatedResume = (updated: ResumeOut) => {
    setSelectedDetail(updated);
    setTitleDraft(updated.title);
    setResumes((prev) =>
      prev.map((item) =>
        item.id === updated.id
          ? {
              id: updated.id,
              title: updated.title,
              file_name: updated.file_name,
              parsed_skills: updated.parsed_skills,
              uploaded_at: updated.uploaded_at,
            }
          : item
      )
    );
  };

  const handleRename = async () => {
    if (!selectedDetail || !titleDraft.trim()) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await apiClient.updateResume(selectedDetail.id, {
        title: titleDraft.trim(),
      });
      syncUpdatedResume(updated);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleAddSkill = async () => {
    if (!selectedDetail || !newSkill.trim()) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await apiClient.updateResume(selectedDetail.id, {
        parsed_skills: [...selectedDetail.parsed_skills, newSkill.trim()],
      });
      setNewSkill("");
      syncUpdatedResume(updated);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleRemoveSkill = async (skillToRemove: string) => {
    if (!selectedDetail) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await apiClient.updateResume(selectedDetail.id, {
        parsed_skills: selectedDetail.parsed_skills.filter(
          (s) => s !== skillToRemove
        ),
      });
      syncUpdatedResume(updated);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleReparse = async () => {
    if (!selectedDetail) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await apiClient.updateResume(selectedDetail.id, {
        reparse: true,
      });
      syncUpdatedResume(updated);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (resume: ResumeSummary) => {
    if (!window.confirm(`Delete resume "${resume.title}"? Matched applications keep their last score.`)) {
      return;
    }
    try {
      await apiClient.deleteResume(resume.id);
      const remaining = resumes.filter((item) => item.id !== resume.id);
      setResumes(remaining);
      if (selectedId === resume.id) {
        setSelectedId(remaining[0]?.id ?? null);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <ResumeUpload onUploaded={handleUploaded} />

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Saved Resumes List */}
        <section className="rounded-xl border border-slate-800 bg-slate-900/70 overflow-hidden">
          <header className="px-4 py-3 border-b border-slate-800 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-100">
              Saved Resumes ({resumes.length})
            </h2>
            <button
              type="button"
              onClick={() => loadList()}
              className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800"
              aria-label="Refresh resumes"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loadingList ? "animate-spin" : ""}`} />
            </button>
          </header>

          {loadingList && resumes.length === 0 ? (
            <div className="p-8 text-center text-xs text-slate-500">
              Loading resumes...
            </div>
          ) : resumes.length === 0 ? (
            <div className="p-8 text-center text-xs text-slate-500">
              No resumes uploaded yet.
            </div>
          ) : (
            <ul className="divide-y divide-slate-800/80">
              {resumes.map((res) => {
                const active = res.id === selectedId;
                return (
                  <li
                    key={res.id}
                    className={`p-3.5 flex items-start justify-between gap-2 cursor-pointer transition-colors ${
                      active ? "bg-indigo-500/10" : "hover:bg-slate-800/40"
                    }`}
                    onClick={() => setSelectedId(res.id)}
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <FileText
                          className={`h-4 w-4 shrink-0 ${
                            active ? "text-indigo-400" : "text-slate-500"
                          }`}
                        />
                        <span className="text-sm font-medium text-slate-100 truncate">
                          {res.title}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-500 font-mono">
                        {res.parsed_skills.length} skills · {formatDateTime(res.uploaded_at)}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDelete(res);
                      }}
                      className="p-1.5 rounded-lg text-slate-500 hover:text-rose-300 hover:bg-slate-800"
                      title="Delete resume"
                      aria-label={`Delete ${res.title}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        {/* Inspector */}
        <section className="lg:col-span-2 rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-5">
          {loadingDetail ? (
            <div className="py-16 flex items-center justify-center gap-2 text-sm text-slate-400">
              <Loader2 className="h-4 w-4 animate-spin" />
              Loading resume details...
            </div>
          ) : !selectedDetail ? (
            <div className="py-16 text-center text-sm text-slate-500">
              Select a resume from the left to inspect its extracted text and skills.
            </div>
          ) : (
            <>
              {/* Rename row */}
              <div className="flex flex-col sm:flex-row sm:items-end gap-2.5 pb-4 border-b border-slate-800">
                <label className="flex-1 block">
                  <span className="text-xs font-medium text-slate-400">Title</span>
                  <input
                    value={titleDraft}
                    onChange={(e) => setTitleDraft(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none"
                  />
                </label>
                <button
                  type="button"
                  disabled={saving || titleDraft.trim() === selectedDetail.title}
                  onClick={handleRename}
                  className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-xs font-medium text-slate-200 transition-colors"
                >
                  Rename
                </button>
                <button
                  type="button"
                  disabled={saving}
                  onClick={handleReparse}
                  className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg border border-indigo-500/30 bg-indigo-500/15 hover:bg-indigo-500/25 disabled:opacity-40 text-xs font-medium text-indigo-200 transition-colors"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${saving ? "animate-spin" : ""}`} />
                  Re-parse Skills
                </button>
              </div>

              {/* Parsed Skills Editor */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-slate-100">
                    Parsed Skills ({selectedDetail.parsed_skills.length})
                  </h3>
                  {selectedDetail.file_name && (
                    <span className="text-xs font-mono text-slate-500">
                      {selectedDetail.file_name}
                    </span>
                  )}
                </div>

                <SkillChips
                  skills={selectedDetail.parsed_skills}
                  variant="parsed"
                  emptyLabel="No skills extracted yet. Add skills manually or click Re-parse."
                  onRemove={handleRemoveSkill}
                />

                <div className="flex gap-2">
                  <input
                    value={newSkill}
                    onChange={(e) => setNewSkill(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        handleAddSkill();
                      }
                    }}
                    placeholder="Add skill (e.g. FastAPI, Rust, STM32)..."
                    className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none"
                  />
                  <button
                    type="button"
                    disabled={saving || !newSkill.trim()}
                    onClick={handleAddSkill}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-xs font-medium text-white"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    Add
                  </button>
                </div>
              </div>

              {/* Raw Text Preview */}
              <div className="space-y-2">
                <h3 className="text-sm font-semibold text-slate-100">
                  Extracted Raw Text
                </h3>
                <pre className="max-h-80 overflow-y-auto rounded-xl border border-slate-800 bg-slate-950 p-4 text-xs font-mono text-slate-300 whitespace-pre-wrap leading-relaxed">
                  {selectedDetail.raw_text}
                </pre>
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  );
}
