import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch } from "../lib/api";
import { EvaluationResults } from "../lib/types";
import { AppShell } from "../components/AppShell";

export const EvaluationPage: React.FC = () => {
  const { data, isLoading, error } = useQuery<EvaluationResults>({
    queryKey: ["evaluation-results"],
    queryFn: () => apiFetch<EvaluationResults>("/evaluation/results"),
  });

  return (
    <AppShell>
      <div className="space-y-8">
        <div>
          <p className="font-mono text-xs uppercase text-[#22C55E]">
            Empirical Benchmark &amp; Ablation Study
          </p>
          <h1 className="font-serif text-3xl sm:text-4xl mt-1">
            Consensus Evaluation Results
          </h1>
          {data && (
            <p className="font-mono text-xs text-[#9A978D] mt-1">
              Datasets: {data.dataset_sources.join(", ")} • {data.total_examples} decision windows
            </p>
          )}
        </div>

        {isLoading && <p className="font-mono text-xs text-[#9A978D]">Running evaluation benchmark...</p>}
        {error && (
          <div className="rounded border border-[#EF4444]/40 bg-[#EF4444]/10 p-4 font-mono text-xs text-[#EF4444]">
            {(error as Error).message}
          </div>
        )}

        {data && (
          <>
            <div className="grid lg:grid-cols-2 gap-6">
              <div className="rounded-xl border border-[#232732] bg-[#111318] p-5">
                <h2 className="font-serif text-2xl mb-4">Method Comparison (Macro F1 &amp; κ)</h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.methods}>
                      <CartesianGrid stroke="#232732" strokeDasharray="3 3" />
                      <XAxis dataKey="method" stroke="#9A978D" fontSize={12} />
                      <YAxis stroke="#9A978D" fontSize={12} domain={[0, 1]} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: "#0A0B0E",
                          borderColor: "#232732",
                          color: "#F6F5F0",
                        }}
                      />
                      <Bar dataKey="f1_macro" name="Macro F1" fill="#22C55E" />
                      <Bar dataKey="cohens_kappa" name="Cohen's Kappa" fill="#F59E0B" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-4">
                <h2 className="font-serif text-2xl">Component Ablation Study</h2>
                <table className="w-full text-left font-mono text-xs">
                  <thead className="border-b border-[#232732] text-[#9A978D]">
                    <tr>
                      <th className="py-2">Disabled Component</th>
                      <th className="py-2 text-right">Macro F1</th>
                      <th className="py-2 text-right">Delta</th>
                      <th className="py-2 text-right">Kappa</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#232732]">
                    {data.ablations.map((ab) => (
                      <tr key={ab.ablated_component}>
                        <td className="py-2.5">{ab.ablated_component}</td>
                        <td className="py-2.5 text-right">{ab.f1_macro.toFixed(3)}</td>
                        <td
                          className={`py-2.5 text-right ${
                            ab.f1_delta < 0 ? "text-[#EF4444]" : "text-[#9A978D]"
                          }`}
                        >
                          {ab.f1_delta >= 0 ? `+${ab.f1_delta.toFixed(3)}` : ab.f1_delta.toFixed(3)}
                        </td>
                        <td className="py-2.5 text-right">{ab.cohens_kappa.toFixed(3)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="rounded-xl border border-[#232732] bg-[#111318] p-5 overflow-x-auto">
              <h2 className="font-serif text-2xl mb-3">Detailed Method Metrics</h2>
              <table className="w-full text-left font-mono text-xs">
                <thead className="border-b border-[#232732] text-[#9A978D]">
                  <tr>
                    <th className="py-2">Method</th>
                    <th className="py-2 text-right">Precision</th>
                    <th className="py-2 text-right">Recall</th>
                    <th className="py-2 text-right">Macro F1</th>
                    <th className="py-2 text-right">Cohen&apos;s Kappa</th>
                    <th className="py-2 text-right">Accuracy</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#232732]">
                  {data.methods.map((m) => (
                    <tr key={m.method}>
                      <td className="py-2.5 font-semibold">{m.method}</td>
                      <td className="py-2.5 text-right">{m.precision.toFixed(3)}</td>
                      <td className="py-2.5 text-right">{m.recall.toFixed(3)}</td>
                      <td className="py-2.5 text-right text-[#22C55E]">{m.f1_macro.toFixed(3)}</td>
                      <td className="py-2.5 text-right">{m.cohens_kappa.toFixed(3)}</td>
                      <td className="py-2.5 text-right">{m.accuracy.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
};
