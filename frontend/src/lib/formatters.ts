import type {
  ApplicationStage,
  ReminderChannel,
  ReminderStatus,
} from "../types/api";

export const STAGES: ApplicationStage[] = [
  "saved",
  "applied",
  "oa",
  "interview",
  "offer",
  "rejected",
];

export const STAGE_META: Record<
  ApplicationStage,
  {
    label: string;
    badgeClass: string;
    dotClass: string;
    columnBorderClass: string;
    barClass: string;
  }
> = {
  saved: {
    label: "Saved",
    badgeClass: "bg-slate-800 text-slate-300 border-slate-700",
    dotClass: "bg-slate-400",
    columnBorderClass: "border-t-slate-500",
    barClass: "bg-slate-500",
  },
  applied: {
    label: "Applied",
    badgeClass: "bg-blue-500/15 text-blue-300 border-blue-500/30",
    dotClass: "bg-blue-400",
    columnBorderClass: "border-t-blue-500",
    barClass: "bg-blue-500",
  },
  oa: {
    label: "OA",
    badgeClass: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    dotClass: "bg-amber-400",
    columnBorderClass: "border-t-amber-500",
    barClass: "bg-amber-500",
  },
  interview: {
    label: "Interview",
    badgeClass: "bg-violet-500/15 text-violet-300 border-violet-500/30",
    dotClass: "bg-violet-400",
    columnBorderClass: "border-t-violet-500",
    barClass: "bg-violet-500",
  },
  offer: {
    label: "Offer",
    badgeClass: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    dotClass: "bg-emerald-400",
    columnBorderClass: "border-t-emerald-500",
    barClass: "bg-emerald-500",
  },
  rejected: {
    label: "Rejected",
    badgeClass: "bg-rose-500/15 text-rose-300 border-rose-500/30",
    dotClass: "bg-rose-400",
    columnBorderClass: "border-t-rose-500",
    barClass: "bg-rose-500",
  },
};

export const REMINDER_STATUS_META: Record<
  ReminderStatus,
  { label: string; badgeClass: string }
> = {
  pending: {
    label: "Pending",
    badgeClass: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  },
  sent: {
    label: "Sent",
    badgeClass: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  },
  failed: {
    label: "Failed",
    badgeClass: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  },
  cancelled: {
    label: "Cancelled",
    badgeClass: "bg-slate-800 text-slate-400 border-slate-700",
  },
};

export const CHANNEL_OPTIONS: { value: ReminderChannel; label: string }[] = [
  { value: "in_app", label: "In-App" },
  { value: "console", label: "Console Log" },
  { value: "webhook", label: "Webhook" },
  { value: "email", label: "Email (stub)" },
];

export function getMatchScoreMeta(score: number | null | undefined): {
  label: string;
  badgeClass: string;
  barClass: string;
} {
  if (score === null || score === undefined) {
    return {
      label: "—",
      badgeClass: "bg-slate-800/80 text-slate-400 border-slate-700",
      barClass: "bg-slate-600",
    };
  }
  if (score >= 70) {
    return {
      label: `${score.toFixed(0)}%`,
      badgeClass: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
      barClass: "bg-emerald-500",
    };
  }
  if (score >= 45) {
    return {
      label: `${score.toFixed(0)}%`,
      badgeClass: "bg-amber-500/15 text-amber-300 border-amber-500/30",
      barClass: "bg-amber-500",
    };
  }
  return {
    label: `${score.toFixed(0)}%`,
    badgeClass: "bg-rose-500/15 text-rose-300 border-rose-500/30",
    barClass: "bg-rose-500",
  };
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function getDeadlineBadge(iso: string | null | undefined): {
  text: string;
  className: string;
} | null {
  if (!iso) return null;
  const deadline = new Date(iso);
  if (Number.isNaN(deadline.getTime())) return null;
  const diffMs = deadline.getTime() - Date.now();
  const days = Math.ceil(diffMs / 86_400_000);

  if (days < 0) {
    return {
      text: `${Math.abs(days)}d overdue`,
      className: "text-rose-300 bg-rose-500/15 border-rose-500/30",
    };
  }
  if (days === 0) {
    return {
      text: "Due today",
      className: "text-amber-300 bg-amber-500/15 border-amber-500/30",
    };
  }
  if (days <= 3) {
    return {
      text: `In ${days}d`,
      className: "text-amber-300 bg-amber-500/15 border-amber-500/30",
    };
  }
  if (days <= 7) {
    return {
      text: `In ${days}d`,
      className: "text-sky-300 bg-sky-500/15 border-sky-500/30",
    };
  }
  return {
    text: formatDate(iso),
    className: "text-slate-300 bg-slate-800 border-slate-700",
  };
}

export function toDateTimeLocalInput(iso: string | null | undefined): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const offsetMs = date.getTimezoneOffset() * 60_000;
  return new Date(date.getTime() - offsetMs).toISOString().slice(0, 16);
}

export function fromDateTimeLocalInput(value: string): string | null {
  if (!value.trim()) return null;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return null;
  return date.toISOString();
}

export function extractErrorMessage(err: unknown): string {
  if (err instanceof Error) return err.message;
  return "Something went wrong. Please try again.";
}
