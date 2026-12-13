import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, FileAudio, FileText, Loader2, Upload } from "lucide-react";
import { apiFetch } from "../lib/api";
import { SeriesItem } from "../lib/types";
import { AppShell } from "../components/AppShell";

export const UploadPage: React.FC = () => {
  const navigate = useNavigate();
  const [title, setTitle] = useState("");
  const [tags, setTags] = useState("Product,Engineering");
  const [seriesId, setSeriesId] = useState<string>("");
  const [file, setFile] = useState<File | null>(null);

  const { data: seriesList = [] } = useQuery<SeriesItem[]>({
    queryKey: ["series-list"],
    queryFn: () => apiFetch<SeriesItem[]>("/series"),
  });
  const [jobId, setJobId] = useState<number | null>(null);
  const [statusInfo, setStatusInfo] = useState<{
    status: string;
    progress: number;
    status_message: string;
    error_message?: string | null;
  } | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!jobId) return;
    const interval = setInterval(async () => {
      try {
        const s = await apiFetch<any>(`/meetings/${jobId}/status`);
        setStatusInfo(s);
        if (s.status === "completed" || s.status === "failed") {
          clearInterval(interval);
        }
      } catch (err: any) {
        setError(err.message);
        clearInterval(interval);
      }
    }, 1000);
    return () => clearInterval(interval);
  }, [jobId]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Please select an audio or transcript file.");
      return;
    }
    setUploading(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("title", title || file.name.replace(/\.[^.]+$/, ""));
      fd.append("tags", tags);
      if (seriesId) {
        fd.append("series_id", seriesId);
      }

      const res = await apiFetch<any>("/meetings/upload", {
        method: "POST",
        body: fd,
      });
      setJobId(res.id);
      setStatusInfo(res);
    } catch (err: any) {
      setError(err.message || "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6">
        <div>
          <p className="font-mono text-xs uppercase tracking-widest text-[#9A978D]">
            Ingest &amp; Audit Pipeline
          </p>
          <h1 className="font-serif text-3xl sm:text-4xl mt-1">
            Upload Audio or Transcript
          </h1>
          <p className="text-sm text-[#9A978D] mt-1">
            Supports MP3, WAV, M4A, MP4 (normalized via FFmpeg + Whisper) and TXT, VTT, SRT, DOCX transcripts.
          </p>
        </div>

        {error && (
          <div className="rounded-lg border border-[#EF4444]/40 bg-[#EF4444]/10 p-3 font-mono text-xs text-[#EF4444]">
            {error}
          </div>
        )}

        <form
          onSubmit={handleUpload}
          className="rounded-xl border border-[#232732] bg-[#111318] p-6 space-y-5"
        >
          <div>
            <label className="block font-mono text-xs text-[#9A978D] mb-1.5">
              Meeting Title
            </label>
            <input
              type="text"
              required
              placeholder="e.g. Q4 API Cutover Architecture Sync"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3.5 py-2.5 text-sm focus:border-[#22C55E] focus:outline-none"
            />
          </div>

          <div>
            <label className="block font-mono text-xs text-[#9A978D] mb-1.5">
              Meeting Series (optional — enables cross-meeting follow-through tracking)
            </label>
            <select
              value={seriesId}
              onChange={(e) => setSeriesId(e.target.value)}
              className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3.5 py-2.5 text-sm focus:border-[#22C55E] focus:outline-none"
            >
              <option value="">Standalone meeting (no series)</option>
              {seriesList.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-mono text-xs text-[#9A978D] mb-1.5">
              Tags (comma-separated)
            </label>
            <input
              type="text"
              value={tags}
              onChange={(e) => setTags(e.target.value)}
              className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3.5 py-2.5 text-sm focus:border-[#22C55E] focus:outline-none"
            />
          </div>

          <div>
            <label className="block font-mono text-xs text-[#9A978D] mb-1.5">
              Meeting File
            </label>
            <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-[#2C3242] bg-[#0A0B0E] p-8 cursor-pointer hover:border-[#22C55E] transition-colors">
              <div className="flex items-center gap-3 text-[#9A978D] mb-2">
                <FileAudio className="w-6 h-6" />
                <FileText className="w-6 h-6" />
              </div>
              <span className="text-sm font-medium text-[#F6F5F0]">
                {file ? file.name : "Click to select audio or transcript"}
              </span>
              <span className="font-mono text-[11px] text-[#9A978D] mt-1">
                .mp3 .wav .m4a .mp4 .txt .vtt .srt .docx (max 200 MB)
              </span>
              <input
                type="file"
                accept=".mp3,.wav,.m4a,.mp4,.txt,.vtt,.srt,.docx"
                className="hidden"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </label>
          </div>

          <button
            type="submit"
            disabled={uploading || !file}
            className="w-full inline-flex items-center justify-center gap-2 rounded bg-[#22C55E] text-[#0A0B0E] font-medium py-2.5 text-sm hover:bg-[#16A34A] disabled:opacity-50 transition-colors"
          >
            <Upload className="w-4 h-4" />
            {uploading ? "Uploading..." : "Start Audit Job"}
          </button>
        </form>

        {statusInfo && (
          <div className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                {statusInfo.status === "completed" ? (
                  <CheckCircle2 className="w-5 h-5 text-[#22C55E]" />
                ) : (
                  <Loader2 className="w-5 h-5 text-[#F59E0B] animate-spin" />
                )}
                <span className="font-mono text-xs uppercase">
                  Status: {statusInfo.status}
                </span>
              </div>
              <span className="font-mono text-xs text-[#9A978D]">
                {statusInfo.progress}%
              </span>
            </div>

            <div className="h-2 rounded-full bg-[#0A0B0E] overflow-hidden border border-[#232732]">
              <div
                className="h-full bg-[#22C55E] transition-all duration-300"
                style={{ width: `${statusInfo.progress}%` }}
              />
            </div>

            <p className="text-xs text-[#D5D2C8]">{statusInfo.status_message}</p>

            {statusInfo.status === "completed" && jobId && (
              <div className="pt-2 flex gap-3">
                <button
                  onClick={() => navigate(`/meetings/${jobId}/review`)}
                  className="px-4 py-2 rounded bg-[#F6F5F0] text-[#0A0B0E] text-xs font-mono font-semibold"
                >
                  Open Review Gate →
                </button>
                <button
                  onClick={() => navigate(`/meetings/${jobId}`)}
                  className="px-4 py-2 rounded border border-[#2C3242] text-xs font-mono"
                >
                  Inspect Transcript &amp; Proof
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
};
