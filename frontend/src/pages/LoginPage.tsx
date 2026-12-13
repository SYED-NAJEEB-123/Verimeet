import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Activity, Lock } from "lucide-react";
import { apiFetch, setAuthSession } from "../lib/api";

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("admin@verimeet.ai");
  const [password, setPassword] = useState("verimeet123");
  const [fullName, setFullName] = useState("");
  const [role, setRole] = useState<"Admin" | "Member">("Member");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const endpoint = mode === "login" ? "/auth/login" : "/auth/register";
      const payload =
        mode === "login"
          ? { email, password }
          : { email, password, full_name: fullName, role };
      const res = await apiFetch<{ access_token: string; user: any }>(endpoint, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setAuthSession(res.access_token, res.user);
      navigate("/dashboard");
    } catch (err: any) {
      setError(err.message || "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0A0B0E] text-[#F6F5F0] xray-grid flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-xl border border-[#232732] bg-[#111318] p-7 space-y-6">
        <div className="flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2">
            <Activity className="w-5 h-5 text-[#22C55E]" />
            <span className="font-serif text-2xl">VeriMeet</span>
          </Link>
          <span className="font-mono text-[11px] text-[#9A978D] uppercase">
            JWT Auth
          </span>
        </div>

        <div>
          <h1 className="font-serif text-3xl">
            {mode === "login" ? "Sign in to Workspace" : "Create Account"}
          </h1>
          <p className="text-xs text-[#9A978D] mt-1">
            Seeded demo credentials are prefilled for quick testing.
          </p>
        </div>

        {error && (
          <div className="rounded border border-[#EF4444]/40 bg-[#EF4444]/10 p-3 font-mono text-xs text-[#EF4444]">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <div>
              <label className="block font-mono text-xs text-[#9A978D] mb-1">
                Full Name
              </label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm focus:border-[#22C55E] focus:outline-none"
              />
            </div>
          )}

          <div>
            <label className="block font-mono text-xs text-[#9A978D] mb-1">
              Email
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm focus:border-[#22C55E] focus:outline-none"
            />
          </div>

          <div>
            <label className="block font-mono text-xs text-[#9A978D] mb-1">
              Password
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm focus:border-[#22C55E] focus:outline-none"
            />
          </div>

          {mode === "register" && (
            <div>
              <label className="block font-mono text-xs text-[#9A978D] mb-1">
                Role
              </label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value as "Admin" | "Member")}
                className="w-full rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 text-sm"
              >
                <option value="Member">Member</option>
                <option value="Admin">Admin</option>
              </select>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full inline-flex items-center justify-center gap-2 rounded bg-[#F6F5F0] text-[#0A0B0E] font-medium py-2.5 text-sm hover:bg-[#D5D2C8] disabled:opacity-60 transition-colors"
          >
            <Lock className="w-4 h-4" />
            {loading ? "Authenticating..." : mode === "login" ? "Sign In" : "Create Account"}
          </button>
        </form>

        <div className="pt-2 border-t border-[#232732] flex flex-wrap items-center justify-between gap-2 text-xs">
          <button
            type="button"
            onClick={() => setMode(mode === "login" ? "register" : "login")}
            className="text-[#9A978D] hover:text-[#F6F5F0]"
          >
            {mode === "login" ? "Need an account? Register" : "Already have an account? Sign in"}
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("login");
              setEmail("member@verimeet.ai");
              setPassword("verimeet123");
            }}
            className="font-mono text-[11px] text-[#22C55E] hover:underline"
          >
            Use Member Demo
          </button>
        </div>
      </div>
    </div>
  );
};
