import { Minus, Plus, ShoppingBag, Trash2 } from "lucide-react";
import type { CartItem } from "../types/store";
import { Button } from "./ui/Button";
import { Drawer } from "./ui/Drawer";
import { ProductArtwork } from "./ui/ProductArtwork";

const FREE_SHIPPING_THRESHOLD = 150;

interface CartDrawerProps {
  open: boolean;
  onClose: () => void;
  items: CartItem[];
  onUpdateQty: (productId: string, delta: number) => void;
  onRemove: (productId: string) => void;
  onCheckout: () => void;
  onBrowse: () => void;
}

export function CartDrawer({
  open,
  onClose,
  items,
  onUpdateQty,
  onRemove,
  onCheckout,
  onBrowse,
}: CartDrawerProps) {
  const subtotal = items.reduce(
    (sum, item) => sum + item.product.price * item.quantity,
    0
  );
  const remaining = Math.max(0, FREE_SHIPPING_THRESHOLD - subtotal);
  const progressPct = Math.min(
    100,
    (subtotal / FREE_SHIPPING_THRESHOLD) * 100
  );

  return (
    <Drawer
      open={open}
      onClose={onClose}
      title="Your Bag"
      footer={
        items.length > 0 ? (
          <div className="space-y-3">
            <div className="flex items-center justify-between text-sm">
              <span className="text-[#6B7280]">Subtotal</span>
              <span className="tabular-nums text-lg font-semibold text-[#111827]">
                ${subtotal.toFixed(2)}
              </span>
            </div>
            <p className="text-xs text-[#6B7280]">
              Taxes and delivery routing calculated at checkout.
            </p>
            <Button
              size="lg"
              className="w-full"
              onClick={() => {
                onClose();
                onCheckout();
              }}
            >
              Proceed to Checkout
            </Button>
          </div>
        ) : undefined
      }
    >
      <div className="mb-5 rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] p-3.5">
        <div className="flex items-center justify-between text-xs font-medium text-[#111827]">
          <span>
            {remaining === 0
              ? "You unlocked complimentary express shipping"
              : `Add $${remaining.toFixed(2)} more for free shipping`}
          </span>
          <span className="tabular-nums text-[#6B7280]">
            {Math.round(progressPct)}%
          </span>
        </div>
        <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-[#E5E7EB]">
          <div
            className="h-full rounded-full bg-[#2F4F4F] transition-all duration-300"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </div>

      {items.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-14 text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-full border border-[#E5E7EB] bg-[#FAF9F6] text-[#6B7280]">
            <ShoppingBag size={20} />
          </div>
          <h3 className="mt-4 font-editorial text-2xl text-[#111827]">
            Your bag is empty
          </h3>
          <p className="mt-1 max-w-xs text-sm text-[#6B7280]">
            Explore our curated collection to add items to your bag.
          </p>
          <Button
            variant="secondary"
            className="mt-5"
            onClick={() => {
              onClose();
              onBrowse();
            }}
          >
            Browse Collection
          </Button>
        </div>
      ) : (
        <div className="divide-y divide-[#E5E7EB]">
          {items.map(({ product, quantity }) => (
            <div key={product.id} className="flex gap-4 py-4">
              <div className="w-20 shrink-0">
                <ProductArtwork id={product.id} name={product.name} />
              </div>
              <div className="flex flex-1 flex-col justify-between">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h4 className="text-sm font-medium text-[#111827]">
                      {product.name}
                    </h4>
                    <p className="text-xs text-[#6B7280]">
                      {product.seller.name}
                    </p>
                  </div>
                  <button
                    type="button"
                    aria-label={`Remove ${product.name}`}
                    onClick={() => onRemove(product.id)}
                    className="rounded-full p-1 text-[#6B7280] hover:bg-red-50 hover:text-red-700 cursor-pointer"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>

                <div className="mt-3 flex items-center justify-between">
                  <div className="inline-flex items-center rounded-full border border-[#E5E7EB] bg-[#FAF9F6] px-1.5 py-0.5">
                    <button
                      type="button"
                      aria-label="Decrease quantity"
                      onClick={() => onUpdateQty(product.id, -1)}
                      className="rounded-full p-1 text-[#111827] hover:bg-white cursor-pointer"
                    >
                      <Minus size={12} />
                    </button>
                    <span className="tabular-nums w-6 text-center text-xs font-medium">
                      {quantity}
                    </span>
                    <button
                      type="button"
                      aria-label="Increase quantity"
                      onClick={() => onUpdateQty(product.id, 1)}
                      className="rounded-full p-1 text-[#111827] hover:bg-white cursor-pointer"
                    >
                      <Plus size={12} />
                    </button>
                  </div>

                  <span className="tabular-nums text-sm font-semibold text-[#111827]">
                    ${(product.price * quantity).toFixed(2)}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </Drawer>
  );
}
