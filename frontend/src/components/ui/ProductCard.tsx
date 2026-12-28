import { Plus } from "lucide-react";
import type { Product } from "../../types/api";
import { Badge, statusTone } from "./Badge";
import { Button } from "./Button";
import { ProductArtwork } from "./ProductArtwork";

interface ProductCardProps {
  product: Product;
  onSelect: (product: Product) => void;
  onQuickAdd: (product: Product) => void;
}

export function ProductCard({
  product,
  onSelect,
  onQuickAdd,
}: ProductCardProps) {
  const inStock = product.stock > 0;
  const primaryTag = product.tags[0]?.name;

  return (
    <article className="group flex flex-col rounded-xl border border-[#E5E7EB] bg-white p-3 transition-colors duration-200 hover:border-[#2F4F4F]/40">
      <button
        type="button"
        onClick={() => onSelect(product)}
        className="w-full text-left cursor-pointer focus-visible:outline-none"
      >
        <ProductArtwork
          id={product.id}
          name={product.name}
          tag={primaryTag}
        />
      </button>

      <div className="mt-3 flex flex-1 flex-col justify-between px-1 pb-1">
        <div>
          <div className="flex items-start justify-between gap-2">
            <button
              type="button"
              onClick={() => onSelect(product)}
              className="text-left font-medium text-[#111827] hover:text-[#2F4F4F] cursor-pointer line-clamp-1"
            >
              {product.name}
            </button>
            <Badge tone={statusTone(product.status)}>
              {product.status.replace(/_/g, " ")}
            </Badge>
          </div>
          <p className="mt-1 text-xs text-[#6B7280]">
            By {product.seller.name} •{" "}
            {inStock ? `${product.stock} in stock` : "Out of stock"}
          </p>
        </div>

        <div className="mt-4 flex items-center justify-between gap-2">
          <span className="tabular-nums text-base font-semibold text-[#111827]">
            ${product.price.toFixed(2)}
          </span>
          <Button
            size="sm"
            variant="secondary"
            disabled={!inStock}
            onClick={() => onQuickAdd(product)}
          >
            <Plus size={14} /> Add
          </Button>
        </div>
      </div>
    </article>
  );
}
