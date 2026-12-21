import { useRef, useState, type DragEvent } from "react";
import { FileUp, Loader2, UploadCloud } from "lucide-react";
import type { ResumeOut } from "../types/api";
import { apiClient } from "../lib/apiClient";
import { extractErrorMessage } from "../lib/formatters";

interface ResumeUploadProps {
  onUploaded: (resume: ResumeOut) => void;
}

const ACCEPTED_EXT = [".pdf", ".txt", ".md"];

export function ResumeUpload({ onUploaded }: ResumeUploadProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [title, setTitle] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastUploaded, setLastUploaded] = useState<string | null>(null);

  const handleFile = async (file: File | undefined) => {
    if (!file) return;
    const lower = file.name.toLowerCase();
    const ok = ACCEPTED_EXT.some((ext) => lower.endsWith(ext));
    if (!ok) {
      setError(`Unsupported file type. Upload one of: ${ACCEPTED_EXT.join(", ")}`);
      return;
    }

    setUploading(true);
    setError(null);
    setLastUploaded(null);
    try {
      const uploaded = await apiClient.uploadResume(file, title);
      setLastUploaded(uploaded.title);
      setTitle("");
      if (inputRef.current) inputRef.current.value = "";
      onUploaded(uploaded);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    handleFile(e.dataTransfer.files?.[0]);
  };

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-end gap-3">
        <label className="flex-1 block">
          <span className="text-xs font-medium text-slate-300">
            Resume Title (optional)
          </span>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g. SDE Intern Resume — 2027"
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/30"
          />
        </label>
        <button
          type="button"
          disabled={uploading}
          onClick={() => inputRef.current?.click()}
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-4 py-2 text-sm font-medium text-white transition-colors"
        >
          {uploading ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <FileUp className="h-4 w-4" />
          )}
          Choose File
        </button>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => !uploading && inputRef.current?.click()}
        className={`rounded-xl border-2 border-dashed p-8 text-center cursor-pointer transition-colors ${
          dragging
            ? "border-indigo-400 bg-indigo-500/10"
            : "border-slate-700 bg-slate-950/50 hover:border-slate-600"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.txt,.md"
          onChange={(e) => handleFile(e.target.files?.[0])}
          className="hidden"
        />
        <UploadCloud className="h-8 w-8 mx-auto text-indigo-400" />
        <p className="mt-2 text-sm font-medium text-slate-200">
          {uploading ? "Extracting text & parsing skills..." : "Drag and drop your resume here"}
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Supports PDF, TXT, and Markdown (max 5 MB)
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}
      {lastUploaded && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-200">
          Uploaded and parsed <span className="font-semibold">{lastUploaded}</span>.
        </div>
      )}
    </div>
  );
}
