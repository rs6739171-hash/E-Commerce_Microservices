import { useState } from "react";
import { Lock } from "lucide-react";
import { toast } from "sonner";
import { api } from "../api/client";
import type { OrderRecord } from "../types/api";
import type { CartItem } from "../types/store";
import { CustomerAuthCard } from "./CustomerAuthCard";
import { Button } from "./ui/Button";
import { ProductArtwork } from "./ui/ProductArtwork";

interface CheckoutViewProps {
  items: CartItem[];
  customerToken: string | null;
  onCustomerTokenChange: (token: string | null) => void;
  onNotify: (type: "success" | "error", msg: string) => void;
  onCompleteOrder: (orders: OrderRecord[]) => void;
  onBackToCatalog: () => void;
}

export function CheckoutView({
  items,
  customerToken,
  onCustomerTokenChange,
  onNotify,
  onCompleteOrder,
  onBackToCatalog,
}: CheckoutViewProps) {
  const [address, setAddress] = useState("");
  const [zipCode, setZipCode] = useState("");
  const [cardLast4, setCardLast4] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const subtotal = items.reduce(
    (sum, i) => sum + i.product.price * i.quantity,
    0
  );
  const shipping = subtotal >= 150 || subtotal === 0 ? 0 : 12;
  const total = subtotal + shipping;

  if (items.length === 0) {
    return (
      <div className="mx-auto max-w-xl rounded-xl border border-[#E5E7EB] bg-white p-10 text-center">
        <h1 className="font-editorial text-4xl text-[#111827]">
          Your bag is empty
        </h1>
        <p className="mt-2 text-sm text-[#6B7280]">
          Add items from the collection before proceeding to checkout.
        </p>
        <Button className="mt-6" onClick={onBackToCatalog}>
          Return to Catalog
        </Button>
      </div>
    );
  }

  if (!customerToken) {
    return (
      <div className="mx-auto max-w-md space-y-4">
        <div className="text-center">
          <h1 className="font-editorial text-4xl text-[#111827]">Checkout</h1>
          <p className="mt-1 text-sm text-[#6B7280]">
            Sign in with your Customer account to create real, refundable orders
            stored in PostgreSQL.
          </p>
        </div>
        <CustomerAuthCard
          title="Sign in to complete order"
          onAuthenticated={onCustomerTokenChange}
          onNotify={onNotify}
        />
      </div>
    );
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!customerToken) return;
    setSubmitting(true);
    try {
      const res = await api.customerCheckout(customerToken, {
        items: items.map((i) => ({
          product_id: i.product.id,
          quantity: i.quantity,
        })),
        shipping_address: address.trim(),
        zip_code: Number(zipCode),
      });
      onCompleteOrder(res.orders);
      toast.success(
        `Confirmed ${res.orders.map((o) => o.id).join(", ")} in database`
      );
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Checkout failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl">
      <div className="mb-8">
        <h1 className="font-editorial text-4xl text-[#111827]">Checkout</h1>
        <p className="mt-1 text-sm text-[#6B7280]">
          Orders decrement inventory and persist directly to PostgreSQL linked
          to your Customer account.
        </p>
      </div>

      <div className="grid gap-8 lg:grid-cols-12">
        <form
          onSubmit={handleSubmit}
          className="space-y-6 rounded-xl border border-[#E5E7EB] bg-white p-6 lg:col-span-7"
        >
          <div>
            <h2 className="font-editorial text-2xl text-[#111827]">
              Shipping Details
            </h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <label className="text-xs font-medium text-[#6B7280] sm:col-span-2">
                Street Address
                <input
                  required
                  minLength={3}
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="123 Editorial Way, Suite 4B"
                  className="mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
                />
              </label>
              <label className="text-xs font-medium text-[#6B7280]">
                Postal / Zip Code
                <input
                  required
                  type="number"
                  min={1}
                  value={zipCode}
                  onChange={(e) => setZipCode(e.target.value)}
                  placeholder="11001"
                  className="mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm tabular-nums text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
                />
              </label>
            </div>
          </div>

          <div className="border-t border-[#E5E7EB] pt-6">
            <h2 className="font-editorial text-2xl text-[#111827]">
              Payment (Mock Demo Adapter)
            </h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <label className="text-xs font-medium text-[#6B7280] sm:col-span-2">
                Demo Card Number (last 4 digits)
                <input
                  required
                  maxLength={4}
                  pattern="[0-9]{4}"
                  value={cardLast4}
                  onChange={(e) =>
                    setCardLast4(e.target.value.replace(/\D/g, ""))
                  }
                  placeholder="4242"
                  className="mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm tabular-nums text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
                />
              </label>
            </div>
            <p className="mt-2 flex items-center gap-1.5 text-xs text-[#6B7280]">
              <Lock size={12} /> Demo checkout — no real card is charged.
            </p>
          </div>

          <Button
            type="submit"
            size="lg"
            className="w-full"
            disabled={submitting}
          >
            {submitting
              ? "Confirming Order..."
              : `Place Order • $${total.toFixed(2)}`}
          </Button>
        </form>

        <aside className="rounded-xl border border-[#E5E7EB] bg-white p-6 lg:col-span-5 lg:sticky lg:top-24 lg:self-start">
          <h2 className="font-editorial text-2xl text-[#111827]">
            Order Summary
          </h2>
          <div className="mt-4 divide-y divide-[#E5E7EB]">
            {items.map((item) => (
              <div key={item.product.id} className="flex gap-3 py-3">
                <div className="h-16 w-14 shrink-0 overflow-hidden rounded-lg border border-[#E5E7EB]">
                  <ProductArtwork
                    id={item.product.id}
                    name={item.product.name}
                    tag={item.product.tags[0]?.name}
                  />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-[#111827]">
                    {item.product.name}
                  </p>
                  <p className="text-xs text-[#6B7280] tabular-nums">
                    Qty {item.quantity} × ${item.product.price.toFixed(2)}
                  </p>
                </div>
                <span className="tabular-nums text-sm font-medium text-[#111827]">
                  ${(item.product.price * item.quantity).toFixed(2)}
                </span>
              </div>
            ))}
          </div>

          <div className="mt-4 space-y-2 border-t border-[#E5E7EB] pt-4 text-sm">
            <div className="flex justify-between text-[#6B7280]">
              <span>Subtotal</span>
              <span className="tabular-nums">${subtotal.toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-[#6B7280]">
              <span>Shipping</span>
              <span className="tabular-nums">
                {shipping === 0 ? "Free" : `$${shipping.toFixed(2)}`}
              </span>
            </div>
            <div className="flex justify-between border-t border-[#E5E7EB] pt-2 text-base font-semibold text-[#111827]">
              <span>Total</span>
              <span className="tabular-nums">${total.toFixed(2)}</span>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
