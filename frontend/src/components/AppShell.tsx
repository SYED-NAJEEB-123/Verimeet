import React from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  CheckSquare,
  FileSearch,
  FlaskConical,
  GitBranch,
  LogOut,
  Upload,
} from "lucide-react";
import { clearAuthSession, getStoredUser } from "../lib/api";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: BarChart3 },
  { to: "/upload", label: "Upload & Audit", icon: Upload },
  { to: "/series", label: "Commitments", icon: CheckCircle2 },
  { to: "/tasks", label: "Tasks Kanban", icon: CheckSquare },
  { to: "/timeline", label: "Decision Timeline", icon: GitBranch },
  { to: "/at-risk", label: "Decisions at Risk", icon: AlertTriangle },
  { to: "/search", label: "Search Library", icon: FileSearch },
  { to: "/evaluation", label: "Evaluation", icon: FlaskConical },
];

export const AppShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const navigate = useNavigate();
  const user = getStoredUser();

  const handleLogout = () => {
    clearAuthSession();
    navigate("/login");
  };

  return (
    <div className="min-h-screen bg-[#0A0B0E] text-[#F6F5F0] flex flex-col md:flex-row">
      <aside className="w-full md:w-64 border-b md:border-b-0 md:border-r border-[#232732] bg-[#0F1116] flex flex-col justify-between shrink-0">
        <div>
          <Link
            to="/"
            className="flex items-center gap-2.5 px-5 py-4 border-b border-[#232732]"
          >
            <Activity className="w-5 h-5 text-[#22C55E]" />
            <div>
              <span className="font-serif text-xl tracking-tight text-[#F6F5F0]">
                VeriMeet
              </span>
              <span className="block font-mono text-[10px] uppercase tracking-widest text-[#9A978D]">
                Integrity Engine
              </span>
            </div>
          </Link>

          <nav className="p-3 space-y-1">
            {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 px-3 py-2 rounded-md text-sm transition-colors ${
                    isActive
                      ? "bg-[#1A1E28] text-[#F6F5F0] border border-[#2C3242]"
                      : "text-[#9A978D] hover:text-[#F6F5F0] hover:bg-[#161922]"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="p-4 border-t border-[#232732] flex items-center justify-between gap-2">
          <div className="min-w-0">
            <p className="text-xs font-medium text-[#F6F5F0] truncate">
              {user?.full_name || "Guest"}
            </p>
            <p className="font-mono text-[10px] text-[#9A978D] uppercase">
              {user?.role || "Member"}
            </p>
          </div>
          <button
            onClick={handleLogout}
            title="Sign out"
            className="p-2 rounded border border-[#232732] text-[#9A978D] hover:text-[#EF4444] hover:border-[#EF4444]/40 transition-colors"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </aside>

      <main className="flex-1 min-w-0 overflow-y-auto">
        <div className="max-w-7xl mx-auto p-4 sm:p-6 lg:p-8">{children}</div>
      </main>
    </div>
  );
};
