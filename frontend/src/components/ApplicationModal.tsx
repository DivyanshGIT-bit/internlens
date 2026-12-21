import { useEffect, useState, type FormEvent } from "react";
import { Bell, Loader2, Sparkles, X } from "lucide-react";
import type {
  ApplicationOut,
  ApplicationStage,
  MatcherProvider,
  MatchResultOut,
  ReminderChannel,
  ResumeSummary,
} from "../types/api";
import { apiClient } from "../lib/apiClient";
import {
  CHANNEL_OPTIONS,
  STAGES,
  STAGE_META,
  extractErrorMessage,
  fromDateTimeLocalInput,
  toDateTimeLocalInput,
} from "../lib/formatters";
import { MatchScoreBadge } from "./MatchScoreBadge";
import { SkillChips } from "./SkillChips";

interface ApplicationModalProps {
  open: boolean;
  application: ApplicationOut | null;
  resumes: ResumeSummary[];
  onClose: () => void;
  onSaved: (app: ApplicationOut) => void;
  onReminderCreated?: () => void;
}

export function ApplicationModal({
  open,
  application,
  resumes,
  onClose,
  onSaved,
  onReminderCreated,
}: ApplicationModalProps) {
  const isEditing = application !== null;

  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");
  const [location, setLocation] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [stage, setStage] = useState<ApplicationStage>("saved");
  const [deadlineLocal, setDeadlineLocal] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [notes, setNotes] = useState("");

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Resume match panel state
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [provider, setProvider] = useState<MatcherProvider>("tfidf");
  const [matching, setMatching] = useState(false);
  const [matchResult, setMatchResult] = useState<MatchResultOut | null>(null);
  const [matchError, setMatchError] = useState<string | null>(null);

  // Quick-add reminder state
  const [remAtLocal, setRemAtLocal] = useState("");
  const [remChannel, setRemChannel] = useState<ReminderChannel>("in_app");
  const [remMessage, setRemMessage] = useState("");
  const [remSaving, setRemSaving] = useState(false);
  const [remFeedback, setRemFeedback] = useState<string | null>(null);
  const [remError, setRemError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setError(null);
    setMatchError(null);
    setMatchResult(null);
    setRemFeedback(null);
    setRemError(null);

    if (application) {
      setCompany(application.company);
      setRole(application.role);
      setLocation(application.location ?? "");
      setSourceUrl(application.source_url ?? "");
      setStage(application.stage);
      setDeadlineLocal(toDateTimeLocalInput(application.deadline_at));
      setJobDescription(application.job_description ?? "");
      setNotes(application.notes ?? "");
      setSelectedResumeId(
        application.last_resume_id ?? resumes[0]?.id ?? ""
      );
      setRemMessage(`Follow up on ${application.company} — ${application.role}`);
      const defaultRemDate = new Date(Date.now() + 86_400_000);
      setRemAtLocal(toDateTimeLocalInput(defaultRemDate.toISOString()));
    } else {
      setCompany("");
      setRole("");
      setLocation("");
      setSourceUrl("");
      setStage("saved");
      setDeadlineLocal("");
      setJobDescription("");
      setNotes("");
      setSelectedResumeId(resumes[0]?.id ?? "");
      setRemMessage("");
      setRemAtLocal("");
    }
  }, [open, application, resumes]);

  if (!open) return null;

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const payload = {
        company: company.trim(),
        role: role.trim(),
        location: location.trim() || null,
        source_url: sourceUrl.trim() || null,
        stage,
        deadline_at: fromDateTimeLocalInput(deadlineLocal),
        job_description: jobDescription.trim() || null,
        notes: notes.trim() || null,
      };
      const saved = isEditing
        ? await apiClient.updateApplication(application.id, payload)
        : await apiClient.createApplication(payload);
      onSaved(saved);
      onClose();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleRunMatch = async () => {
    if (!selectedResumeId) {
      setMatchError("Select a resume first.");
      return;
    }
    if (!jobDescription.trim()) {
      setMatchError("Paste a job description first.");
      return;
    }

    setMatching(true);
    setMatchError(null);
    try {
      if (isEditing) {
        // Save JD changes first if modified so backend matches latest text
        if (jobDescription.trim() !== (application.job_description ?? "").trim()) {
          await apiClient.updateApplication(application.id, {
            job_description: jobDescription.trim(),
          });
        }
        const res = await apiClient.matchApplication(application.id, {
          resume_id: selectedResumeId,
          provider,
        });
        setMatchResult(res.match);
        onSaved(res.application);
      } else {
        const preview = await apiClient.previewMatch({
          resume_id: selectedResumeId,
          job_description: jobDescription.trim(),
          provider,
        });
        setMatchResult(preview);
      }
    } catch (err) {
      setMatchError(extractErrorMessage(err));
    } finally {
      setMatching(false);
    }
  };

  const handleCreateReminder = async () => {
    if (!isEditing) return;
    const remindAt = fromDateTimeLocalInput(remAtLocal);
    if (!remindAt) {
      setRemError("Choose a valid reminder date and time.");
      return;
    }
    if (!remMessage.trim()) {
      setRemError("Enter a reminder message.");
      return;
    }

    setRemSaving(true);
    setRemError(null);
    setRemFeedback(null);
    try {
      await apiClient.createReminder({
        application_id: application.id,
        remind_at: remindAt,
        channel: remChannel,
        message: remMessage.trim(),
      });
      setRemFeedback("Reminder scheduled.");
      onReminderCreated?.();
    } catch (err) {
      setRemError(extractErrorMessage(err));
    } finally {
      setRemSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm">
      <div className="w-full max-w-4xl max-h-[90vh] rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl flex flex-col overflow-hidden">
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-slate-100">
              {isEditing ? `${application.company} — ${application.role}` : "New Application"}
            </h2>
            <p className="text-xs text-slate-400">
              {isEditing
                ? "Update details, run resume matching, or schedule a reminder."
                : "Add a role to track and optionally preview your resume match score."}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800"
            aria-label="Close modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-6 grid grid-cols-1 lg:grid-cols-5 gap-6">
          {/* Left: Form */}
          <form onSubmit={handleSave} id="app-form" className="lg:col-span-3 space-y-4">
            {error && (
              <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
                {error}
              </div>
            )}

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="block">
                <span className="text-xs font-medium text-slate-300">Company *</span>
                <input
                  required
                  value={company}
                  onChange={(e) => setCompany(e.target.value)}
                  placeholder="e.g. Stripe"
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
                />
              </label>

              <label className="block">
                <span className="text-xs font-medium text-slate-300">Role *</span>
                <input
                  required
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  placeholder="e.g. SWE Intern"
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
                />
              </label>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <label className="block">
                <span className="text-xs font-medium text-slate-300">Stage</span>
                <select
                  value={stage}
                  onChange={(e) => setStage(e.target.value as ApplicationStage)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
                >
                  {STAGES.map((st) => (
                    <option key={st} value={st}>
                      {STAGE_META[st].label}
                    </option>
                  ))}
                </select>
              </label>

              <label className="block">
                <span className="text-xs font-medium text-slate-300">Location</span>
                <input
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  placeholder="Bengaluru / Remote"
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
                />
              </label>

              <label className="block">
                <span className="text-xs font-medium text-slate-300">Deadline</span>
                <input
                  type="datetime-local"
                  value={deadlineLocal}
                  onChange={(e) => setDeadlineLocal(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
                />
              </label>
            </div>

            <label className="block">
              <span className="text-xs font-medium text-slate-300">Posting URL</span>
              <input
                type="url"
                value={sourceUrl}
                onChange={(e) => setSourceUrl(e.target.value)}
                placeholder="https://careers.company.com/..."
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
              />
            </label>

            <label className="block">
              <span className="text-xs font-medium text-slate-300">Job Description</span>
              <textarea
                rows={6}
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                placeholder="Paste the job description here to run resume matching..."
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30 font-mono text-xs"
              />
            </label>

            <label className="block">
              <span className="text-xs font-medium text-slate-300">Notes</span>
              <textarea
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Referral contact, OA topics, interview prep notes..."
                className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
              />
            </label>
          </form>

          {/* Right: Matcher + Quick Reminder */}
          <div className="lg:col-span-2 space-y-4">
            {/* Resume Matcher Panel */}
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-100 inline-flex items-center gap-1.5">
                  <Sparkles className="h-4 w-4 text-indigo-400" />
                  Resume Match
                </h3>
                <MatchScoreBadge score={matchResult?.score ?? application?.match_score} />
              </div>

              {resumes.length === 0 ? (
                <p className="text-xs text-slate-500">
                  Upload a resume in the Resumes tab to enable matching.
                </p>
              ) : (
                <>
                  <select
                    value={selectedResumeId}
                    onChange={(e) => setSelectedResumeId(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-100 focus:border-indigo-500 focus:outline-none"
                  >
                    {resumes.map((res) => (
                      <option key={res.id} value={res.id}>
                        {res.title} ({res.parsed_skills.length} skills)
                      </option>
                    ))}
                  </select>

                  <div className="flex items-center gap-2">
                    <select
                      value={provider}
                      onChange={(e) => setProvider(e.target.value as MatcherProvider)}
                      className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-2 text-xs text-slate-200 focus:outline-none"
                    >
                      <option value="tfidf">TF-IDF</option>
                      <option value="llm">LLM</option>
                    </select>
                    <button
                      type="button"
                      disabled={matching || !selectedResumeId}
                      onClick={handleRunMatch}
                      className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-3 py-2 text-xs font-semibold text-white transition-colors"
                    >
                      {matching ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Sparkles className="h-3.5 w-3.5" />
                      )}
                      {isEditing ? "Match & Save" : "Preview Match"}
                    </button>
                  </div>
                </>
              )}

              {matchError && (
                <p className="text-xs text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded-lg px-2.5 py-1.5">
                  {matchError}
                </p>
              )}

              {matchResult && (
                <div className="space-y-2.5 pt-2 border-t border-slate-800">
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="rounded-lg bg-slate-900 border border-slate-800 p-2">
                      <span className="text-slate-500 block">TF-IDF Sim</span>
                      <span className="font-mono font-semibold text-slate-200">
                        {(matchResult.similarity * 100).toFixed(0)}%
                      </span>
                    </div>
                    <div className="rounded-lg bg-slate-900 border border-slate-800 p-2">
                      <span className="text-slate-500 block">Skill Cov</span>
                      <span className="font-mono font-semibold text-slate-200">
                        {(matchResult.skill_coverage * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                  <p className="text-xs text-slate-400 leading-relaxed">
                    {matchResult.explanation}
                  </p>
                  <div>
                    <p className="text-[11px] font-medium text-emerald-300 mb-1">
                      Matched ({matchResult.matched_skills.length})
                    </p>
                    <SkillChips
                      skills={matchResult.matched_skills}
                      variant="matched"
                      emptyLabel="None"
                    />
                  </div>
                  <div>
                    <p className="text-[11px] font-medium text-rose-300 mb-1">
                      Missing ({matchResult.missing_skills.length})
                    </p>
                    <SkillChips
                      skills={matchResult.missing_skills}
                      variant="missing"
                      emptyLabel="No skill gaps detected!"
                    />
                  </div>
                </div>
              )}

              {!matchResult && application && application.missing_skills.length > 0 && (
                <div className="pt-2 border-t border-slate-800">
                  <p className="text-[11px] font-medium text-slate-400 mb-1">
                    Last saved missing skills
                  </p>
                  <SkillChips skills={application.missing_skills} variant="missing" />
                </div>
              )}
            </div>

            {/* Quick-Add Reminder */}
            {isEditing && (
              <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-2.5">
                <h3 className="text-sm font-semibold text-slate-100 inline-flex items-center gap-1.5">
                  <Bell className="h-4 w-4 text-amber-400" />
                  Quick Reminder
                </h3>
                <input
                  type="datetime-local"
                  value={remAtLocal}
                  onChange={(e) => setRemAtLocal(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-100 focus:outline-none"
                />
                <select
                  value={remChannel}
                  onChange={(e) => setRemChannel(e.target.value as ReminderChannel)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-100 focus:outline-none"
                >
                  {CHANNEL_OPTIONS.map((ch) => (
                    <option key={ch.value} value={ch.value}>
                      {ch.label}
                    </option>
                  ))}
                </select>
                <input
                  value={remMessage}
                  onChange={(e) => setRemMessage(e.target.value)}
                  placeholder="Reminder message..."
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-100 placeholder:text-slate-600 focus:outline-none"
                />
                {remError && <p className="text-xs text-rose-300">{remError}</p>}
                {remFeedback && <p className="text-xs text-emerald-300">{remFeedback}</p>}
                <button
                  type="button"
                  disabled={remSaving}
                  onClick={handleCreateReminder}
                  className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/15 hover:bg-amber-500/25 disabled:opacity-50 px-3 py-1.5 text-xs font-medium text-amber-200 transition-colors"
                >
                  {remSaving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Bell className="h-3.5 w-3.5" />}
                  Schedule Reminder
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-3.5 border-t border-slate-800 bg-slate-900/90 flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-lg border border-slate-700 text-xs font-medium text-slate-300 hover:bg-slate-800 transition-colors"
          >
            Cancel
          </button>
          <button
            type="submit"
            form="app-form"
            disabled={saving}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-xs font-semibold text-white transition-colors"
          >
            {saving && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            {isEditing ? "Save Changes" : "Create Application"}
          </button>
        </div>
      </div>
    </div>
  );
}
