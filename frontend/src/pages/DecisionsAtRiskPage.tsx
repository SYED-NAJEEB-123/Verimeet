import React from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ArrowRight } from "lucide-react";
import { apiFetch } from "../lib/api";
import { AppShell } from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";

export const DecisionsAtRiskPage: React.FC = () => {
  const { data = [], isLoading } = useQuery<any[]>({
    queryKey: ["decisions-at-risk"],
    queryFn: () => apiFetch("/decisions/at-risk"),
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <p className="font-mono text-xs uppercase text-[#EF4444]">
            Consensus Integrity Alerts
          </p>
          <h1 className="font-serif text-3xl sm:text-4xl mt-1">
            Decisions at Risk
          </h1>
          <p className="text-sm text-[#9A978D] mt-1">
            Decisions classified as FALSE_CONSENSUS or CONTESTED due to ignored or unresolved objections.
          </p>
        </div>

        {isLoading && <p className="font-mono text-xs text-[#9A978D]">Scanning decisions...</p>}

        {!isLoading && data.length === 0 && (
          <div className="rounded-xl border border-[#232732] bg-[#111318] p-8 text-center text-sm text-[#9A978D]">
            No decisions at risk found.
          </div>
        )}

        <div className="space-y-4">
          {data.map((d) => (
            <div
              key={d.decision_id}
              className="rounded-xl border border-[#EF4444]/40 bg-[#111318] p-5 space-y-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 text-[#EF4444]" />
                  <StatusBadge label={d.consensus_label} size="md" />
                  <span className="font-mono text-xs text-[#9A978D]">
                    Score: {d.consensus_score}/100
                  </span>
                </div>
                <Link
                  to={`/meetings/${d.meeting_id}`}
                  className="inline-flex items-center gap-1 font-mono text-xs text-[#F6F5F0] hover:underline"
                >
                  Open Meeting X-Ray <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>

              <h2 className="font-serif text-2xl text-[#F6F5F0]">{d.statement}</h2>
              <p className="font-mono text-xs text-[#9A978D]">
                {d.meeting_title} • Topic: {d.topic} • @{d.timestamp_start.toFixed(1)}s
              </p>

              {d.unresolved_objections?.length > 0 && (
                <div className="space-y-2 pt-2 border-t border-[#232732]">
                  <span className="font-mono text-[11px] uppercase text-[#EF4444]">
                    Unresolved Objections ({d.unresolved_objections.length})
                  </span>
                  {d.unresolved_objections.map((o: any) => (
                    <div
                      key={o.id}
                      className="rounded border border-[#232732] bg-[#0A0B0E] p-3 font-mono text-xs"
                    >
                      <span className="text-[#F6F5F0] font-semibold">
                        {o.speaker} ({o.timestamp_start.toFixed(1)}s):
                      </span>{" "}
                      <span className="text-[#D5D2C8]">&ldquo;{o.quote}&rdquo;</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
};
