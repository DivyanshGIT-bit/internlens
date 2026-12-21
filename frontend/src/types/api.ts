export type ApplicationStage =
  | "saved"
  | "applied"
  | "oa"
  | "interview"
  | "offer"
  | "rejected";

export type ReminderChannel = "in_app" | "console" | "email" | "webhook";
export type ReminderStatus = "pending" | "sent" | "failed" | "cancelled";
export type MatcherProvider = "tfidf" | "llm";

export interface Paginated<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface ErrorDetail {
  code: string;
  message: string;
  details?: unknown;
}

export interface ErrorResponse {
  error: ErrorDetail;
}

export interface HealthOut {
  status: "ok" | "degraded" | string;
  service: string;
  database: string;
  matcher_provider: string;
  timestamp: string;
}

export interface UpcomingDeadlineItem {
  id: string;
  company: string;
  role: string;
  stage: ApplicationStage;
  deadline_at: string;
  days_remaining: number;
  match_score: number | null;
}

// --- Resumes ---

export interface ResumeSummary {
  id: string;
  title: string;
  file_name: string | null;
  parsed_skills: string[];
  uploaded_at: string;
}

export interface ResumeOut extends ResumeSummary {
  raw_text: string;
}

export interface ResumeUpdate {
  title?: string;
  parsed_skills?: string[];
  reparse?: boolean;
}

// --- Applications ---

export interface ApplicationCreate {
  company: string;
  role: string;
  location?: string | null;
  source_url?: string | null;
  stage?: ApplicationStage;
  deadline_at?: string | null;
  job_description?: string | null;
  notes?: string | null;
}

export interface ApplicationUpdate {
  company?: string;
  role?: string;
  location?: string | null;
  source_url?: string | null;
  stage?: ApplicationStage;
  deadline_at?: string | null;
  job_description?: string | null;
  match_score?: number | null;
  missing_skills?: string[];
  notes?: string | null;
}

export interface ApplicationOut {
  id: string;
  company: string;
  role: string;
  location: string | null;
  source_url: string | null;
  stage: ApplicationStage;
  deadline_at: string | null;
  job_description: string | null;
  match_score: number | null;
  missing_skills: string[];
  notes: string | null;
  last_resume_id: string | null;
  reminder_count: number;
  created_at: string;
  updated_at: string;
}

export interface ApplicationStatsOut {
  total_applications: number;
  active_applications: number;
  by_stage: Record<ApplicationStage, number>;
  average_match_score: number | null;
  due_soon_count: number;
  due_within_days: number;
  upcoming_deadlines: UpcomingDeadlineItem[];
}

export interface ApplicationListParams {
  stage?: ApplicationStage[];
  q?: string;
  has_deadline?: boolean;
  due_within_days?: number;
  min_score?: number;
  sort_by?: "updated_at" | "deadline_at" | "match_score" | "company";
  sort_order?: "asc" | "desc";
  limit?: number;
  offset?: number;
}

// --- Matching ---

export interface MatchRequest {
  resume_id?: string;
  resume_text?: string;
  application_id?: string;
  job_description?: string;
  provider?: MatcherProvider;
}

export interface ApplicationMatchRequest {
  resume_id: string;
  provider?: MatcherProvider;
}

export interface MatchResultOut {
  score: number;
  similarity: number;
  skill_coverage: number;
  matched_skills: string[];
  missing_skills: string[];
  provider: string;
  explanation: string;
}

export interface ApplicationMatchOut {
  application: ApplicationOut;
  match: MatchResultOut;
}

// --- Reminders & Digests ---

export interface ReminderCreate {
  application_id: string;
  remind_at: string;
  channel?: ReminderChannel;
  message: string;
}

export interface ReminderUpdate {
  remind_at?: string;
  channel?: ReminderChannel;
  status?: ReminderStatus;
  message?: string;
}

export interface ReminderOut {
  id: string;
  application_id: string;
  remind_at: string;
  channel: ReminderChannel;
  status: ReminderStatus;
  message: string;
  sent_at: string | null;
}

export interface ReminderListParams {
  application_id?: string;
  status?: ReminderStatus;
  channel?: ReminderChannel;
  due_before?: string;
  limit?: number;
  offset?: number;
}

export interface ProcessDueItemResult {
  reminder_id: string;
  application_id: string;
  channel: ReminderChannel;
  status: ReminderStatus;
  detail: string | null;
}

export interface ProcessDueOut {
  checked_at: string;
  dry_run: boolean;
  found: number;
  sent: number;
  failed: number;
  results: ProcessDueItemResult[];
}

export interface DigestRequest {
  window_days?: number;
  channel?: ReminderChannel;
  dry_run?: boolean;
}

export interface DigestOut {
  generated_at: string;
  window_days: number;
  upcoming_deadlines: UpcomingDeadlineItem[];
  pending_reminders: ReminderOut[];
  summary_text: string;
}

export interface DigestRunOut extends DigestOut {
  channel: ReminderChannel;
  dry_run: boolean;
  dispatched: boolean;
  dispatch_detail: string | null;
}
