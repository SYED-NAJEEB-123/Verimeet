import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  CheckCircle2,
  Eye,
  Plus,
  RefreshCw,
  Sparkles,
  X,
} from "lucide-react";
import { apiFetch } from "../lib/api";
import {
  CommitmentRecord,
  MeetingListItem,
  SeriesCommitmentsData,
  SeriesItem,
} from "../lib/types";
import { AppShell } from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";

export const SeriesCommitmentsPage: React.FC = () => {
  const { id: routeSeriesId } = useParams();
  const qc = useQueryClient();

  const [selectedSeriesId, setSelectedSeriesId] = useState<number | null>(
    routeSeriesId ? Number(routeSeriesId) : null
  );
  const [activeTab, setActiveTab] = useState<"commitments" | "decisions">("commitments");
  const [selectedEvidence, setSelectedEvidence] = useState<CommitmentRecord | null>(null);
  const [newSeriesName, setNewSeriesName] = useState("");
  const [newSeriesDesc, setNewSeriesDesc] = useState("");
  const [showCreate, setShowCreate] = useState(false);

  const { data: seriesList = [], isLoading: loadingSeries } = useQuery<SeriesItem[]>({
    queryKey: ["series-list"],
    queryFn: () => apiFetch<SeriesItem[]>("/series"),
  });

  useEffect(() => {
    if (!selectedSeriesId && seriesList.length > 0) {
      setSelectedSeriesId(seriesList[0].id);
    }
  }, [seriesList, selectedSeriesId]);

  const { data: tracker, isLoading: loadingTracker } = useQuery<SeriesCommitmentsData>({
    queryKey: ["series-commitments", selectedSeriesId],
    queryFn: () => apiFetch<SeriesCommitmentsData>(`/series/${selectedSeriesId}/commitments`),
    enabled: selectedSeriesId !== null,
  });

  const { data: meetings = [] } = useQuery<MeetingListItem[]>({
    queryKey: ["meetings"],
    queryFn: () => apiFetch<MeetingListItem[]>("/meetings"),
  });

  const createSeriesMutation = useMutation({
    mutationFn: () =>
      apiFetch<SeriesItem>("/series", {
        method: "POST",
        body: JSON.stringify({ name: newSeriesName, description: newSeriesDesc }),
      }),
    onSuccess: (created) => {
      setNewSeriesName("");
      setNewSeriesDesc("");
      setShowCreate(false);
      setSelectedSeriesId(created.id);
      qc.invalidateQueries({ queryKey: ["series-list"] });
    },
  });

  const followupMutation = useMutation({
    mutationFn: (meetingId: number) =>
      apiFetch(`/meetings/${meetingId}/followup-check`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["series-commitments", selectedSeriesId] });
      qc.invalidateQueries({ queryKey: ["series-list"] });
    },
  });

  const seriesMeetings = meetings.filter((m) => m.series_id === selectedSeriesId);
  const latestSeriesMeeting = seriesMeetings[0];

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Header & Series Selector */}
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-widest text-[#22C55E]">
              Commitment Follow-Through Tracker
            </p>
            <h1 className="font-serif text-3xl sm:text-4xl mt-1">
              Series Commitments &amp; Follow-Through
            </h1>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Select meeting series"
              value={selectedSeriesId ?? ""}
              onChange={(e) => setSelectedSeriesId(Number(e.target.value))}
              className="rounded border border-[#2C3242] bg-[#111318] px-3 py-2 text-sm text-[#F6F5F0]"
            >
              {seriesList.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.follow_through_rate}% Done)
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={() => setShowCreate(!showCreate)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded border border-[#2C3242] bg-[#111318] font-mono text-xs hover:border-[#22C55E]"
            >
              <Plus className="w-3.5 h-3.5" /> New Series
            </button>

            {latestSeriesMeeting && (
              <button
                type="button"
                disabled={followupMutation.isPending}
                onClick={() => followupMutation.mutate(latestSeriesMeeting.id)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded bg-[#22C55E] text-[#0A0B0E] font-mono text-xs font-semibold hover:bg-[#16A34A] disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${followupMutation.isPending ? "animate-spin" : ""}`} />
                Run Follow-Up Check
              </button>
            )}
          </div>
        </div>

        {/* Create Series Form */}
        {showCreate && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (newSeriesName.trim()) createSeriesMutation.mutate();
            }}
            className="rounded-xl border border-[#232732] bg-[#111318] p-4 grid sm:grid-cols-12 gap-3"
          >
            <input
              type="text"
              required
              placeholder="Series name (e.g. Weekly Platform Sync)"
              value={newSeriesName}
              onChange={(e) => setNewSeriesName(e.target.value)}
              className="sm:col-span-4 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
            />
            <input
              type="text"
              placeholder="Description"
              value={newSeriesDesc}
              onChange={(e) => setNewSeriesDesc(e.target.value)}
              className="sm:col-span-6 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="sm:col-span-2 rounded bg-[#F6F5F0] text-[#0A0B0E] font-mono text-xs font-semibold py-2"
            >
              Create
            </button>
          </form>
        )}

        {(loadingSeries || loadingTracker) && (
          <p className="font-mono text-xs text-[#9A978D]">Loading series commitments...</p>
        )}

        {!loadingSeries && seriesList.length === 0 && (
          <div className="rounded-xl border border-[#232732] bg-[#111318] p-8 text-center space-y-2">
            <p className="font-serif text-2xl">No meeting series created yet</p>
            <p className="text-xs text-[#9A978D]">
              Create a series above and upload meetings to track commitment follow-through.
            </p>
          </div>
        )}

        {tracker && (
          <>
            {/* Series Follow-Through KPIs */}
            <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
              <div className="rounded-xl border border-[#22C55E]/40 bg-[#111318] p-4">
                <span className="font-mono text-[11px] uppercase text-[#22C55E]">
                  Follow-Through Rate
                </span>
                <p className="font-serif text-4xl text-[#22C55E] mt-1">
                  {tracker.follow_through_rate}%
                </p>
                <span className="font-mono text-[11px] text-[#9A978D]">
                  {tracker.status_counts.Done || 0} of {tracker.commitments.length} Done
                </span>
              </div>

              {(["Done", "Discussed", "Dropped", "Silently Ignored"] as const).map((st) => (
                <div key={st} className="rounded-xl border border-[#232732] bg-[#111318] p-4">
                  <StatusBadge label={st} />
                  <p className="font-serif text-3xl mt-2">
                    {tracker.status_counts[st] || 0}
                  </p>
                  <span className="font-mono text-[11px] text-[#9A978D]">
                    commitments
                  </span>
                </div>
              ))}
            </div>

            {/* Tabs: Commitments vs Combined Consensus + Follow-Through */}
            <div className="flex gap-2 border-b border-[#232732] pb-2">
              <button
                type="button"
                onClick={() => setActiveTab("commitments")}
                className={`px-4 py-2 rounded-t font-mono text-xs uppercase border-b-2 transition-colors ${
                  activeTab === "commitments"
                    ? "border-[#22C55E] text-[#F6F5F0] bg-[#111318]"
                    : "border-transparent text-[#9A978D] hover:text-[#F6F5F0]"
                }`}
              >
                Commitments ({tracker.commitments.length})
              </button>
              <button
                type="button"
                onClick={() => setActiveTab("decisions")}
                className={`px-4 py-2 rounded-t font-mono text-xs uppercase border-b-2 transition-colors ${
                  activeTab === "decisions"
                    ? "border-[#22C55E] text-[#F6F5F0] bg-[#111318]"
                    : "border-transparent text-[#9A978D] hover:text-[#F6F5F0]"
                }`}
              >
                Decisions × Consensus &amp; Follow-Through ({tracker.decisions_with_followthrough.length})
              </button>
            </div>

            {activeTab === "commitments" ? (
              <div className="rounded-xl border border-[#232732] bg-[#111318] overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-[#232732] font-mono text-[11px] uppercase text-[#9A978D]">
                    <tr>
                      <th className="p-3.5">Commitment &amp; Deliverable</th>
                      <th className="p-3.5">Owner</th>
                      <th className="p-3.5">Deadline</th>
                      <th className="p-3.5">Clarity Score</th>
                      <th className="p-3.5">Status</th>
                      <th className="p-3.5 text-right">Evidence</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#232732]">
                    {tracker.commitments.map((c) => (
                      <tr
                        key={c.id}
                        onClick={() => setSelectedEvidence(c)}
                        className="hover:bg-[#161922]/70 cursor-pointer transition-colors"
                      >
                        <td className="p-3.5 max-w-md">
                          <p className="font-medium text-[#F6F5F0]">{c.task}</p>
                          <p className="font-mono text-[11px] text-[#9A978D] mt-0.5">
                            Deliverable: {c.deliverable} • {c.meeting_title || `Meeting #${c.meeting_id}`}
                          </p>
                          {c.is_vague && c.suggested_rewrite && (
                            <p className="mt-1.5 text-xs text-[#F59E0B] bg-[#F59E0B]/10 border border-[#F59E0B]/30 rounded px-2 py-1">
                              <span className="font-mono uppercase text-[10px]">Suggested rewrite:</span>{" "}
                              {c.suggested_rewrite}
                            </p>
                          )}
                        </td>
                        <td className="p-3.5 font-mono text-xs">
                          {c.owner || <span className="text-[#EF4444]">Unassigned</span>}
                        </td>
                        <td className="p-3.5 font-mono text-xs text-[#D5D2C8]">
                          {c.deadline || <span className="text-[#F59E0B]">Missing</span>}
                        </td>
                        <td className="p-3.5">
                          <div className="flex items-center gap-2">
                            <span
                              className={`font-mono text-xs font-semibold ${
                                c.clarity_score >= 75
                                  ? "text-[#22C55E]"
                                  : c.clarity_score >= 55
                                  ? "text-[#F59E0B]"
                                  : "text-[#EF4444]"
                              }`}
                            >
                              {c.clarity_score}/100
                            </span>
                            {c.is_vague && <StatusBadge label="VAGUE" />}
                          </div>
                        </td>
                        <td className="p-3.5">
                          <StatusBadge label={c.status} />
                        </td>
                        <td className="p-3.5 text-right">
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              setSelectedEvidence(c);
                            }}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#2C3242] bg-[#0A0B0E] font-mono text-xs hover:border-[#22C55E]"
                          >
                            <Eye className="w-3.5 h-3.5" /> Evidence
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              /* Combined Consensus Integrity + Follow-Through view */
              <div className="space-y-3">
                {tracker.decisions_with_followthrough.map((d) => (
                  <div
                    key={d.decision_id}
                    className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-3"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <StatusBadge
                          label={d.agreement_was_real ? "REAL AGREEMENT" : "FALSE AGREEMENT"}
                          size="md"
                        />
                        <StatusBadge label={d.consensus_label} />
                        <StatusBadge label={d.followed_through_status} size="md" />
                      </div>
                      <Link
                        to={`/meetings/${d.meeting_id}`}
                        className="font-mono text-xs text-[#9A978D] hover:text-[#F6F5F0] underline"
                      >
                        {d.meeting_title} • Consensus {d.consensus_score}/100
                      </Link>
                    </div>

                    <p className="font-serif text-2xl text-[#F6F5F0]">{d.statement}</p>

                    {d.linked_commitments.length > 0 && (
                      <div className="pt-2 border-t border-[#232732] grid sm:grid-cols-2 gap-2.5">
                        {d.linked_commitments.map((lc) => (
                          <button
                            key={lc.id}
                            type="button"
                            onClick={() => setSelectedEvidence(lc)}
                            className="text-left rounded-lg border border-[#232732] bg-[#0A0B0E] p-3 hover:border-[#22C55E] transition-colors"
                          >
                            <div className="flex items-center justify-between gap-2 mb-1">
                              <span className="font-mono text-xs text-[#F6F5F0] font-medium">
                                {lc.owner || "Unassigned"}
                              </span>
                              <StatusBadge label={lc.status} />
                            </div>
                            <p className="text-xs text-[#D5D2C8] line-clamp-2">{lc.task}</p>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </>
        )}

        {/* Evidence Drawer / Modal */}
        {selectedEvidence && (
          <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
            <div className="w-full max-w-xl rounded-xl border border-[#2C3242] bg-[#111318] p-6 space-y-4 shadow-2xl">
              <div className="flex items-start justify-between gap-3 border-b border-[#232732] pb-3">
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <StatusBadge label={selectedEvidence.status} size="md" />
                    <span className="font-mono text-xs text-[#9A978D]">
                      Clarity {selectedEvidence.clarity_score}/100
                    </span>
                  </div>
                  <h3 className="font-serif text-2xl text-[#F6F5F0]">
                    {selectedEvidence.task}
                  </h3>
                </div>
                <button
                  type="button"
                  onClick={() => setSelectedEvidence(null)}
                  className="p-1.5 rounded border border-[#232732] text-[#9A978D] hover:text-[#F6F5F0]"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <div className="space-y-3 font-mono text-xs">
                <div className="rounded-lg border border-[#232732] bg-[#0A0B0E] p-3.5 space-y-1">
                  <span className="text-[#9A978D] uppercase">
                    Original Commitment Quote (@ {selectedEvidence.source_timestamp.toFixed(1)}s)
                  </span>
                  <p className="text-[#F6F5F0] leading-relaxed">
                    &ldquo;{selectedEvidence.source_quote}&rdquo;
                  </p>
                </div>

                {selectedEvidence.is_vague && (
                  <div className="rounded-lg border border-[#F59E0B]/40 bg-[#F59E0B]/10 p-3.5 space-y-1.5">
                    <div className="flex items-center gap-1.5 text-[#F59E0B] uppercase">
                      <AlertCircle className="w-3.5 h-3.5" />
                      Vague Commitment Flag
                    </div>
                    <p className="text-[#D5D2C8]">{selectedEvidence.vague_reason}</p>
                    {selectedEvidence.suggested_rewrite && (
                      <p className="text-[#22C55E]">
                        Rewrite: {selectedEvidence.suggested_rewrite}
                      </p>
                    )}
                  </div>
                )}

                <div className="rounded-lg border border-[#232732] bg-[#0A0B0E] p-3.5 space-y-1">
                  <span className="text-[#22C55E] uppercase flex items-center gap-1.5">
                    <Sparkles className="w-3.5 h-3.5" />
                    Cross-Meeting Follow-Through Evidence
                    {selectedEvidence.similarity_score !== null &&
                      ` (cos=${selectedEvidence.similarity_score.toFixed(2)})`}
                  </span>
                  {selectedEvidence.evidence_snippet ? (
                    <>
                      <p className="text-[#F6F5F0] leading-relaxed">
                        &ldquo;{selectedEvidence.evidence_snippet}&rdquo;
                      </p>
                      <p className="text-[#9A978D]">
                        {selectedEvidence.evidence_meeting_title || `Meeting #${selectedEvidence.evidence_meeting_id}`}{" "}
                        @ {(selectedEvidence.evidence_timestamp || 0).toFixed(1)}s
                      </p>
                    </>
                  ) : (
                    <p className="text-[#9A978D]">
                      {selectedEvidence.followup_rationale ||
                        "No follow-up check run against a later meeting in this series yet."}
                    </p>
                  )}
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <Link
                  to={`/meetings/${selectedEvidence.meeting_id}`}
                  className="px-3.5 py-2 rounded border border-[#2C3242] font-mono text-xs hover:border-[#22C55E]"
                >
                  Open Source Meeting
                </Link>
                <button
                  type="button"
                  onClick={() => setSelectedEvidence(null)}
                  className="px-3.5 py-2 rounded bg-[#F6F5F0] text-[#0A0B0E] font-mono text-xs font-semibold"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
};
