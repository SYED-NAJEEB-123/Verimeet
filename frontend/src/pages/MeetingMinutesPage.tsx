import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Download,
  Edit3,
  Eye,
  FileText,
  RefreshCw,
  Save,
} from "lucide-react";
import { apiAssetUrl, apiFetch, getToken } from "../lib/api";
import { MinutesContent, MinutesRecord } from "../lib/types";
import { AppShell } from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";

export const MeetingMinutesPage: React.FC = () => {
  const { id } = useParams();
  const qc = useQueryClient();
  const [mode, setMode] = useState<"preview" | "edit">("preview");
  const [draft, setDraft] = useState<MinutesContent | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const { data, isLoading, error } = useQuery<MinutesRecord>({
    queryKey: ["meeting-minutes", id],
    queryFn: () => apiFetch<MinutesRecord>(`/meetings/${id}/minutes?format=json`),
  });

  useEffect(() => {
    if (data?.content) {
      setDraft(data.content);
    }
  }, [data]);

  const regenerateMutation = useMutation({
    mutationFn: () =>
      apiFetch<MinutesRecord>(`/meetings/${id}/minutes/generate`, { method: "POST" }),
    onSuccess: (res) => {
      setDraft(res.content);
      setSavedNotice("Minutes regenerated from transcript.");
      qc.invalidateQueries({ queryKey: ["meeting-minutes", id] });
    },
  });

  const saveMutation = useMutation({
    mutationFn: (content: MinutesContent) =>
      apiFetch<MinutesRecord>(`/meetings/${id}/minutes`, {
        method: "PUT",
        body: JSON.stringify(content),
      }),
    onSuccess: (res) => {
      setDraft(res.content);
      setSavedNotice("Edits saved. PDF & DOCX exports will reflect your changes.");
      setMode("preview");
      qc.invalidateQueries({ queryKey: ["meeting-minutes", id] });
    },
  });

  const downloadFile = async (format: "pdf" | "docx") => {
    const token = getToken();
    const res = await fetch(apiAssetUrl(`/meetings/${id}/minutes?format=${format}`), {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `verimeet_mom_${id}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#232732] pb-4">
          <div>
            <Link
              to={`/meetings/${id}`}
              className="inline-flex items-center gap-1.5 font-mono text-xs text-[#9A978D] hover:text-[#F6F5F0] mb-2"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Back to Meeting X-Ray
            </Link>
            <h1 className="font-serif text-3xl sm:text-4xl">
              Minutes of Meeting (MoM)
            </h1>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setMode(mode === "preview" ? "edit" : "preview")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-[#2C3242] bg-[#111318] font-mono text-xs hover:border-[#F6F5F0]"
            >
              {mode === "preview" ? (
                <>
                  <Edit3 className="w-3.5 h-3.5" /> Edit MoM
                </>
              ) : (
                <>
                  <Eye className="w-3.5 h-3.5" /> Preview
                </>
              )}
            </button>

            <button
              type="button"
              disabled={regenerateMutation.isPending}
              onClick={() => regenerateMutation.mutate()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-[#2C3242] bg-[#111318] font-mono text-xs hover:border-[#F59E0B] disabled:opacity-50"
            >
              <RefreshCw
                className={`w-3.5 h-3.5 ${regenerateMutation.isPending ? "animate-spin" : ""}`}
              />
              Regenerate
            </button>

            <button
              type="button"
              onClick={() => downloadFile("pdf")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#F6F5F0] text-[#0A0B0E] font-mono text-xs font-semibold hover:bg-[#D5D2C8]"
            >
              <Download className="w-3.5 h-3.5" /> PDF
            </button>
            <button
              type="button"
              onClick={() => downloadFile("docx")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-[#22C55E] text-[#0A0B0E] font-mono text-xs font-semibold hover:bg-[#16A34A]"
            >
              <FileText className="w-3.5 h-3.5" /> DOCX
            </button>
          </div>
        </div>

        {savedNotice && (
          <div className="rounded border border-[#22C55E]/40 bg-[#22C55E]/10 px-4 py-2.5 font-mono text-xs text-[#22C55E]">
            {savedNotice}
          </div>
        )}

        {isLoading && <p className="font-mono text-xs text-[#9A978D]">Generating Minutes of Meeting...</p>}
        {error && (
          <div className="rounded border border-[#EF4444]/40 bg-[#EF4444]/10 p-4 font-mono text-xs text-[#EF4444]">
            {(error as Error).message}
          </div>
        )}

        {draft && mode === "preview" && (
          <div className="rounded-xl border border-[#232732] bg-[#111318] p-6 sm:p-8 space-y-8">
            {/* Document Header */}
            <div className="border-b border-[#232732] pb-5 space-y-4">
              <h2 className="font-serif text-3xl text-[#F6F5F0]">{draft.title}</h2>
              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 font-mono text-xs">
                <div className="rounded border border-[#232732] bg-[#0A0B0E] p-3">
                  <span className="text-[#9A978D] block uppercase text-[10px]">Date</span>
                  <span className="text-[#F6F5F0]">{draft.date}</span>
                </div>
                <div className="rounded border border-[#232732] bg-[#0A0B0E] p-3">
                  <span className="text-[#9A978D] block uppercase text-[10px]">Duration</span>
                  <span className="text-[#F6F5F0]">{draft.duration}</span>
                </div>
                <div className="rounded border border-[#232732] bg-[#0A0B0E] p-3">
                  <span className="text-[#9A978D] block uppercase text-[10px]">Attendees</span>
                  <span className="text-[#F6F5F0]">{draft.attendees.join(", ")}</span>
                </div>
                <div className="rounded border border-[#232732] bg-[#0A0B0E] p-3">
                  <span className="text-[#9A978D] block uppercase text-[10px]">Next Meeting</span>
                  <span className="text-[#F6F5F0]">{draft.next_meeting_date}</span>
                </div>
              </div>
            </div>

            {/* Agenda & Discussion Points */}
            <section className="space-y-3">
              <h3 className="font-serif text-2xl">1. Agenda &amp; Key Discussion Points</h3>
              {draft.agenda_topics.length === 0 ? (
                <p className="text-sm text-[#9A978D]">Not mentioned.</p>
              ) : (
                <div className="space-y-3">
                  {draft.agenda_topics.map((topic, idx) => (
                    <div
                      key={idx}
                      className="rounded-lg border border-[#232732] bg-[#0A0B0E] p-4 space-y-2"
                    >
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs text-[#22C55E]">[{topic.timestamp}]</span>
                        <h4 className="font-medium text-[#F6F5F0]">{topic.topic}</h4>
                      </div>
                      <ul className="list-disc list-inside space-y-1 text-sm text-[#D5D2C8]">
                        {topic.discussion_points.map((pt, pi) => (
                          <li key={pi}>{pt}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Decisions */}
            <section className="space-y-3">
              <h3 className="font-serif text-2xl">2. Decisions &amp; Consensus Integrity</h3>
              {draft.decisions.length === 0 ? (
                <p className="text-sm text-[#9A978D]">Not mentioned.</p>
              ) : (
                <div className="space-y-2.5">
                  {draft.decisions.map((d, i) => (
                    <div
                      key={i}
                      className="rounded-lg border border-[#232732] bg-[#0A0B0E] p-4 flex flex-wrap items-center justify-between gap-3"
                    >
                      <div className="space-y-1">
                        <p className="text-sm font-medium text-[#F6F5F0]">{d.statement}</p>
                        <p className="font-mono text-xs text-[#9A978D]">{d.consensus_assessment}</p>
                      </div>
                      <div className="flex items-center gap-2">
                        <StatusBadge label={d.consensus_label} />
                        <span className="font-mono text-xs text-[#9A978D]">
                          {d.consensus_score}/100
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Action Items */}
            <section className="space-y-3">
              <h3 className="font-serif text-2xl">3. Action Items (Commitment Tracker)</h3>
              {draft.action_items.length === 0 ? (
                <p className="text-sm text-[#9A978D]">Not mentioned.</p>
              ) : (
                <div className="rounded-lg border border-[#232732] overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-[#0A0B0E] border-b border-[#232732] font-mono text-[11px] uppercase text-[#9A978D]">
                      <tr>
                        <th className="p-3">Task</th>
                        <th className="p-3">Owner</th>
                        <th className="p-3">Deadline</th>
                        <th className="p-3 text-right">Clarity Score</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#232732]">
                      {draft.action_items.map((a, i) => (
                        <tr key={i}>
                          <td className="p-3">{a.task}</td>
                          <td className="p-3 font-mono text-xs">{a.owner}</td>
                          <td className="p-3 font-mono text-xs text-[#D5D2C8]">{a.deadline}</td>
                          <td className="p-3 text-right font-mono text-xs text-[#22C55E]">
                            {a.clarity_score}/100
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {/* Open Issues & Next Meeting */}
            <section className="space-y-2">
              <h3 className="font-serif text-2xl">4. Open Issues &amp; Next Meeting</h3>
              <ul className="list-disc list-inside space-y-1 text-sm text-[#D5D2C8]">
                {draft.open_issues.map((issue, i) => (
                  <li key={i}>{issue}</li>
                ))}
              </ul>
              <p className="font-mono text-xs text-[#9A978D] pt-1">
                Next Meeting Date: <span className="text-[#F6F5F0]">{draft.next_meeting_date}</span>
              </p>
            </section>
          </div>
        )}

        {draft && mode === "edit" && (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              saveMutation.mutate(draft);
            }}
            className="rounded-xl border border-[#232732] bg-[#111318] p-6 space-y-6"
          >
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block font-mono text-xs text-[#9A978D] mb-1">Title</label>
                <input
                  type="text"
                  value={draft.title}
                  onChange={(e) => setDraft({ ...draft, title: e.target.value })}
                  className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-mono text-xs text-[#9A978D] mb-1">Next Meeting Date</label>
                <input
                  type="text"
                  value={draft.next_meeting_date}
                  onChange={(e) => setDraft({ ...draft, next_meeting_date: e.target.value })}
                  className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-mono text-xs text-[#9A978D] mb-1">
                  Attendees (comma-separated)
                </label>
                <input
                  type="text"
                  value={draft.attendees.join(", ")}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      attendees: e.target.value
                        .split(",")
                        .map((s) => s.trim())
                        .filter(Boolean),
                    })
                  }
                  className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block font-mono text-xs text-[#9A978D] mb-1">
                  Open Issues (one per line)
                </label>
                <textarea
                  rows={3}
                  value={draft.open_issues.join("\n")}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      open_issues: e.target.value.split("\n").filter((l) => l.trim()),
                    })
                  }
                  className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-xs font-mono"
                />
              </div>
            </div>

            <div className="space-y-3">
              <h3 className="font-serif text-xl">Agenda Topics &amp; Discussion Bullets</h3>
              {draft.agenda_topics.map((topic, tIdx) => (
                <div key={tIdx} className="rounded border border-[#232732] bg-[#0A0B0E] p-3.5 space-y-2">
                  <div className="grid sm:grid-cols-12 gap-2">
                    <input
                      type="text"
                      value={topic.timestamp}
                      onChange={(e) => {
                        const copy = [...draft.agenda_topics];
                        copy[tIdx] = { ...topic, timestamp: e.target.value };
                        setDraft({ ...draft, agenda_topics: copy });
                      }}
                      className="sm:col-span-2 rounded border border-[#232732] bg-[#111318] px-2.5 py-1.5 font-mono text-xs"
                    />
                    <input
                      type="text"
                      value={topic.topic}
                      onChange={(e) => {
                        const copy = [...draft.agenda_topics];
                        copy[tIdx] = { ...topic, topic: e.target.value };
                        setDraft({ ...draft, agenda_topics: copy });
                      }}
                      className="sm:col-span-10 rounded border border-[#232732] bg-[#111318] px-2.5 py-1.5 text-sm"
                    />
                  </div>
                  <textarea
                    rows={3}
                    value={topic.discussion_points.join("\n")}
                    onChange={(e) => {
                      const copy = [...draft.agenda_topics];
                      copy[tIdx] = {
                        ...topic,
                        discussion_points: e.target.value.split("\n").filter((l) => l.trim()),
                      };
                      setDraft({ ...draft, agenda_topics: copy });
                    }}
                    className="w-full rounded border border-[#232732] bg-[#111318] px-2.5 py-1.5 text-xs"
                  />
                </div>
              ))}
            </div>

            <div className="space-y-3">
              <h3 className="font-serif text-xl">Action Items</h3>
              {draft.action_items.map((a, aIdx) => (
                <div key={aIdx} className="grid sm:grid-cols-12 gap-2">
                  <input
                    type="text"
                    value={a.task}
                    onChange={(e) => {
                      const copy = [...draft.action_items];
                      copy[aIdx] = { ...a, task: e.target.value };
                      setDraft({ ...draft, action_items: copy });
                    }}
                    className="sm:col-span-6 rounded border border-[#232732] bg-[#0A0B0E] px-2.5 py-1.5 text-xs"
                  />
                  <input
                    type="text"
                    value={a.owner}
                    onChange={(e) => {
                      const copy = [...draft.action_items];
                      copy[aIdx] = { ...a, owner: e.target.value };
                      setDraft({ ...draft, action_items: copy });
                    }}
                    className="sm:col-span-3 rounded border border-[#232732] bg-[#0A0B0E] px-2.5 py-1.5 text-xs font-mono"
                  />
                  <input
                    type="text"
                    value={a.deadline}
                    onChange={(e) => {
                      const copy = [...draft.action_items];
                      copy[aIdx] = { ...a, deadline: e.target.value };
                      setDraft({ ...draft, action_items: copy });
                    }}
                    className="sm:col-span-3 rounded border border-[#232732] bg-[#0A0B0E] px-2.5 py-1.5 text-xs font-mono"
                  />
                </div>
              ))}
            </div>

            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setMode("preview")}
                className="px-4 py-2 rounded border border-[#2C3242] font-mono text-xs"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saveMutation.isPending}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded bg-[#22C55E] text-[#0A0B0E] font-mono text-xs font-semibold"
              >
                <Save className="w-3.5 h-3.5" />
                {saveMutation.isPending ? "Saving..." : "Save & Preview"}
              </button>
            </div>
          </form>
        )}
      </div>
    </AppShell>
  );
};
