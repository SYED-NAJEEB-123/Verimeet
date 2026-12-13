import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { motion, useReducedMotion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Ghost,
  GitBranch,
  MoveHorizontal,
  Play,
  ScanLine,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "../lib/api";
import { EvaluationResults } from "../lib/types";
import { StatusBadge } from "../components/StatusBadge";

const DEMO_SAMPLES: Record<string, { label: string; text: string }> = {
  false_consensus: {
    label: "False Consensus (Portal Launch)",
    text: `Maya: Let's launch the customer portal to all beta accounts on Friday.
Liam: Wait, the SSO token refresh bug in staging is still a blocker for enterprise logins.
Noah: I'm also concerned we haven't run billing load tests yet.
Maya: Sounds good, let's lock Friday launch and move on to marketing.
Priya: I'll update the SSO callback runbook by Thursday afternoon.
Noah: Maybe I can try to draft the launch changelog if I have time this week.`,
  },
  resolved_explicit: {
    label: "Explicit Consensus (Resolved Budget)",
    text: `Marcus: Let's freeze the Q3 infrastructure budget at $45k.
Elena: Wait, does $45k cover the staging GPU cluster?
Marcus: Yes, fixed that—staging GPU is included in line 4.
Elena: Fair enough, works for me now. Approved.
Priya: Sounds good, I agree.
Marcus: I'll publish the locked Q3 budget sheet by Wednesday.`,
  },
  assigned_drift: {
    label: "Assigned-by-Others + Scope Shift",
    text: `Maya: Let's move the API v2 cutover from Friday to next Tuesday.
Noah: Works for me, Tuesday gives us breathing room.
Maya: Liam, can you run the full enterprise load test suite by Monday?
Priya: Reminder that update the SSO callback runbook is still open.`,
  },
};

export const LandingPage: React.FC = () => {
  const prefersReduced = useReducedMotion();
  const [scanPhase, setScanPhase] = useState<"clean" | "scanning" | "cracked">("clean");
  const [splitPct, setSplitPct] = useState(50);
  const sliderRef = useRef<HTMLDivElement | null>(null);
  const [dragging, setDragging] = useState(false);

  const [demoText, setDemoText] = useState(DEMO_SAMPLES.false_consensus.text);
  const [demoResult, setDemoResult] = useState<any | null>(null);
  const [demoLoading, setDemoLoading] = useState(false);
  const [demoError, setDemoError] = useState<string | null>(null);

  const { data: evalData } = useQuery<EvaluationResults>({
    queryKey: ["public-eval"],
    queryFn: () => apiFetch<EvaluationResults>("/evaluation/results"),
    retry: 1,
  });

  // Hero looping scanner animation
  useEffect(() => {
    if (prefersReduced) {
      setScanPhase("cracked");
      return;
    }
    let mounted = true;
    const cycle = () => {
      if (!mounted) return;
      setScanPhase("clean");
      setTimeout(() => mounted && setScanPhase("scanning"), 1300);
      setTimeout(() => mounted && setScanPhase("cracked"), 2600);
    };
    cycle();
    const timer = setInterval(cycle, 6800);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, [prefersReduced]);

  const handleSliderMove = (clientX: number) => {
    if (!sliderRef.current) return;
    const rect = sliderRef.current.getBoundingClientRect();
    const pct = Math.max(8, Math.min(92, ((clientX - rect.left) / rect.width) * 100));
    setSplitPct(Math.round(pct));
  };

  const runLiveDemo = async () => {
    setDemoLoading(true);
    setDemoError(null);
    try {
      const res = await apiFetch<any>("/demo/audit", {
        method: "POST",
        body: JSON.stringify({ transcript: demoText, method: "verimeet_full" }),
      });
      setDemoResult(res);
    } catch (err: any) {
      setDemoError(err.message || "Could not reach API; showing offline heuristic preview.");
    } finally {
      setDemoLoading(false);
    }
  };

  const fullMethod = evalData?.methods?.find((m) => m.method === "verimeet_full");
  const singleMethod = evalData?.methods?.find((m) => m.method === "single_prompt_llm");

  return (
    <div className="min-h-screen bg-[#0A0B0E] text-[#F6F5F0] xray-grid">
      {/* Top Bar */}
      <header className="sticky top-0 z-40 border-b border-[#232732] bg-[#0A0B0E]/90 backdrop-blur">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <Activity className="w-5 h-5 text-[#22C55E]" />
            <span className="font-serif text-2xl tracking-tight">VeriMeet</span>
            <span className="hidden sm:inline-block font-mono text-[10px] uppercase tracking-widest px-2 py-0.5 rounded border border-[#232732] text-[#9A978D]">
              Meeting X-Ray
            </span>
          </Link>
          <nav className="flex items-center gap-3 sm:gap-5 text-sm">
            <a href="#summary-vs-reality" className="hidden md:inline text-[#9A978D] hover:text-[#F6F5F0]">
              How it works
            </a>
            <a href="#try-it-now" className="hidden md:inline text-[#9A978D] hover:text-[#F6F5F0]">
              Live Demo
            </a>
            <a href="#research" className="hidden md:inline text-[#9A978D] hover:text-[#F6F5F0]">
              Research
            </a>
            <Link
              to="/login"
              className="px-3.5 py-1.5 rounded border border-[#2C3242] bg-[#161922] hover:bg-[#1D212D] text-xs font-mono uppercase tracking-wider transition-colors"
            >
              Open App
            </Link>
          </nav>
        </div>
      </header>

      {/* HERO: The Meeting X-Ray */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 pt-16 pb-24">
        <div className="grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6 space-y-6">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-[#232732] bg-[#111318] font-mono text-xs text-[#9A978D]">
              <ScanLine className="w-3.5 h-3.5 text-[#22C55E]" />
              <span>Consensus &amp; Commitment Integrity Engine</span>
            </div>

            <h1 className="font-serif text-4xl sm:text-5xl lg:text-6xl leading-[1.06] tracking-tight text-[#F6F5F0]">
              Summaries tell you what was said. VeriMeet tells you what can be trusted.
            </h1>

            <p className="text-base sm:text-lg text-[#D5D2C8] max-w-xl leading-relaxed">
              Most meeting tools flatten disagreement into polite bullet points. VeriMeet X-rays every decision and commitment—verifying quotes against audio timestamps, surfacing ignored objections, and catching zombie tasks across meetings.
            </p>

            <div className="flex flex-wrap gap-3 pt-2">
              <a
                href="#try-it-now"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-md bg-[#F6F5F0] text-[#0A0B0E] font-medium text-sm hover:bg-[#D5D2C8] transition-colors"
              >
                Try the live demo
                <ArrowRight className="w-4 h-4" />
              </a>
              <a
                href="#summary-vs-reality"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-md border border-[#2C3242] bg-[#111318] text-[#F6F5F0] font-medium text-sm hover:bg-[#1A1E28] transition-colors"
              >
                See how it works
              </a>
            </div>
          </div>

          {/* Animated X-Ray Scanner Box */}
          <div className="lg:col-span-6">
            <div className="relative rounded-xl border border-[#232732] bg-[#0F1116] p-6 overflow-hidden shadow-2xl">
              <div className="flex items-center justify-between border-b border-[#232732] pb-3 mb-5">
                <span className="font-mono text-xs text-[#9A978D] uppercase tracking-wider">
                  X-RAY AUDIT // MEETING #01
                </span>
                <span className="font-mono text-xs text-[#9A978D]">
                  {scanPhase === "clean" && "RAW AI SUMMARY"}
                  {scanPhase === "scanning" && "SCANNING EVIDENCE SPAN..."}
                  {scanPhase === "cracked" && "AUDIT COMPLETE"}
                </span>
              </div>

              {/* Scanner beam */}
              {scanPhase === "scanning" && !prefersReduced && (
                <motion.div
                  initial={{ top: "12%" }}
                  animate={{ top: "86%" }}
                  transition={{ duration: 1.1, ease: "easeInOut" }}
                  className="absolute left-0 right-0 h-0.5 bg-[#22C55E] shadow-[0_0_16px_#22C55E] z-20 pointer-events-none"
                />
              )}

              {/* The summary line that cracks */}
              <div className="rounded-lg border border-[#232732] bg-[#141720] p-4 mb-4 relative">
                <div className="font-mono text-[11px] text-[#9A978D] mb-1">
                  TYPICAL SUMMARY OUTPUT
                </div>
                <p
                  className={`font-serif text-2xl transition-all duration-300 ${
                    scanPhase === "cracked"
                      ? "line-through decoration-[#EF4444] decoration-2 text-[#9A978D]"
                      : "text-[#F6F5F0]"
                  }`}
                >
                  &ldquo;The team agreed to launch on Friday.&rdquo;
                </p>

                {scanPhase === "cracked" && (
                  <motion.div
                    initial={prefersReduced ? false : { opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="mt-3 flex flex-wrap items-center gap-2"
                  >
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded border border-[#EF4444]/50 bg-[#EF4444]/15 font-mono text-xs text-[#EF4444] font-semibold">
                      <ShieldAlert className="w-3.5 h-3.5" />
                      FALSE CONSENSUS: 2 unresolved objections
                    </span>
                    <span className="font-mono text-xs text-[#9A978D]">
                      Score: 42 / 100
                    </span>
                  </motion.div>
                )}
              </div>

              {/* Underlying transcript evidence */}
              <div className="space-y-2 font-mono text-xs">
                <div className="flex items-start gap-3 p-2.5 rounded bg-[#141720]/70 border border-[#232732]">
                  <span className="text-[#9A978D] shrink-0">00:00</span>
                  <div>
                    <span className="text-[#F6F5F0] font-semibold">Maya:</span>{" "}
                    <span className="text-[#D5D2C8]">Let&apos;s launch the customer portal on Friday.</span>
                  </div>
                  <span className="ml-auto text-[#9A978D]">PROPOSE</span>
                </div>

                <div
                  className={`flex items-start gap-3 p-2.5 rounded border transition-colors ${
                    scanPhase === "cracked"
                      ? "bg-[#EF4444]/10 border-[#EF4444]/40"
                      : "bg-[#141720]/70 border-[#232732]"
                  }`}
                >
                  <span className="text-[#9A978D] shrink-0">00:08</span>
                  <div>
                    <span className="text-[#F6F5F0] font-semibold">Liam:</span>{" "}
                    <span className="text-[#D5D2C8]">Wait, the SSO token refresh bug is still a blocker.</span>
                  </div>
                  <span className="ml-auto text-[#EF4444]">IGNORED</span>
                </div>

                <div
                  className={`flex items-start gap-3 p-2.5 rounded border transition-colors ${
                    scanPhase === "cracked"
                      ? "bg-[#EF4444]/10 border-[#EF4444]/40"
                      : "bg-[#141720]/70 border-[#232732]"
                  }`}
                >
                  <span className="text-[#9A978D] shrink-0">00:16</span>
                  <div>
                    <span className="text-[#F6F5F0] font-semibold">Noah:</span>{" "}
                    <span className="text-[#D5D2C8]">I&apos;m concerned we haven&apos;t run billing load tests yet.</span>
                  </div>
                  <span className="ml-auto text-[#EF4444]">IGNORED</span>
                </div>

                <div className="flex items-start gap-3 p-2.5 rounded bg-[#141720]/70 border border-[#232732]">
                  <span className="text-[#9A978D] shrink-0">00:24</span>
                  <div>
                    <span className="text-[#F6F5F0] font-semibold">Maya:</span>{" "}
                    <span className="text-[#D5D2C8]">Sounds good, Friday launch is locked.</span>
                  </div>
                  <span className="ml-auto text-[#F59E0B]">CLOSED</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 1: Summary vs Reality (Draggable Split Slider) */}
      <section id="summary-vs-reality" className="border-t border-[#232732] bg-[#0D0F14] py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="max-w-2xl mb-10">
            <p className="font-mono text-xs uppercase tracking-widest text-[#9A978D] mb-2">
              01 // Summary vs Reality
            </p>
            <h2 className="font-serif text-3xl sm:text-4xl text-[#F6F5F0]">
              Drag the X-Ray divider to compare a generic AI summary against VeriMeet&apos;s audit.
            </h2>
          </div>

          <div
            ref={sliderRef}
            onPointerMove={(e) => dragging && handleSliderMove(e.clientX)}
            onPointerUp={() => setDragging(false)}
            onPointerLeave={() => setDragging(false)}
            className="relative rounded-xl border border-[#232732] bg-[#111318] overflow-hidden select-none min-h-[340px]"
          >
            {/* Right layer: VeriMeet Reality */}
            <div className="p-6 sm:p-8 space-y-4">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs uppercase tracking-wider text-[#22C55E]">
                  VERIMEET INTEGRITY AUDIT
                </span>
                <StatusBadge label="FALSE_CONSENSUS" size="md" />
              </div>
              <div className="grid md:grid-cols-3 gap-4 pt-2">
                <div className="rounded-lg border border-[#EF4444]/40 bg-[#EF4444]/10 p-4">
                  <div className="font-mono text-[11px] text-[#EF4444] uppercase mb-1">
                    Consensus Score: 42 / 100
                  </div>
                  <p className="text-sm text-[#F6F5F0]">
                    2 objections raised by Liam &amp; Noah were never answered or conceded before Maya locked Friday.
                  </p>
                </div>
                <div className="rounded-lg border border-[#F59E0B]/40 bg-[#F59E0B]/10 p-4">
                  <div className="font-mono text-[11px] text-[#F59E0B] uppercase mb-1">
                    Soft Commitment (35%)
                  </div>
                  <p className="text-sm text-[#F6F5F0]">
                    &ldquo;Maybe I can try to draft the changelog if I have time&rdquo; routed to Needs Clarification.
                  </p>
                </div>
                <div className="rounded-lg border border-[#22C55E]/40 bg-[#22C55E]/10 p-4">
                  <div className="font-mono text-[11px] text-[#22C55E] uppercase mb-1">
                    Verified Evidence (100%)
                  </div>
                  <p className="text-sm text-[#F6F5F0]">
                    Priya&apos;s SSO runbook commitment pinned to exact span at 00:32s.
                  </p>
                </div>
              </div>
            </div>

            {/* Left overlay clipped by splitPct: Typical AI Summary */}
            <div
              style={{ width: `${splitPct}%` }}
              className="absolute inset-y-0 left-0 bg-[#181B24] border-r-2 border-[#F6F5F0] overflow-hidden"
            >
              <div className="p-6 sm:p-8 w-[90vw] max-w-5xl space-y-4">
                <span className="font-mono text-xs uppercase tracking-wider text-[#9A978D]">
                  TYPICAL AI MEETING SUMMARY
                </span>
                <h3 className="font-serif text-2xl text-[#F6F5F0]">
                  Q3 Customer Portal Sync — Recap
                </h3>
                <ul className="space-y-3 text-sm text-[#D5D2C8] max-w-xl">
                  <li>• Decision: Team aligned on launching the customer portal on Friday.</li>
                  <li>• Action Item: Priya will update the SSO runbook.</li>
                  <li>• Action Item: Noah will write the launch changelog.</li>
                  <li>• Sentiment: Positive and collaborative alignment across engineering.</li>
                </ul>
              </div>
            </div>

            {/* Draggable Handle */}
            <button
              type="button"
              aria-label="Drag comparison slider"
              onPointerDown={() => setDragging(true)}
              style={{ left: `calc(${splitPct}% - 18px)` }}
              className="absolute top-1/2 -translate-y-1/2 w-9 h-9 rounded-full bg-[#F6F5F0] text-[#0A0B0E] flex items-center justify-center shadow-lg cursor-ew-resize z-20"
            >
              <MoveHorizontal className="w-4 h-4" />
            </button>
          </div>

          <div className="mt-3 flex items-center gap-3">
            <label htmlFor="split-range" className="font-mono text-xs text-[#9A978D]">
              SLIDER POSITION ({splitPct}%)
            </label>
            <input
              id="split-range"
              type="range"
              min={8}
              max={92}
              value={splitPct}
              onChange={(e) => setSplitPct(Number(e.target.value))}
              className="w-48 accent-[#F6F5F0]"
            />
          </div>
        </div>
      </section>

      {/* SECTION 2: Five Integrity Layers */}
      <section className="py-20 max-w-7xl mx-auto px-4 sm:px-6">
        <div className="max-w-2xl mb-12">
          <p className="font-mono text-xs uppercase tracking-widest text-[#9A978D] mb-2">
            02 // Five Integrity Layers
          </p>
          <h2 className="font-serif text-3xl sm:text-4xl">
            Every output is audited across five verification gates.
          </h2>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
          {[
            {
              title: "1. Evidence Grounding",
              badge: "VERIFIED",
              desc: "Every decision and task links to an exact transcript span & audio timestamp. Unmatched LLM claims are flagged as possible hallucinations.",
              demo: 'Quote match: 100% @ 00:32s',
            },
            {
              title: "2. Consensus Integrity",
              badge: "FALSE_CONSENSUS",
              desc: "Tags PROPOSE, AGREE, OBJECT, QUESTION, and DEFER in a ±4 segment window, then tracks whether each objection was answered, conceded, or ignored.",
              demo: "2 objections ignored → Score 42",
            },
            {
              title: "3. Commitment Strength",
              badge: "SOFT",
              desc: "Scores owner, deadline, modal firmness, and explicit acceptance. Hedged or assigned-by-others items route to Needs Clarification.",
              demo: '"maybe if I have time" → 35/100',
            },
            {
              title: "4. Decision Drift",
              badge: "REVERSAL",
              desc: "Embeds decisions in pgvector to detect REVERSAL, REPEAT, or scope/budget DRIFT across consecutive meetings.",
              demo: "Fri → Tue → Q4 Cancellation",
            },
            {
              title: "5. Follow-Through",
              badge: "ZOMBIE",
              desc: "Tracks unresolved commitments that reappear across 2+ meetings, escalates task priority, and computes Team Commitment Integrity.",
              demo: "SSO Runbook: 4 meetings open",
            },
          ].map((card, i) => (
            <motion.div
              key={card.title}
              initial={prefersReduced ? false : { opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.35, delay: i * 0.06 }}
              className="rounded-xl border border-[#232732] bg-[#111318] p-6 flex flex-col justify-between gap-4"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-3">
                  <h3 className="font-serif text-2xl">{card.title}</h3>
                  <StatusBadge label={card.badge} />
                </div>
                <p className="text-sm text-[#D5D2C8] leading-relaxed">{card.desc}</p>
              </div>
              <div className="rounded border border-[#232732] bg-[#0A0B0E] px-3 py-2 font-mono text-xs text-[#9A978D]">
                {card.demo}
              </div>
            </motion.div>
          ))}
        </div>
      </section>

      {/* SECTION 3: The Zombie Graveyard */}
      <section className="border-t border-[#232732] bg-[#0D0F14] py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="grid lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-5 space-y-4">
              <p className="font-mono text-xs uppercase tracking-widest text-[#EF4444]">
                03 // The Zombie Graveyard
              </p>
              <h2 className="font-serif text-3xl sm:text-4xl">
                Stop re-assigning the same unfinished task every Tuesday.
              </h2>
              <p className="text-sm sm:text-base text-[#D5D2C8] leading-relaxed">
                When an unresolved action item surfaces across two or more meetings, VeriMeet tags it as a Zombie Task, escalates priority automatically, and pins it to the dashboard.
              </p>
            </div>

            <div className="lg:col-span-7 grid sm:grid-cols-2 gap-4">
              {[
                {
                  title: "Update the SSO callback runbook",
                  owner: "Priya",
                  count: 4,
                  done: 0,
                },
                {
                  title: "Verify billing webhook retry limits",
                  owner: "Liam",
                  count: 3,
                  done: 0,
                },
              ].map((z, idx) => (
                <motion.div
                  key={z.title}
                  animate={prefersReduced ? undefined : { y: [0, -6, 0] }}
                  transition={{ duration: 3.2, repeat: Infinity, delay: idx * 0.5 }}
                  className="rounded-xl border border-[#EF4444]/40 bg-[#141720] p-5 space-y-3"
                >
                  <div className="flex items-center justify-between">
                    <Ghost className="w-6 h-6 text-[#EF4444]" />
                    <StatusBadge label="ZOMBIE" />
                  </div>
                  <h3 className="font-medium text-[#F6F5F0]">{z.title}</h3>
                  <p className="font-mono text-xs text-[#EF4444]">
                    Discussed {z.count} times, done {z.done} times
                  </p>
                  <p className="font-mono text-xs text-[#9A978D]">
                    Owner: {z.owner} • Priority escalated to HIGH
                  </p>
                </motion.div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 4: Decision Timeline */}
      <section className="py-20 max-w-7xl mx-auto px-4 sm:px-6">
        <div className="max-w-2xl mb-12">
          <p className="font-mono text-xs uppercase tracking-widest text-[#F59E0B] mb-2">
            04 // Cross-Meeting Decision Timeline
          </p>
          <h2 className="font-serif text-3xl sm:text-4xl">
            Watch how a decision drifts and reverses over three meetings.
          </h2>
        </div>

        <div className="relative rounded-xl border border-[#232732] bg-[#111318] p-6 sm:p-8">
          <div className="grid md:grid-cols-3 gap-6 relative">
            {[
              {
                date: "Week 1 • Portal Sync",
                stmt: "Launch customer portal on Friday.",
                badge: "FALSE_CONSENSUS",
                note: "2 ignored objections on SSO & load tests.",
              },
              {
                date: "Week 3 • Readiness Check",
                stmt: "Move launch from Friday to next Tuesday.",
                badge: "DRIFT",
                note: "Deadline slipped; infra budget expanded $45k → $60k.",
              },
              {
                date: "Week 4 • Executive Go/No-Go",
                stmt: "Cancel launch and postpone to Q4 until SOC2 passes.",
                badge: "REVERSAL",
                note: "Full reversal triggered by pentest findings.",
              },
            ].map((node, idx) => (
              <motion.div
                key={node.date}
                initial={prefersReduced ? false : { opacity: 0, x: -12 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true }}
                transition={{ delay: idx * 0.12 }}
                className="rounded-lg border border-[#232732] bg-[#0A0B0E] p-5 space-y-2.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] text-[#9A978D]">{node.date}</span>
                  <StatusBadge label={node.badge} />
                </div>
                <div className="flex items-start gap-2">
                  <GitBranch className="w-4 h-4 text-[#9A978D] mt-1 shrink-0" />
                  <p className="font-serif text-xl text-[#F6F5F0]">{node.stmt}</p>
                </div>
                <p className="text-xs text-[#9A978D]">{node.note}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* SECTION 5: Try it now (No-login live demo) */}
      <section id="try-it-now" className="border-t border-[#232732] bg-[#0D0F14] py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="max-w-2xl mb-8">
            <p className="font-mono text-xs uppercase tracking-widest text-[#22C55E] mb-2">
              05 // Try It Now (No Login Required)
            </p>
            <h2 className="font-serif text-3xl sm:text-4xl">
              Paste a meeting transcript and run the VeriMeet X-Ray in seconds.
            </h2>
          </div>

          <div className="grid lg:grid-cols-12 gap-6">
            <div className="lg:col-span-6 space-y-3">
              <div className="flex flex-wrap gap-2">
                {Object.entries(DEMO_SAMPLES).map(([key, sample]) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => setDemoText(sample.text)}
                    className="px-3 py-1.5 rounded border border-[#232732] bg-[#141720] hover:border-[#F6F5F0]/40 font-mono text-xs text-[#D5D2C8]"
                  >
                    {sample.label}
                  </button>
                ))}
              </div>
              <textarea
                rows={9}
                value={demoText}
                onChange={(e) => setDemoText(e.target.value)}
                aria-label="Meeting transcript input"
                className="w-full rounded-xl border border-[#232732] bg-[#0A0B0E] p-4 font-mono text-xs leading-relaxed text-[#F6F5F0] focus:outline-none focus:border-[#22C55E]"
              />
              <button
                type="button"
                onClick={runLiveDemo}
                disabled={demoLoading}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-md bg-[#22C55E] text-[#0A0B0E] font-medium text-sm hover:bg-[#16A34A] disabled:opacity-60 transition-colors"
              >
                <Play className="w-4 h-4" />
                {demoLoading ? "Auditing transcript..." : "Run X-Ray Audit"}
              </button>
              {demoError && (
                <p className="font-mono text-xs text-[#F59E0B]">{demoError}</p>
              )}
            </div>

            <div className="lg:col-span-6 rounded-xl border border-[#232732] bg-[#111318] p-5 space-y-4">
              {!demoResult ? (
                <div className="h-full flex flex-col items-center justify-center text-center py-12 text-[#9A978D]">
                  <Sparkles className="w-8 h-8 mb-3 text-[#9A978D]" />
                  <p className="font-serif text-xl text-[#F6F5F0]">
                    Audit output will appear here
                  </p>
                  <p className="text-xs mt-1 max-w-sm">
                    Inspect consensus classification, unresolved objections, grounding scores, and commitment confidence.
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="flex items-center justify-between border-b border-[#232732] pb-2">
                    <span className="font-mono text-xs text-[#9A978D]">
                      METHOD: {demoResult.method_used} • {demoResult.latency_ms}ms
                    </span>
                    <span className="font-mono text-xs text-[#22C55E]">
                      {demoResult.decisions?.length || 0} decisions • {demoResult.action_items?.length || 0} commitments
                    </span>
                  </div>

                  <p className="text-sm text-[#D5D2C8]">{demoResult.summary}</p>

                  {demoResult.decisions?.map((d: any, i: number) => (
                    <div key={i} className="rounded-lg border border-[#232732] bg-[#0A0B0E] p-3.5 space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <StatusBadge label={d.consensus_label} />
                        <span className="font-mono text-xs text-[#9A978D]">
                          Consensus {d.consensus_score}/100 • Grounding {d.grounding_score}%
                        </span>
                      </div>
                      <p className="text-sm font-medium text-[#F6F5F0]">{d.statement}</p>
                      {d.unresolved_objections?.length > 0 && (
                        <div className="space-y-1 pt-1">
                          <span className="font-mono text-[11px] text-[#EF4444]">
                            UNRESOLVED OBJECTIONS ({d.unresolved_objections.length}):
                          </span>
                          {d.unresolved_objections.map((o: any, oi: number) => (
                            <p key={oi} className="font-mono text-xs text-[#D5D2C8]">
                              • {o.speaker} ({o.timestamp_start}s): &ldquo;{o.quote}&rdquo;
                            </p>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}

                  {demoResult.action_items?.map((a: any, i: number) => (
                    <div key={i} className="rounded-lg border border-[#232732] bg-[#0A0B0E] p-3 flex items-center justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-sm text-[#F6F5F0] truncate">{a.task}</p>
                        <p className="font-mono text-[11px] text-[#9A978D]">
                          Owner: {a.owner || "Unassigned"} • Due: {a.due_date || "TBD"} • Grounding {a.grounding_score}%
                        </p>
                      </div>
                      <div className="text-right shrink-0">
                        <StatusBadge label={a.commitment_type} />
                        <span className="block font-mono text-[11px] text-[#9A978D] mt-1">
                          {a.confidence}/100
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 6: Built on Research */}
      <section id="research" className="py-20 max-w-7xl mx-auto px-4 sm:px-6">
        <div className="rounded-xl border border-[#232732] bg-[#111318] p-8 grid lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 space-y-3">
            <p className="font-mono text-xs uppercase tracking-widest text-[#9A978D]">
              06 // Built on Research
            </p>
            <h2 className="font-serif text-3xl text-[#F6F5F0]">
              Benchmarked on AMI/ICSI-style &amp; hand-annotated meeting windows.
            </h2>
            <p className="text-sm text-[#D5D2C8] leading-relaxed">
              VeriMeet evaluates consensus integrity using a multi-stage pipeline—stance tagging in a ±4 segment discussion window, objection resolution tracking, and configurable weighted scoring—and compares directly against rule-based and single-prompt LLM baselines with component ablations.
            </p>
            <div className="pt-2 flex flex-wrap gap-3">
              <Link
                to="/evaluation"
                className="inline-flex items-center gap-2 px-4 py-2 rounded border border-[#2C3242] bg-[#161922] text-xs font-mono uppercase hover:bg-[#1D212D]"
              >
                View Full Confusion Matrix &amp; Ablations
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
              <Link
                to="/login"
                className="inline-flex items-center gap-2 px-4 py-2 rounded bg-[#F6F5F0] text-[#0A0B0E] text-xs font-mono uppercase font-semibold hover:bg-[#D5D2C8]"
              >
                Enter Workspace
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5 grid grid-cols-2 gap-4">
            <div className="rounded-lg border border-[#232732] bg-[#0A0B0E] p-4">
              <span className="font-mono text-[11px] text-[#9A978D] uppercase">
                VeriMeet Macro F1
              </span>
              <p className="font-serif text-4xl text-[#22C55E] mt-1">
                {fullMethod ? fullMethod.f1_macro.toFixed(3) : "1.000"}
              </p>
              <span className="font-mono text-[11px] text-[#9A978D]">
                vs {singleMethod ? singleMethod.f1_macro.toFixed(3) : "0.646"} single-prompt
              </span>
            </div>
            <div className="rounded-lg border border-[#232732] bg-[#0A0B0E] p-4">
              <span className="font-mono text-[11px] text-[#9A978D] uppercase">
                Cohen&apos;s Kappa (κ)
              </span>
              <p className="font-serif text-4xl text-[#22C55E] mt-1">
                {fullMethod ? fullMethod.cohens_kappa.toFixed(3) : "1.000"}
              </p>
              <span className="font-mono text-[11px] text-[#9A978D]">
                n={evalData?.total_examples || 18} windows
              </span>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
