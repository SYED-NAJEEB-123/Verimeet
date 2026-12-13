import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Ghost, LayoutGrid, List, Plus } from "lucide-react";
import { apiFetch } from "../lib/api";
import { TaskItem } from "../lib/types";
import { AppShell } from "../components/AppShell";
import { StatusBadge } from "../components/StatusBadge";

const COLUMNS: Array<TaskItem["status"]> = ["Todo", "In Progress", "Done", "Blocked"];

export const TasksKanbanPage: React.FC = () => {
  const qc = useQueryClient();
  const [view, setView] = useState<"kanban" | "list">("kanban");
  const [zombieOnly, setZombieOnly] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newOwner, setNewOwner] = useState("");
  const [newPriority, setNewPriority] = useState("Medium");

  const { data: tasks = [], isLoading } = useQuery<TaskItem[]>({
    queryKey: ["tasks", zombieOnly],
    queryFn: () => apiFetch<TaskItem[]>(`/tasks?zombie_only=${zombieOnly}`),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiFetch("/tasks", {
        method: "POST",
        body: JSON.stringify({
          title: newTitle,
          owner_name: newOwner || null,
          priority: newPriority,
          status: "Todo",
        }),
      }),
    onSuccess: () => {
      setNewTitle("");
      setNewOwner("");
      qc.invalidateQueries({ queryKey: ["tasks"] });
    },
  });

  const updateStatus = useMutation({
    mutationFn: ({ id, status }: { id: number; status: TaskItem["status"] }) =>
      apiFetch(`/tasks/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["tasks"] });
      qc.invalidateQueries({ queryKey: ["dashboard-overview"] });
    },
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase text-[#9A978D]">
              Commitment Follow-Through
            </p>
            <h1 className="font-serif text-3xl sm:text-4xl mt-1">Tasks Manager</h1>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setZombieOnly(!zombieOnly)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded border font-mono text-xs ${
                zombieOnly
                  ? "border-[#EF4444] bg-[#EF4444]/10 text-[#EF4444]"
                  : "border-[#232732] bg-[#111318] text-[#9A978D]"
              }`}
            >
              <Ghost className="w-3.5 h-3.5" /> Zombies Only
            </button>
            <button
              onClick={() => setView("kanban")}
              className={`p-2 rounded border ${
                view === "kanban" ? "border-[#F6F5F0] bg-[#1D212D]" : "border-[#232732]"
              }`}
              title="Kanban view"
            >
              <LayoutGrid className="w-4 h-4" />
            </button>
            <button
              onClick={() => setView("list")}
              className={`p-2 rounded border ${
                view === "list" ? "border-[#F6F5F0] bg-[#1D212D]" : "border-[#232732]"
              }`}
              title="List view"
            >
              <List className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Quick add task */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (newTitle.trim()) createMutation.mutate();
          }}
          className="rounded-xl border border-[#232732] bg-[#111318] p-4 grid sm:grid-cols-12 gap-3"
        >
          <input
            type="text"
            placeholder="Add new task..."
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            className="sm:col-span-6 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
          />
          <input
            type="text"
            placeholder="Owner"
            value={newOwner}
            onChange={(e) => setNewOwner(e.target.value)}
            className="sm:col-span-2 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
          />
          <select
            value={newPriority}
            onChange={(e) => setNewPriority(e.target.value)}
            className="sm:col-span-2 rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
          >
            <option>Low</option>
            <option>Medium</option>
            <option>High</option>
            <option>Critical</option>
          </select>
          <button
            type="submit"
            className="sm:col-span-2 inline-flex items-center justify-center gap-1 rounded bg-[#22C55E] text-[#0A0B0E] font-medium text-sm py-2"
          >
            <Plus className="w-4 h-4" /> Add Task
          </button>
        </form>

        {isLoading && <p className="font-mono text-xs text-[#9A978D]">Loading tasks...</p>}

        {view === "kanban" ? (
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-4">
            {COLUMNS.map((col) => {
              const colTasks = tasks.filter((t) => t.status === col);
              return (
                <div
                  key={col}
                  className="rounded-xl border border-[#232732] bg-[#111318] p-3.5 space-y-3"
                >
                  <div className="flex items-center justify-between border-b border-[#232732] pb-2">
                    <span className="font-mono text-xs uppercase font-semibold">{col}</span>
                    <span className="font-mono text-xs text-[#9A978D]">{colTasks.length}</span>
                  </div>
                  <div className="space-y-2.5">
                    {colTasks.map((t) => (
                      <div
                        key={t.id}
                        className={`rounded-lg border p-3 space-y-2 ${
                          t.is_zombie
                            ? "border-[#EF4444]/40 bg-[#EF4444]/5"
                            : "border-[#232732] bg-[#0A0B0E]"
                        }`}
                      >
                        <div className="flex flex-wrap items-center gap-1.5">
                          {t.is_zombie && <StatusBadge label="ZOMBIE" />}
                          <StatusBadge label={t.commitment_type} />
                          <span className="font-mono text-[10px] text-[#9A978D]">
                            {t.priority}
                          </span>
                        </div>
                        <p className="text-sm font-medium">{t.title}</p>
                        <p className="font-mono text-[11px] text-[#9A978D]">
                          {t.owner_name || "Unassigned"} • {t.due_date || "No due date"}
                        </p>
                        <select
                          value={t.status}
                          onChange={(e) =>
                            updateStatus.mutate({
                              id: t.id,
                              status: e.target.value as TaskItem["status"],
                            })
                          }
                          className="w-full rounded border border-[#232732] bg-[#111318] px-2 py-1 font-mono text-[11px]"
                        >
                          {COLUMNS.map((c) => (
                            <option key={c} value={c}>
                              Move to {c}
                            </option>
                          ))}
                        </select>
                      </div>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <div className="rounded-xl border border-[#232732] bg-[#111318] overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-[#232732] font-mono text-[11px] uppercase text-[#9A978D]">
                <tr>
                  <th className="p-3">Task</th>
                  <th className="p-3">Owner</th>
                  <th className="p-3">Priority</th>
                  <th className="p-3">Commitment</th>
                  <th className="p-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#232732]">
                {tasks.map((t) => (
                  <tr key={t.id}>
                    <td className="p-3">
                      <span className="font-medium">{t.title}</span>
                      {t.is_zombie && <span className="ml-2"><StatusBadge label="ZOMBIE" /></span>}
                    </td>
                    <td className="p-3 font-mono text-xs text-[#9A978D]">{t.owner_name || "Unassigned"}</td>
                    <td className="p-3 font-mono text-xs">{t.priority}</td>
                    <td className="p-3"><StatusBadge label={t.commitment_type} /></td>
                    <td className="p-3">
                      <select
                        value={t.status}
                        onChange={(e) =>
                          updateStatus.mutate({
                            id: t.id,
                            status: e.target.value as TaskItem["status"],
                          })
                        }
                        className="rounded border border-[#232732] bg-[#0A0B0E] px-2 py-1 font-mono text-xs"
                      >
                        {COLUMNS.map((c) => (
                          <option key={c} value={c}>{c}</option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
};
