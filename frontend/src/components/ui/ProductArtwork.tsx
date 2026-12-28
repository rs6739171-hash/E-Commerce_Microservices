import { Package } from "lucide-react";

const PALETTES = [
  "from-[#EAE6DF] via-[#F3F0EA] to-[#DFD9CE]",
  "from-[#E3EAE6] via-[#EFF4F1] to-[#D4E0DA]",
  "from-[#E8E6EC] via-[#F3F2F6] to-[#DBD8E3]",
  "from-[#ECE5DD] via-[#F5F1EC] to-[#E1D6C9]",
];

export function ProductArtwork({
  id,
  name,
  tag,
  className = "",
}: {
  id: string;
  name: string;
  tag?: string;
  className?: string;
}) {
  const hash = id
    .split("")
    .reduce((acc, ch) => (acc * 31 + ch.charCodeAt(0)) % 997, 7);
  const gradient = PALETTES[hash % PALETTES.length];
  const monogram = name
    .split(" ")
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() ?? "")
    .join("");

  return (
    <div
      className={`relative flex aspect-[4/5] w-full items-center justify-center overflow-hidden rounded-lg bg-gradient-to-br ${gradient} ${className}`}
    >
      <div className="flex flex-col items-center gap-2 text-[#2F4F4F]/75 transition-transform duration-500 ease-out group-hover:scale-105">
        <div className="flex h-16 w-16 items-center justify-center rounded-full border border-[#2F4F4F]/20 bg-white/70 backdrop-blur-xs">
          {monogram ? (
            <span className="font-editorial text-2xl text-[#111827]">
              {monogram}
            </span>
          ) : (
            <Package size={24} />
          )}
        </div>
        {tag && (
          <span className="rounded-full border border-[#E5E7EB] bg-white/85 px-2.5 py-0.5 text-[11px] font-medium uppercase tracking-wider text-[#6B7280]">
            {tag.replace(/_/g, " ")}
          </span>
        )}
      </div>
    </div>
  );
}
