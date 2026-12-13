import React from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowRight,
  Ghost,
  ShieldCheck,
  Upload,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch } from "../lib/api";
import { DashboardOverview, MeetingListItem } from "../lib/types";
import { AppShell } from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";

export const DashboardPage: React.FC = () => {
  const { data: overview, isLoading, error } = useQuery<DashboardOverview>({
    queryKey: ["dashboard-overview"],
    queryFn: () => apiFetch<DashboardOverview>("/dashboard/overview"),
  });

  const { data: meetings } = useQuery<MeetingListItem[]>({
    queryKey: ["meetings"],
    queryFn: () => apiFetch<MeetingListItem[]>("/meetings"),
  });

  return (
    <AppShell>
      <div className="space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-widest text-[#9A978D]">
              Meeting Effectiveness &amp; Integrity
            </p>
            <h1 className="font-serif text-3xl sm:text-4xl mt-1">
              Workspace Audit Dashboard
            </h1>
          </div>
          <Link
            to="/upload"
            className="inline-flex items-center gap-2 px-4 py-2 rounded bg-[#22C55E] text-[#0A0B0E] font-medium text-sm hover:bg-[#16A34A] transition-colors"
          >
            <Upload className="w-4 h-4" />
            Upload Meeting
          </Link>
        </div>

        {isLoading && (
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-28 rounded-xl border border-[#232732] bg-[#111318] animate-pulse" />
            ))}
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-[#EF4444]/40 bg-[#EF4444]/10 p-4 font-mono text-xs text-[#EF4444]">
            {(error as Error).message}
          </div>
        )}

        {overview && (
          <>
            {/* KPI Row */}
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="rounded-xl border border-[#232732] bg-[#111318] p-5">
                <span className="font-mono text-[11px] uppercase text-[#9A978D]">
                  Commitment Integrity
                </span>
                <p className="font-serif text-4xl text-[#22C55E] mt-1">
                  {overview.commitment_integrity_score.toFixed(0)}%
                </p>
                <span className="font-mono text-[11px] text-[#9A978D]">
                  Firm commitments done on time
                </span>
              </div>

              <div className="rounded-xl border border-[#232732] bg-[#111318] p-5">
                <span className="font-mono text-[11px] uppercase text-[#9A978D]">
                  Avg Grounding Score
                </span>
                <p className="font-serif text-4xl text-[#F6F5F0] mt-1">
                  {overview.avg_grounding_score.toFixed(1)}%
                </p>
                <span className="font-mono text-[11px] text-[#9A978D]">
                  Verified against transcript
                </span>
              </div>

              <div className="rounded-xl border border-[#EF4444]/30 bg-[#111318] p-5">
                <span className="font-mono text-[11px] uppercase text-[#EF4444]">
                  Decisions at Risk
                </span>
                <p className="font-serif text-4xl text-[#EF4444] mt-1">
                  {overview.decisions_at_risk_count}
                </p>
                <span className="font-mono text-[11px] text-[#9A978D]">
                  False Consensus / Contested
                </span>
              </div>

              <div className="rounded-xl border border-[#F59E0B]/30 bg-[#111318] p-5">
                <span className="font-mono text-[11px] uppercase text-[#F59E0B]">
                  Zombie Tasks
                </span>
                <p className="font-serif text-4xl text-[#F59E0B] mt-1">
                  {overview.zombie_tasks_count}
                </p>
                <span className="font-mono text-[11px] text-[#9A978D]">
                  Recurring across 2+ meetings
                </span>
              </div>
            </div>

            {/* Charts */}
            <div className="grid lg:grid-cols-2 gap-6">
              <div className="rounded-xl border border-[#232732] bg-[#111318] p-5">
                <h2 className="font-serif text-xl mb-1">
                  Team Consensus &amp; Commitment Trend
                </h2>
                <p className="font-mono text-xs text-[#9A978D] mb-4">
                  Consensus Score vs Commitment Integrity over time
                </p>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={overview.team_trend}>
                      <CartesianGrid stroke="#232732" strokeDasharray="3 3" />
                      <XAxis dataKey="period" stroke="#9A978D" fontSize={12} />
                      <YAxis stroke="#9A978D" fontSize={12} domain={[0, 100]} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0A0B0E",
                          borderColor: "#232732",
                          color: "#F6F5F0",
                        }}
                      />
                      <Line
                        type="monotone"
                        dataKey="avg_consensus_score"
                        name="Avg Consensus"
                        stroke="#22C55E"
                        strokeWidth={2}
                      />
                      <Line
                        type="monotone"
                        dataKey="commitment_integrity_score"
                        name="Commitment Integrity"
                        stroke="#F59E0B"
                        strokeWidth={2}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-[#232732] bg-[#111318] p-5">
                <h2 className="font-serif text-xl mb-1">
                  Per-Meeting Clarity &amp; Grounding
                </h2>
                <p className="font-mono text-xs text-[#9A978D] mb-4">
                  Action-item clarity % and grounding verification per meeting
                </p>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={overview.per_meeting_metrics}>
                      <CartesianGrid stroke="#232732" strokeDasharray="3 3" />
                      <XAxis dataKey="meeting_date" stroke="#9A978D" fontSize={11} />
                      <YAxis stroke="#9A978D" fontSize={12} domain={[0, 100]} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0A0B0E",
                          borderColor: "#232732",
                          color: "#F6F5F0",
                        }}
                      />
                      <Bar dataKey="avg_grounding_score" name="Grounding %" fill="#22C55E" />
                      <Bar dataKey="action_item_clarity_pct" name="Clarity %" fill="#F59E0B" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Decisions at Risk + Zombie Tasks */}
            <div className="grid lg:grid-cols-2 gap-6">
              <div className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="font-serif text-2xl flex items-center gap-2">
                    <AlertTriangle className="w-5 h-5 text-[#EF4444]" />
                    Decisions at Risk
                  </h2>
                  <Link to="/at-risk" className="font-mono text-xs text-[#9A978D] hover:text-[#F6F5F0]">
                    View all →
                  </Link>
                </div>
                {overview.decisions_at_risk.length === 0 ? (
                  <p className="text-sm text-[#9A978D]">No false-consensus decisions flagged.</p>
                ) : (
                  <div className="space-y-3">
                    {overview.decisions_at_risk.slice(0, 4).map((d: any) => (
                      <Link
                        key={d.decision_id}
                        to={`/meetings/${d.meeting_id}`}
                        className="block rounded-lg border border-[#EF4444]/30 bg-[#0A0B0E] p-3.5 hover:border-[#EF4444]/60 transition-colors"
                      >
                        <div className="flex items-center justify-between gap-2 mb-1">
                          <StatusBadge label={d.consensus_label} />
                          <span className="font-mono text-xs text-[#9A978D]">
                            Score {d.consensus_score}/100
                          </span>
                        </div>
                        <p className="text-sm font-medium">{d.statement}</p>
                        <p className="font-mono text-[11px] text-[#9A978D] mt-1">
                          {d.meeting_title} • {d.unresolved_objections?.length || 0} unresolved objection(s)
                        </p>
                      </Link>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="font-serif text-2xl flex items-center gap-2">
                    <Ghost className="w-5 h-5 text-[#EF4444]" />
                    Zombie Task Detector
                  </h2>
                  <Link to="/tasks" className="font-mono text-xs text-[#9A978D] hover:text-[#F6F5F0]">
                    Open Kanban →
                  </Link>
                </div>
                {overview.zombie_tasks.length === 0 ? (
                  <p className="text-sm text-[#9A978D]">No recurring unresolved zombie tasks.</p>
                ) : (
                  <div className="space-y-3">
                    {overview.zombie_tasks.map((z: any, i: number) => (
                      <div
                        key={i}
                        className="rounded-lg border border-[#F59E0B]/30 bg-[#0A0B0E] p-3.5 flex items-center justify-between gap-3"
                      >
                        <div>
                          <p className="text-sm font-medium">{z.title}</p>
                          <p className="font-mono text-[11px] text-[#9A978D] mt-0.5">
                            Owner: {z.owner || "Unassigned"} • Appeared in {z.occurrence_count} meetings
                          </p>
                        </div>
                        <StatusBadge label="ZOMBIE" />
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Meeting Library */}
            <div className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="font-serif text-2xl flex items-center gap-2">
                  <ShieldCheck className="w-5 h-5 text-[#22C55E]" />
                  Audited Meeting Library
                </h2>
                <Link to="/search" className="font-mono text-xs text-[#9A978D] hover:text-[#F6F5F0]">
                  Search &amp; Filter →
                </Link>
              </div>
              {!meetings || meetings.length === 0 ? (
                <p className="text-sm text-[#9A978D]">No meetings uploaded yet.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="border-b border-[#232732] font-mono text-[11px] uppercase text-[#9A978D]">
                      <tr>
                        <th className="py-2.5 pr-4">Meeting</th>
                        <th className="py-2.5 pr-4">Date</th>
                        <th className="py-2.5 pr-4">Consensus</th>
                        <th className="py-2.5 pr-4">Items</th>
                        <th className="py-2.5 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#232732]">
                      {meetings.map((m) => (
                        <tr key={m.id} className="hover:bg-[#161922]/60">
                          <td className="py-3 pr-4">
                            <p className="font-medium text-[#F6F5F0]">{m.title}</p>
                            <div className="flex flex-wrap gap-1 mt-1">
                              {m.tags.map((t) => (
                                <span
                                  key={t}
                                  className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-[#0A0B0E] border border-[#232732] text-[#9A978D]"
                                >
                                  {t}
                                </span>
                              ))}
                            </div>
                          </td>
                          <td className="py-3 pr-4 font-mono text-xs text-[#9A978D]">
                            {new Date(m.meeting_date).toLocaleDateString()}
                          </td>
                          <td className="py-3 pr-4">
                            <span className="font-mono text-xs text-[#F6F5F0]">
                              {m.avg_consensus_score}/100
                            </span>
                            {m.false_consensus_count > 0 && (
                              <span className="ml-2 font-mono text-[10px] text-[#EF4444]">
                                ({m.false_consensus_count} at risk)
                              </span>
                            )}
                          </td>
                          <td className="py-3 pr-4 font-mono text-xs text-[#D5D2C8]">
                            {m.decision_count} dec / {m.action_item_count} act
                          </td>
                          <td className="py-3 text-right space-x-2">
                            <Link
                              to={`/meetings/${m.id}`}
                              className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#2C3242] bg-[#0A0B0E] font-mono text-xs hover:border-[#22C55E]"
                            >
                              Inspect <ArrowRight className="w-3 h-3" />
                            </Link>
                            <Link
                              to={`/meetings/${m.id}/review`}
                              className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-[#2C3242] bg-[#161922] font-mono text-xs hover:border-[#F59E0B]"
                            >
                              Review
                            </Link>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
};
