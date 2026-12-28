import { useEffect, useState } from "react";
import { ArrowRight, Search } from "lucide-react";
import { toast } from "sonner";
import { api } from "../api/client";
import type { Product } from "../types/api";
import { Badge, statusTone } from "./ui/Badge";
import { Modal } from "./ui/Modal";

interface Props {
  open: boolean;
  onClose: () => void;
  products: Product[];
  onSelectProduct: (product: Product) => void;
}

const UUID_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function CommandSearchModal({
  open,
  onClose,
  products,
  onSelectProduct,
}: Props) {
  const [query, setQuery] = useState("");
  const [lookingUp, setLookingUp] = useState(false);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (open) onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  const trimmed = query.trim().toLowerCase();
  const matches = products
    .filter(
      (p) =>
        !trimmed ||
        p.name.toLowerCase().includes(trimmed) ||
        p.seller.name.toLowerCase().includes(trimmed) ||
        p.id.toLowerCase().includes(trimmed) ||
        p.tags.some((t) => t.name.toLowerCase().includes(trimmed))
    )
    .slice(0, 6);

  async function handleUuidLookup() {
    const raw = query.trim();
    if (!UUID_RE.test(raw)) return;
    setLookingUp(true);
    try {
      const p = await api.getProduct(raw);
      onSelectProduct(p);
      onClose();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Product not found");
    } finally {
      setLookingUp(false);
    }
  }

  return (
    <Modal open={open} onClose={onClose} maxWidthClass="max-w-xl">
      <div className="flex items-center gap-3 border-b border-[#E5E7EB] pb-3">
        <Search size={18} className="text-[#6B7280]" />
        <input
          autoFocus
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search products, sellers, tags, or paste a product UUID..."
          className="w-full bg-transparent text-sm text-[#111827] placeholder:text-[#6B7280] focus:outline-none"
        />
      </div>

      <div className="mt-4 space-y-2">
        {UUID_RE.test(query.trim()) && (
          <button
            type="button"
            disabled={lookingUp}
            onClick={handleUuidLookup}
            className="flex w-full items-center justify-between rounded-xl border border-[#2F4F4F]/30 bg-[#FAF9F6] px-4 py-3 text-left text-sm hover:bg-[#2F4F4F]/5 cursor-pointer"
          >
            <span>
              {lookingUp ? "Fetching product..." : `Lookup UUID: ${query.trim()}`}
            </span>
            <ArrowRight size={16} className="text-[#2F4F4F]" />
          </button>
        )}

        {matches.length === 0 ? (
          <p className="py-6 text-center text-sm text-[#6B7280]">
            No matching products found in the loaded catalog.
          </p>
        ) : (
          matches.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => {
                onSelectProduct(p);
                onClose();
              }}
              className="flex w-full items-center justify-between rounded-xl border border-transparent px-3.5 py-2.5 text-left hover:border-[#E5E7EB] hover:bg-[#FAF9F6] cursor-pointer"
            >
              <div>
                <div className="text-sm font-medium text-[#111827]">
                  {p.name}
                </div>
                <div className="text-xs text-[#6B7280]">
                  {p.seller.name} • Zip {p.destination}
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Badge tone={statusTone(p.status)}>
                  {p.status.replace(/_/g, " ")}
                </Badge>
                <span className="tabular-nums text-sm font-semibold text-[#111827]">
                  ${p.price.toFixed(2)}
                </span>
              </div>
            </button>
          ))
        )}
      </div>
    </Modal>
  );
}
