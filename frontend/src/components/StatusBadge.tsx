import React from "react";

interface BadgeProps {
  label: string;
  size?: "sm" | "md";
}

const GREEN_LABELS = new Set([
  "EXPLICIT",
  "FIRM",
  "VERIFIED",
  "ANSWERED",
  "DONE",
  "CONFIRMED",
  "FOLLOWED THROUGH",
  "REAL AGREEMENT",
]);
const AMBER_LABELS = new Set([
  "IMPLICIT",
  "SOFT",
  "DRIFT",
  "REPEAT",
  "CONCEDED",
  "NEEDS CLARIFICATION",
  "IN PROGRESS",
  "PENDING",
  "DISCUSSED",
  "OPEN",
  "PARTIALLY FOLLOWED THROUGH",
  "IN DISCUSSION",
  "VAGUE",
]);
const RED_LABELS = new Set([
  "FALSE_CONSENSUS",
  "CONTESTED",
  "ASSIGNED-BY-OTHERS",
  "REVERSAL",
  "ZOMBIE",
  "IGNORED",
  "POSSIBLE HALLUCINATION",
  "BLOCKED",
  "REJECTED",
  "DROPPED",
  "SILENTLY IGNORED",
  "FALSE AGREEMENT",
]);

export const StatusBadge: React.FC<BadgeProps> = ({ label, size = "sm" }) => {
  const upper = label.toUpperCase();
  let classes = "border-white/15 bg-white/5 text-[#D5D2C8]";

  if (GREEN_LABELS.has(upper)) {
    classes = "border-[#22C55E]/40 bg-[#22C55E]/10 text-[#22C55E]";
  } else if (AMBER_LABELS.has(upper)) {
    classes = "border-[#F59E0B]/40 bg-[#F59E0B]/10 text-[#F59E0B]";
  } else if (RED_LABELS.has(upper)) {
    classes = "border-[#EF4444]/40 bg-[#EF4444]/10 text-[#EF4444]";
  }

  const padding = size === "md" ? "px-2.5 py-1 text-xs" : "px-2 py-0.5 text-[11px]";

  return (
    <span
      className={`inline-flex items-center gap-1 rounded border font-mono font-medium tracking-wide uppercase ${padding} ${classes}`}
    >
      {label.replace(/_/g, " ")}
    </span>
  );
};
