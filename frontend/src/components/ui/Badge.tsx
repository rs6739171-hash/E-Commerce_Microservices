import type { ReactNode } from "react";

type Tone = "neutral" | "forest" | "amber" | "emerald" | "red";

const toneClasses: Record<Tone, string> = {
  neutral: "bg-[#FAF9F6] text-[#111827] border-[#E5E7EB]",
  forest: "bg-[#2F4F4F]/10 text-[#2F4F4F] border-[#2F4F4F]/25",
  amber: "bg-amber-50 text-amber-800 border-amber-200",
  emerald: "bg-emerald-50 text-emerald-800 border-emerald-200",
  red: "bg-red-50 text-red-700 border-red-200",
};

export function statusTone(status: string): Tone {
  switch (status.toLowerCase()) {
    case "delivered":
    case "paid":
      return "emerald";
    case "in_transit":
    case "out_for_delivery":
    case "shipped":
    case "pending":
      return "amber";
    case "returned":
    case "cancelled":
      return "red";
    default:
      return "forest";
  }
}

export function Badge({
  tone = "neutral",
  children,
  className = "",
}: {
  tone?: Tone;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${toneClasses[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
