import { useState } from "react";
import { ExternalLink, Minus, Plus } from "lucide-react";
import { API_BASE_URL } from "../api/client";
import type { Product } from "../types/api";
import { Accordion } from "./ui/Accordion";
import { Badge, statusTone } from "./ui/Badge";
import { Button } from "./ui/Button";
import { Modal } from "./ui/Modal";
import { ProductArtwork } from "./ui/ProductArtwork";

interface Props {
  product: Product | null;
  onClose: () => void;
  onAddToCart: (product: Product, quantity: number) => void;
}

export function ProductDetailModal({ product, onClose, onAddToCart }: Props) {
  const [quantity, setQuantity] = useState(1);

  if (!product) return null;

  const inStock = product.stock > 0;

  return (
    <Modal open={Boolean(product)} onClose={onClose} maxWidthClass="max-w-4xl">
      <div className="grid gap-8 md:grid-cols-2">
        <div className="md:sticky md:top-4 md:self-start">
          <ProductArtwork
            id={product.id}
            name={product.name}
            tag={product.tags[0]?.name}
          />
        </div>

        <div className="flex flex-col">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={inStock ? "emerald" : "red"}>
              {inStock ? `${product.stock} in stock` : "Out of stock"}
            </Badge>
            <Badge tone={statusTone(product.status)}>
              {product.status.replace(/_/g, " ")}
            </Badge>
          </div>

          <h2 className="mt-3 font-editorial text-4xl leading-tight text-[#111827]">
            {product.name}
          </h2>
          <p className="mt-1 text-sm text-[#6B7280]">
            Fulfilled by {product.seller.name}
          </p>

          <div className="mt-5 tabular-nums text-2xl font-semibold text-[#111827]">
            ${product.price.toFixed(2)}
          </div>

          {product.tags.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-1.5">
              {product.tags.map((t) => (
                <Badge key={t.name} tone="neutral">
                  {t.name.replace(/_/g, " ")}
                </Badge>
              ))}
            </div>
          )}

          <div className="mt-6 flex items-center gap-3">
            <div className="inline-flex items-center rounded-full border border-[#E5E7EB] bg-[#FAF9F6] px-2 py-1">
              <button
                type="button"
                aria-label="Decrease quantity"
                onClick={() => setQuantity((q) => Math.max(1, q - 1))}
                className="rounded-full p-1.5 text-[#111827] hover:bg-white cursor-pointer"
              >
                <Minus size={14} />
              </button>
              <span className="tabular-nums w-8 text-center text-sm font-medium">
                {quantity}
              </span>
              <button
                type="button"
                aria-label="Increase quantity"
                onClick={() =>
                  setQuantity((q) => Math.min(Math.max(1, product.stock), q + 1))
                }
                className="rounded-full p-1.5 text-[#111827] hover:bg-white cursor-pointer"
              >
                <Plus size={14} />
              </button>
            </div>

            <Button
              size="lg"
              className="flex-1"
              disabled={!inStock}
              onClick={() => {
                onAddToCart(product, quantity);
                setQuantity(1);
                onClose();
              }}
            >
              Add to Bag — ${(product.price * quantity).toFixed(2)}
            </Button>
          </div>

          <div className="mt-7">
            <Accordion
              items={[
                {
                  id: "desc",
                  title: "Description",
                  content: (
                    <p>
                      Curated catalog item from {product.seller.name}. Dispatched
                      with real-time milestone notifications and verified delivery
                      partner handoff.
                    </p>
                  ),
                },
                {
                  id: "specs",
                  title: "Specifications",
                  content: (
                    <dl className="grid grid-cols-2 gap-y-2 text-xs">
                      <dt className="text-[#6B7280]">Product ID</dt>
                      <dd className="truncate font-mono text-[#111827]">
                        {product.id}
                      </dd>
                      <dt className="text-[#6B7280]">Destination Zip</dt>
                      <dd className="tabular-nums text-[#111827]">
                        {product.destination}
                      </dd>
                      <dt className="text-[#6B7280]">Available Stock</dt>
                      <dd className="tabular-nums text-[#111827]">
                        {product.stock} units
                      </dd>
                    </dl>
                  ),
                },
                {
                  id: "shipping",
                  title: "Shipping & Live Timeline",
                  content: (
                    <div className="space-y-3">
                      <p>
                        Estimated delivery:{" "}
                        <span className="font-medium text-[#111827]">
                          {new Date(product.estimated_delivery).toLocaleDateString()}
                        </span>
                      </p>
                      {product.timeline.slice(-3).map((ev) => (
                        <div
                          key={ev.id}
                          className="rounded-lg border border-[#E5E7EB] bg-[#FAF9F6] px-3 py-2 text-xs"
                        >
                          <div className="font-medium text-[#111827]">
                            {ev.status.replace(/_/g, " ").toUpperCase()} • Zip{" "}
                            {ev.location}
                          </div>
                          <div className="text-[#6B7280]">
                            {ev.description || "Event recorded"}
                          </div>
                        </div>
                      ))}
                      <a
                        href={`${API_BASE_URL}/track?id=${encodeURIComponent(
                          product.id
                        )}`}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-medium text-[#2F4F4F] hover:underline"
                      >
                        Open full tracking page <ExternalLink size={12} />
                      </a>
                    </div>
                  ),
                },
              ]}
            />
          </div>
        </div>
      </div>
    </Modal>
  );
}
