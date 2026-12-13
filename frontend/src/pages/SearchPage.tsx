import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { apiFetch } from "../lib/api";
import { AppShell } from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";

export const SearchPage: React.FC = () => {
  const [q, setQ] = useState("");
  const [owner, setOwner] = useState("");
  const [status, setStatus] = useState("");
  const [tag, setTag] = useState("");

  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (owner) params.set("owner", owner);
  if (status) params.set("status", status);
  if (tag) params.set("tag", tag);

  const { data, isLoading } = useQuery<any>({
    queryKey: ["search", q, owner, status, tag],
    queryFn: () => apiFetch(`/search?${params.toString()}`),
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <p className="font-mono text-xs uppercase text-[#9A978D]">
            Cross-Meeting Memory Search
          </p>
          <h1 className="font-serif text-3xl sm:text-4xl mt-1">
            Search Library
          </h1>
        </div>

        <div className="rounded-xl border border-[#232732] bg-[#111318] p-4 grid sm:grid-cols-12 gap-3">
          <div className="sm:col-span-5 relative">
            <Search className="w-4 h-4 text-[#9A978D] absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search transcripts, summaries, decisions, tasks..."
              value={q}
              onChange={(e) => setQ(e.target.value)}
              className="w-full rounded border border-[#232732] bg-[#0A0B0E] pl-9 pr-3 py-2 text-sm"
            />
          </div>
          <input
            type="text"
            placeholder="Filter owner"
            value={owner}
            onChange={(e) => setOwner(e.target.value)}
            className="sm:col-span-2 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
          />
          <input
            type="text"
            placeholder="Filter tag"
            value={tag}
            onChange={(e) => setTag(e.target.value)}
            className="sm:col-span-2 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
          />
          <input
            type="text"
            placeholder="Status (Todo/EXPLICIT...)"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
            className="sm:col-span-3 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
          />
        </div>

        {isLoading && <p className="font-mono text-xs text-[#9A978D]">Searching...</p>}

        {data && (
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-3">
              <h2 className="font-serif text-2xl">Decisions ({data.decisions.length})</h2>
              {data.decisions.map((d: any) => (
                <Link
                  key={d.decision_id}
                  to={`/meetings/${d.meeting_id}`}
                  className="block rounded border border-[#232732] bg-[#0A0B0E] p-3 hover:border-[#22C55E]"
                >
                  <div className="flex items-center justify-between mb-1">
                    <StatusBadge label={d.consensus_label} />
                    <span className="font-mono text-[11px] text-[#9A978D]">
                      {d.meeting_title}
                    </span>
                  </div>
                  <p className="text-sm">{d.statement}</p>
                </Link>
              ))}
            </div>

            <div className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-3">
              <h2 className="font-serif text-2xl">Tasks ({data.tasks.length})</h2>
              {data.tasks.map((t: any) => (
                <div
                  key={t.task_id}
                  className="rounded border border-[#232732] bg-[#0A0B0E] p-3 flex items-center justify-between"
                >
                  <div>
                    <p className="text-sm font-medium">{t.title}</p>
                    <p className="font-mono text-[11px] text-[#9A978D]">
                      {t.owner_name || "Unassigned"} • {t.priority}
                    </p>
                  </div>
                  <StatusBadge label={t.status} />
                </div>
              ))}
            </div>

            {data.transcripts.length > 0 && (
              <div className="lg:col-span-2 rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-3">
                <h2 className="font-serif text-2xl">
                  Transcript Matches ({data.transcripts.length})
                </h2>
                <div className="grid md:grid-cols-2 gap-3">
                  {data.transcripts.map((hit: any, i: number) => (
                    <Link
                      key={i}
                      to={`/meetings/${hit.meeting_id}`}
                      className="rounded border border-[#232732] bg-[#0A0B0E] p-3 font-mono text-xs hover:border-[#22C55E]"
                    >
                      <div className="text-[#9A978D] mb-1">
                        {hit.meeting_title} • {hit.speaker} @ {hit.timestamp_start}s
                      </div>
                      <p className="text-[#D5D2C8]">{hit.text}</p>
                    </Link>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
};
