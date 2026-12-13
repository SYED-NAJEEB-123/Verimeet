import React, { useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Download,
  Play,
  Volume2,
} from "lucide-react";
import { apiAssetUrl, apiFetch, getToken } from "../lib/api";
import { MeetingReview } from "../lib/types";
import { AppShell } from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";

export const MeetingDetailPage: React.FC = () => {
  const { id } = useParams();
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const segRefs = useRef<Record<number, HTMLDivElement | null>>({});
  const [activeSegment, setActiveSegment] = useState<number | null>(null);
  const [expandedDecision, setExpandedDecision] = useState<number | null>(null);

  const { data: meeting, isLoading, error } = useQuery<MeetingReview>({
    queryKey: ["meeting-review", id],
    queryFn: () => apiFetch<MeetingReview>(`/meetings/${id}/review`),
  });

  const jumpToProof = (segmentIndex: number, timestampStart: number) => {
    setActiveSegment(segmentIndex);
    const el = segRefs.current[segmentIndex];
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    if (audioRef.current) {
      audioRef.current.currentTime = timestampStart;
      audioRef.current.play().catch(() => {});
    }
  };

  const handleExport = async (format: "md" | "pdf") => {
    const token = getToken();
    const res = await fetch(apiAssetUrl(`/meetings/${id}/export?format=${format}`), {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `verimeet_meeting_${id}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <AppShell>
      {isLoading && <div className="p-8 font-mono text-sm text-[#9A978D]">Loading meeting X-Ray...</div>}
      {error && (
        <div className="rounded border border-[#EF4444]/40 bg-[#EF4444]/10 p-4 font-mono text-xs text-[#EF4444]">
          {(error as Error).message}
        </div>
      )}
      {meeting && (
        <div className="space-y-6">
          {/* Header */}
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#232732] pb-5">
            <div>
              <p className="font-mono text-xs text-[#9A978D]">
                {new Date(meeting.meeting_date).toLocaleString()} • {meeting.duration_seconds.toFixed(0)}s
              </p>
              <h1 className="font-serif text-3xl sm:text-4xl mt-1">{meeting.title}</h1>
              <div className="flex flex-wrap gap-1.5 mt-2">
                {meeting.tags.map((t) => (
                  <span
                    key={t}
                    className="font-mono text-[11px] px-2 py-0.5 rounded bg-[#111318] border border-[#232732] text-[#D5D2C8]"
                  >
                    {t}
                  </span>
                ))}
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => handleExport("md")}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-[#2C3242] bg-[#111318] font-mono text-xs hover:border-[#F6F5F0]"
              >
                <Download className="w-3.5 h-3.5" /> Markdown
              </button>
              <button
                onClick={() => handleExport("pdf")}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-[#2C3242] bg-[#111318] font-mono text-xs hover:border-[#F6F5F0]"
              >
                <Download className="w-3.5 h-3.5" /> PDF
              </button>
              <Link
                to={`/meetings/${meeting.id}/minutes`}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-[#22C55E]/50 bg-[#22C55E]/10 text-[#22C55E] font-mono text-xs hover:bg-[#22C55E]/20"
              >
                Minutes (MoM)
              </Link>
              <Link
                to={`/meetings/${meeting.id}/review`}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-[#F6F5F0] text-[#0A0B0E] font-mono text-xs font-semibold"
              >
                Review &amp; Confirm Items
              </Link>
            </div>
          </div>

          {/* Audio Player + Summary */}
          <div className="grid lg:grid-cols-12 gap-5">
            <div className="lg:col-span-8 rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-2">
              <span className="font-mono text-[11px] uppercase text-[#9A978D]">
                Executive Summary
              </span>
              <p className="text-sm text-[#D5D2C8] leading-relaxed">
                {meeting.summary?.overview || "No summary generated."}
              </p>
              {meeting.audio_url && (
                <div className="pt-3 flex items-center gap-3">
                  <Volume2 className="w-4 h-4 text-[#22C55E] shrink-0" />
                  <audio
                    ref={audioRef}
                    controls
                    src={apiAssetUrl(meeting.audio_url)}
                    className="w-full h-9"
                  />
                </div>
              )}
            </div>

            <div className="lg:col-span-4 rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-2">
              <span className="font-mono text-[11px] uppercase text-[#9A978D]">
                Talk-Time Share
              </span>
              <div className="space-y-2 pt-1">
                {Object.entries(meeting.summary?.talk_time_share || {}).map(([spk, pct]) => (
                  <div key={spk} className="space-y-1">
                    <div className="flex justify-between font-mono text-xs">
                      <span>{spk}</span>
                      <span className="text-[#9A978D]">{pct}%</span>
                    </div>
                    <div className="h-1.5 rounded bg-[#0A0B0E] overflow-hidden">
                      <div className="h-full bg-[#22C55E]" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Side-by-side: Transcript vs Audited Decisions & Commitments */}
          <div className="grid lg:grid-cols-12 gap-6 items-start">
            {/* Left: Timestamped Transcript */}
            <div className="lg:col-span-5 rounded-xl border border-[#232732] bg-[#111318] p-4 space-y-3 max-h-[700px] overflow-y-auto">
              <div className="flex items-center justify-between border-b border-[#232732] pb-2">
                <h2 className="font-serif text-xl">Transcript Evidence</h2>
                <span className="font-mono text-[11px] text-[#9A978D]">
                  Click item → jump to span
                </span>
              </div>
              {meeting.segments.map((seg) => {
                const isActive = activeSegment === seg.segment_index;
                return (
                  <div
                    key={seg.id}
                    ref={(el) => {
                      segRefs.current[seg.segment_index] = el;
                    }}
                    onClick={() => jumpToProof(seg.segment_index, seg.start_time)}
                    className={`p-3 rounded-lg border cursor-pointer transition-colors font-mono text-xs ${
                      isActive
                        ? "border-[#22C55E] bg-[#22C55E]/10"
                        : "border-[#232732] bg-[#0A0B0E] hover:border-[#2C3242]"
                    }`}
                  >
                    <div className="flex items-center justify-between text-[11px] text-[#9A978D] mb-1">
                      <span className="text-[#F6F5F0] font-semibold">{seg.speaker}</span>
                      <span>
                        #{seg.segment_index} • {seg.start_time.toFixed(1)}s
                      </span>
                    </div>
                    <p className="text-[#D5D2C8] leading-relaxed">{seg.text}</p>
                  </div>
                );
              })}
            </div>

            {/* Right: Decisions + Action Items */}
            <div className="lg:col-span-7 space-y-6">
              {/* Decisions */}
              <div className="space-y-3">
                <h2 className="font-serif text-2xl">Audited Decisions</h2>
                {meeting.decisions.map((d) => {
                  const unresolved = d.objections.filter(
                    (o) => o.resolution_status === "ignored"
                  );
                  const isExpanded = expandedDecision === d.id;
                  return (
                    <div
                      key={d.id}
                      className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-3"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <StatusBadge label={d.consensus_label} size="md" />
                          <span className="font-mono text-xs text-[#9A978D]">
                            Consensus: {d.consensus_score}/100
                          </span>
                          <span className="font-mono text-xs text-[#22C55E]">
                            Grounding: {d.grounding_score}%
                          </span>
                          {d.possible_hallucination && (
                            <StatusBadge label="POSSIBLE HALLUCINATION" />
                          )}
                        </div>
                        <button
                          onClick={() => jumpToProof(d.segment_index, d.timestamp_start)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#2C3242] bg-[#0A0B0E] font-mono text-xs hover:border-[#22C55E]"
                        >
                          <Play className="w-3 h-3 text-[#22C55E]" />
                          Proof @ {d.timestamp_start.toFixed(1)}s
                        </button>
                      </div>

                      <p className="text-base font-medium text-[#F6F5F0]">{d.statement}</p>
                      <p className="font-mono text-xs text-[#9A978D] border-l-2 border-[#232732] pl-3">
                        &ldquo;{d.source_quote}&rdquo;
                      </p>

                      {d.flags.map((f) => (
                        <div
                          key={f.id}
                          className="rounded border border-[#F59E0B]/40 bg-[#F59E0B]/10 p-2.5 text-xs space-y-1"
                        >
                          <StatusBadge label={f.flag_type} />
                          <p className="text-[#D5D2C8]">{f.explanation}</p>
                        </div>
                      ))}

                      {d.objections.length > 0 && (
                        <div className="pt-1">
                          <button
                            type="button"
                            onClick={() => setExpandedDecision(isExpanded ? null : d.id)}
                            className="inline-flex items-center gap-1.5 font-mono text-xs text-[#EF4444]"
                          >
                            <AlertTriangle className="w-3.5 h-3.5" />
                            {unresolved.length} Unresolved / {d.objections.length} Total Objections
                            {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                          </button>

                          {isExpanded && (
                            <div className="mt-2 space-y-2">
                              {d.objections.map((o) => (
                                <div
                                  key={o.id}
                                  className="rounded border border-[#232732] bg-[#0A0B0E] p-3 flex items-start justify-between gap-3"
                                >
                                  <div className="space-y-1">
                                    <div className="flex items-center gap-2">
                                      <StatusBadge label={o.resolution_status} />
                                      <span className="font-mono text-xs font-semibold">
                                        {o.speaker}
                                      </span>
                                    </div>
                                    <p className="font-mono text-xs text-[#D5D2C8]">
                                      &ldquo;{o.quote}&rdquo;
                                    </p>
                                    <p className="text-[11px] text-[#9A978D]">{o.explanation}</p>
                                  </div>
                                  <button
                                    onClick={() => jumpToProof(o.segment_index, o.timestamp_start)}
                                    className="px-2 py-1 rounded border border-[#2C3242] font-mono text-[11px] shrink-0"
                                  >
                                    @{o.timestamp_start.toFixed(1)}s
                                  </button>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* Action Items */}
              <div className="space-y-3">
                <h2 className="font-serif text-2xl">Action Items &amp; Commitments</h2>
                {meeting.action_items.map((a) => (
                  <div
                    key={a.id}
                    className="rounded-xl border border-[#232732] bg-[#111318] p-4 space-y-2"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <StatusBadge label={a.commitment_type} />
                        {a.is_zombie && <StatusBadge label="ZOMBIE" />}
                        {a.needs_clarification && <StatusBadge label="NEEDS CLARIFICATION" />}
                        <span className="font-mono text-xs text-[#9A978D]">
                          Confidence {a.confidence}/100 • Grounding {a.grounding_score}%
                        </span>
                      </div>
                      <button
                        onClick={() => jumpToProof(a.segment_index, a.timestamp_start)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#2C3242] bg-[#0A0B0E] font-mono text-xs hover:border-[#22C55E]"
                      >
                        <Play className="w-3 h-3 text-[#22C55E]" />
                        @{a.timestamp_start.toFixed(1)}s
                      </button>
                    </div>
                    <p className="text-sm font-medium">{a.task_text}</p>
                    <p className="font-mono text-xs text-[#9A978D]">
                      Owner: {a.owner || "Unassigned"} • Due: {a.due_date_text || "TBD"} • Review: {a.review_status}
                    </p>
                  </div>
                ))}
              </div>

              {/* Commitment Follow-Through Tracker */}
              {meeting.commitments && meeting.commitments.length > 0 && (
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="font-serif text-2xl">Tracked Commitments &amp; Clarity</h2>
                    {meeting.series_id && (
                      <Link
                        to={`/series/${meeting.series_id}/commitments`}
                        className="font-mono text-xs text-[#22C55E] hover:underline"
                      >
                        View Series Follow-Through →
                      </Link>
                    )}
                  </div>
                  {meeting.commitments.map((c) => (
                    <div
                      key={c.id}
                      className="rounded-xl border border-[#232732] bg-[#111318] p-4 space-y-2"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <StatusBadge label={c.status} />
                          {c.is_vague && <StatusBadge label="VAGUE" />}
                          <span className="font-mono text-xs text-[#9A978D]">
                            Clarity {c.clarity_score}/100
                          </span>
                        </div>
                        <button
                          onClick={() => jumpToProof(c.segment_index, c.source_timestamp)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#2C3242] bg-[#0A0B0E] font-mono text-xs hover:border-[#22C55E]"
                        >
                          <Play className="w-3 h-3 text-[#22C55E]" />
                          @{c.source_timestamp.toFixed(1)}s
                        </button>
                      </div>
                      <p className="text-sm font-medium">{c.task}</p>
                      <p className="font-mono text-xs text-[#9A978D]">
                        Owner: {c.owner || "Unassigned"} • Deadline: {c.deadline || "Missing"} • Deliverable: {c.deliverable}
                      </p>
                      {c.is_vague && c.suggested_rewrite && (
                        <p className="text-xs text-[#F59E0B]">
                          Suggested rewrite: {c.suggested_rewrite}
                        </p>
                      )}
                      {c.evidence_snippet && (
                        <p className="font-mono text-xs text-[#22C55E] border-l-2 border-[#22C55E]/40 pl-2.5">
                          Follow-through evidence: &ldquo;{c.evidence_snippet}&rdquo;
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
};
