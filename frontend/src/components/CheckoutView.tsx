import { useState } from "react";
import { Lock } from "lucide-react";
import { toast } from "sonner";
import type { CartItem, LocalOrder } from "../types/store";
import { Button } from "./ui/Button";
import { ProductArtwork } from "./ui/ProductArtwork";

interface CheckoutViewProps {
  items: CartItem[];
  onCompleteOrder: (order: LocalOrder) => void;
  onBackToCatalog: () => void;
}

export function CheckoutView({
  items,
  onCompleteOrder,
  onBackToCatalog,
}: CheckoutViewProps) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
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

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    const order: LocalOrder = {
      id: `ORD-${Math.random().toString(36).slice(2, 8).toUpperCase()}`,
      createdAt: new Date().toISOString(),
      status: "Paid",
      customerName: name,
      customerEmail: email,
      shippingAddress: address,
      zipCode,
      items,
      subtotal,
      shipping,
      total,
    };
    setTimeout(() => {
      setSubmitting(false);
      onCompleteOrder(order);
      toast.success(`Order ${order.id} confirmed`);
    }, 350);
  }

  return (
    <div className="mx-auto max-w-6xl">
      <div className="mb-8">
        <h1 className="font-editorial text-4xl text-[#111827]">Checkout</h1>
        <p className="mt-1 text-sm text-[#6B7280]">
          Complete your shipping and payment details below.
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
              <label className="text-xs font-medium text-[#6B7280]">
                Full Name
                <input
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Rishabh Shukla"
                  className="mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
                />
              </label>
              <label className="text-xs font-medium text-[#6B7280]">
                Email Address
                <input
                  required
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="buyer@example.com"
                  className="mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
                />
              </label>
              <label className="text-xs font-medium text-[#6B7280] sm:col-span-2">
                Street Address
                <input
                  required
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
                  value={zipCode}
                  onChange={(e) => setZipCode(e.target.value)}
                  placeholder="11001"
                  className="mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
                />
              </label>
            </div>
          </div>

          <div className="border-t border-[#E5E7EB] pt-6">
            <h2 className="font-editorial text-2xl text-[#111827]">Payment</h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <label className="text-xs font-medium text-[#6B7280] sm:col-span-2">
                Card Number (Demo)
                <input
                  required
                  value={cardLast4}
                  onChange={(e) => setCardLast4(e.target.value)}
                  placeholder="4242 •••• •••• 4242"
                  className="mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
                />
              </label>
            </div>
          </div>

          <Button
            type="submit"
            size="lg"
            className="w-full"
            disabled={submitting}
          >
            <Lock size={15} />
            {submitting
              ? "Confirming Order..."
              : `Place Order — $${total.toFixed(2)}`}
          </Button>
        </form>

        <aside className="h-fit rounded-xl border border-[#E5E7EB] bg-white p-6 lg:sticky lg:top-24 lg:col-span-5">
          <h2 className="font-editorial text-2xl text-[#111827]">
            Order Summary
          </h2>
          <div className="mt-4 divide-y divide-[#E5E7EB]">
            {items.map(({ product, quantity }) => (
              <div key={product.id} className="flex items-center gap-3 py-3">
                <div className="w-14 shrink-0">
                  <ProductArtwork id={product.id} name={product.name} />
                </div>
                <div className="flex-1">
                  <div className="text-sm font-medium text-[#111827]">
                    {product.name}
                  </div>
                  <div className="tabular-nums text-xs text-[#6B7280]">
                    Qty {quantity} × ${product.price.toFixed(2)}
                  </div>
                </div>
                <div className="tabular-nums text-sm font-semibold text-[#111827]">
                  ${(product.price * quantity).toFixed(2)}
                </div>
              </div>
            ))}
          </div>

          <div className="mt-4 space-y-2 border-t border-[#E5E7EB] pt-4 text-sm">
            <div className="flex justify-between text-[#6B7280]">
              <span>Subtotal</span>
              <span className="tabular-nums text-[#111827]">
                ${subtotal.toFixed(2)}
              </span>
            </div>
            <div className="flex justify-between text-[#6B7280]">
              <span>Shipping</span>
              <span className="tabular-nums text-[#111827]">
                {shipping === 0 ? "Complimentary" : `$${shipping.toFixed(2)}`}
              </span>
            </div>
            <div className="flex justify-between border-t border-[#E5E7EB] pt-3 text-base font-semibold text-[#111827]">
              <span>Total</span>
              <span className="tabular-nums">${total.toFixed(2)}</span>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
