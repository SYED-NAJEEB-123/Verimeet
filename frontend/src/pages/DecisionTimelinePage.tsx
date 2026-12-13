import React from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { GitBranch } from "lucide-react";
import { apiFetch } from "../lib/api";
import { AppShell } from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";

export const DecisionTimelinePage: React.FC = () => {
  const { data, isLoading } = useQuery<any>({
    queryKey: ["decision-drift"],
    queryFn: () => apiFetch("/decisions/drift"),
  });

  return (
    <AppShell>
      <div className="space-y-8">
        <div>
          <p className="font-mono text-xs uppercase text-[#9A978D]">
            Cross-Meeting Memory (pgvector)
          </p>
          <h1 className="font-serif text-3xl sm:text-4xl mt-1">
            Decision Drift &amp; Reversal Timeline
          </h1>
        </div>

        {isLoading && <p className="font-mono text-xs text-[#9A978D]">Loading drift analysis...</p>}

        {data?.events?.length > 0 && (
          <div className="space-y-3">
            <h2 className="font-serif text-2xl">Detected Drift Events</h2>
            <div className="grid md:grid-cols-2 gap-4">
              {data.events.map((ev: any) => (
                <div
                  key={ev.flag_id}
                  className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-2.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <StatusBadge label={ev.flag_type} size="md" />
                    <span className="font-mono text-xs text-[#9A978D]">
                      Similarity: {(ev.similarity_score * 100).toFixed(0)}%
                    </span>
                  </div>
                  <p className="font-mono text-xs text-[#9A978D]">{ev.decision_topic}</p>
                  {ev.prior_statement && (
                    <p className="text-xs text-[#9A978D] line-through">
                      Prior ({ev.prior_meeting_title}): {ev.prior_statement}
                    </p>
                  )}
                  <p className="text-sm font-medium text-[#F6F5F0]">
                    New ({ev.meeting_title}): {ev.decision_statement}
                  </p>
                  <p className="text-xs text-[#D5D2C8] bg-[#0A0B0E] border border-[#232732] rounded p-2.5">
                    {ev.explanation}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="space-y-4">
          <h2 className="font-serif text-2xl">Per-Topic Decision Timelines</h2>
          {data?.timelines?.map((tl: any) => (
            <div
              key={tl.topic}
              className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-4"
            >
              <div className="flex items-center gap-2 border-b border-[#232732] pb-2">
                <GitBranch className="w-4 h-4 text-[#F59E0B]" />
                <h3 className="font-serif text-2xl">{tl.topic}</h3>
              </div>

              <div className="space-y-3 border-l-2 border-[#232732] pl-4">
                {tl.nodes.map((node: any) => (
                  <div key={node.decision_id} className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs text-[#9A978D]">
                        {new Date(node.meeting_date).toLocaleDateString()} •{" "}
                        <Link
                          to={`/meetings/${node.meeting_id}`}
                          className="underline hover:text-[#F6F5F0]"
                        >
                          {node.meeting_title}
                        </Link>
                      </span>
                      <StatusBadge label={node.consensus_label} />
                      {node.flag_type && <StatusBadge label={node.flag_type} />}
                    </div>
                    <p className="text-sm text-[#F6F5F0]">{node.statement}</p>
                    {node.explanation && (
                      <p className="text-xs text-[#9A978D]">{node.explanation}</p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
};
