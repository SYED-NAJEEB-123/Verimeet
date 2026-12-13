import React, { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, X } from "lucide-react";
import { apiFetch } from "../lib/api";
import { MeetingReview } from "../lib/types";
import { AppShell } from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";

export const ReviewPage: React.FC = () => {
  const { id } = useParams();
  const qc = useQueryClient();
  const [edits, setEdits] = useState<Record<number, { task_text: string; owner: string; due_date: string }>>({});
  const [tab, setTab] = useState<"all" | "clarify">("all");

  const { data: meeting, isLoading } = useQuery<MeetingReview>({
    queryKey: ["meeting-review", id],
    queryFn: () => apiFetch<MeetingReview>(`/meetings/${id}/review`),
  });

  const actionMutation = useMutation({
    mutationFn: ({
      itemId,
      action,
      task_text,
      owner,
      due_date,
    }: {
      itemId: number;
      action: "confirm" | "reject" | "edit";
      task_text?: string;
      owner?: string;
      due_date?: string;
    }) =>
      apiFetch(`/action-items/${itemId}/confirm`, {
        method: "POST",
        body: JSON.stringify({ action, task_text, owner, due_date, priority: "Medium" }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["meeting-review", id] });
      qc.invalidateQueries({ queryKey: ["tasks"] });
    },
  });

  const decisionMutation = useMutation({
    mutationFn: ({ decisionId, review_status }: { decisionId: number; review_status: string }) =>
      apiFetch(`/meetings/${id}/decisions/${decisionId}`, {
        method: "PATCH",
        body: JSON.stringify({ review_status }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["meeting-review", id] }),
  });

  const items =
    meeting?.action_items.filter((a) => (tab === "clarify" ? a.needs_clarification : true)) || [];

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase text-[#9A978D]">
              Human-in-the-Loop Verification Gate
            </p>
            <h1 className="font-serif text-3xl mt-1">
              Review: {meeting?.title || `Meeting #${id}`}
            </h1>
          </div>
          <Link
            to={`/meetings/${id}`}
            className="px-3.5 py-2 rounded border border-[#2C3242] font-mono text-xs"
          >
            Back to X-Ray Detail
          </Link>
        </div>

        {isLoading && <p className="font-mono text-xs text-[#9A978D]">Loading review items...</p>}

        {meeting && (
          <>
            {/* Decisions Gate */}
            <div className="space-y-3">
              <h2 className="font-serif text-2xl">Extracted Decisions</h2>
              {meeting.decisions.map((d) => (
                <div
                  key={d.id}
                  className="rounded-xl border border-[#232732] bg-[#111318] p-4 flex flex-wrap items-center justify-between gap-4"
                >
                  <div className="space-y-1 max-w-2xl">
                    <div className="flex items-center gap-2">
                      <StatusBadge label={d.consensus_label} />
                      <StatusBadge label={d.review_status} />
                      <span className="font-mono text-xs text-[#9A978D]">
                        Grounding {d.grounding_score}%
                      </span>
                    </div>
                    <p className="text-sm font-medium">{d.statement}</p>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() =>
                        decisionMutation.mutate({ decisionId: d.id, review_status: "confirmed" })
                      }
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded bg-[#22C55E] text-[#0A0B0E] font-mono text-xs font-semibold"
                    >
                      <Check className="w-3.5 h-3.5" /> Confirm
                    </button>
                    <button
                      onClick={() =>
                        decisionMutation.mutate({ decisionId: d.id, review_status: "rejected" })
                      }
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded border border-[#EF4444]/40 text-[#EF4444] font-mono text-xs"
                    >
                      <X className="w-3.5 h-3.5" /> Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {/* Action Items Gate */}
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="font-serif text-2xl">Action Items → Tasks</h2>
                <div className="flex gap-2">
                  <button
                    onClick={() => setTab("all")}
                    className={`px-3 py-1 rounded font-mono text-xs border ${
                      tab === "all"
                        ? "border-[#F6F5F0] bg-[#1D212D]"
                        : "border-[#232732] text-[#9A978D]"
                    }`}
                  >
                    All ({meeting.action_items.length})
                  </button>
                  <button
                    onClick={() => setTab("clarify")}
                    className={`px-3 py-1 rounded font-mono text-xs border ${
                      tab === "clarify"
                        ? "border-[#F59E0B] bg-[#F59E0B]/10 text-[#F59E0B]"
                        : "border-[#232732] text-[#9A978D]"
                    }`}
                  >
                    Needs Clarification (
                    {meeting.action_items.filter((a) => a.needs_clarification).length})
                  </button>
                </div>
              </div>

              {items.map((a) => {
                const draft = edits[a.id] || {
                  task_text: a.task_text,
                  owner: a.owner || "",
                  due_date: a.due_date_text || "",
                };
                return (
                  <div
                    key={a.id}
                    className="rounded-xl border border-[#232732] bg-[#111318] p-4 space-y-3"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge label={a.commitment_type} />
                      <StatusBadge label={a.review_status} />
                      {a.needs_clarification && <StatusBadge label="NEEDS CLARIFICATION" />}
                      <span className="font-mono text-xs text-[#9A978D]">
                        Confidence {a.confidence}/100 • Grounding {a.grounding_score}%
                      </span>
                    </div>

                    <div className="grid sm:grid-cols-12 gap-3">
                      <input
                        type="text"
                        value={draft.task_text}
                        onChange={(e) =>
                          setEdits({ ...edits, [a.id]: { ...draft, task_text: e.target.value } })
                        }
                        className="sm:col-span-6 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
                      />
                      <input
                        type="text"
                        placeholder="Owner"
                        value={draft.owner}
                        onChange={(e) =>
                          setEdits({ ...edits, [a.id]: { ...draft, owner: e.target.value } })
                        }
                        className="sm:col-span-3 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
                      />
                      <input
                        type="text"
                        placeholder="Due date"
                        value={draft.due_date}
                        onChange={(e) =>
                          setEdits({ ...edits, [a.id]: { ...draft, due_date: e.target.value } })
                        }
                        className="sm:col-span-3 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
                      />
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-mono text-xs text-[#9A978D]">
                        Quote ({a.timestamp_start.toFixed(1)}s): &ldquo;{a.source_quote}&rdquo;
                      </span>
                      <div className="flex gap-2">
                        <button
                          onClick={() =>
                            actionMutation.mutate({
                              itemId: a.id,
                              action: "confirm",
                              task_text: draft.task_text,
                              owner: draft.owner || undefined,
                              due_date: draft.due_date || undefined,
                            })
                          }
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded bg-[#22C55E] text-[#0A0B0E] font-mono text-xs font-semibold"
                        >
                          <Check className="w-3.5 h-3.5" /> Confirm &amp; Create Task
                        </button>
                        <button
                          onClick={() =>
                            actionMutation.mutate({ itemId: a.id, action: "reject" })
                          }
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded border border-[#EF4444]/40 text-[#EF4444] font-mono text-xs"
                        >
                          <X className="w-3.5 h-3.5" /> Reject
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
};
