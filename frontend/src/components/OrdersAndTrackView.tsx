import { useEffect, useState } from "react";
import { ChevronDown, ExternalLink, PackageSearch } from "lucide-react";
import { toast } from "sonner";
import { API_BASE_URL, WS_BASE_URL, api } from "../api/client";
import type { Product, ProductEvent, ProductStatus } from "../types/api";
import type { LocalOrder } from "../types/store";
import { Badge, statusTone } from "./ui/Badge";
import { Button } from "./ui/Button";
import { Skeleton } from "./ui/Skeleton";

interface Props {
  orders: LocalOrder[];
  onBrowseCatalog: () => void;
}

export function OrdersAndTrackView({ orders, onBrowseCatalog }: Props) {
  const [expandedId, setExpandedId] = useState<string | null>(
    orders[0]?.id ?? null
  );
  const [productId, setProductId] = useState("");
  const [tracked, setTracked] = useState<Product | null>(null);
  const [loading, setLoading] = useState(false);
  const [wsLive, setWsLive] = useState(false);

  useEffect(() => {
    if (!tracked?.id) {
      setWsLive(false);
      return;
    }
    const ws = new WebSocket(
      `${WS_BASE_URL}/ws/products/${encodeURIComponent(tracked.id)}`
    );
    ws.onopen = () => setWsLive(true);
    ws.onclose = () => setWsLive(false);
    ws.onmessage = (msg) => {
      try {
        const data = JSON.parse(msg.data) as {
          type?: string;
          status?: ProductStatus;
          event?: ProductEvent;
        };
        if (data.type === "product_event" && data.event && data.status) {
          const ev = data.event;
          const st = data.status;
          setTracked((prev) =>
            prev
              ? {
                  ...prev,
                  status: st,
                  timeline: prev.timeline.some((t) => t.id === ev.id)
                    ? prev.timeline
                    : [...prev.timeline, ev],
                }
              : prev
          );
          toast.success(`Live shipment update: ${st.replace(/_/g, " ")}`);
        }
      } catch {
        // ignore non-JSON frames
      }
    };
    return () => ws.close();
  }, [tracked?.id]);

  async function handleTrack(e: React.FormEvent) {
    e.preventDefault();
    const id = productId.trim();
    if (!id) return;
    setLoading(true);
    try {
      const p = await api.getProduct(id);
      setTracked(p);
    } catch (err) {
      setTracked(null);
      toast.error(err instanceof Error ? err.message : "Product not found");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-8 lg:grid-cols-12">
      <section className="space-y-4 lg:col-span-7">
        <div>
          <h1 className="font-editorial text-4xl text-[#111827]">
            Order History
          </h1>
          <p className="mt-1 text-sm text-[#6B7280]">
            Review past orders and expand item breakdowns.
          </p>
        </div>

        {orders.length === 0 ? (
          <div className="rounded-xl border border-[#E5E7EB] bg-white p-10 text-center">
            <h2 className="font-editorial text-2xl text-[#111827]">
              No orders yet
            </h2>
            <p className="mt-1 text-sm text-[#6B7280]">
              Once you place an order at checkout, it will appear here with
              live status tracking.
            </p>
            <Button
              variant="secondary"
              className="mt-5"
              onClick={onBrowseCatalog}
            >
              Explore Collection
            </Button>
          </div>
        ) : (
          <div className="space-y-3">
            {orders.map((order) => {
              const open = expandedId === order.id;
              return (
                <div
                  key={order.id}
                  className="rounded-xl border border-[#E5E7EB] bg-white"
                >
                  <button
                    type="button"
                    onClick={() => setExpandedId(open ? null : order.id)}
                    className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left cursor-pointer"
                  >
                    <div>
                      <div className="flex items-center gap-2.5">
                        <span className="font-mono text-sm font-semibold text-[#111827]">
                          {order.id}
                        </span>
                        <Badge tone={statusTone(order.status)}>
                          {order.status}
                        </Badge>
                      </div>
                      <p className="mt-1 text-xs text-[#6B7280]">
                        {new Date(order.createdAt).toLocaleString()} •{" "}
                        {order.items.reduce((s, i) => s + i.quantity, 0)} items
                      </p>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="tabular-nums text-sm font-semibold text-[#111827]">
                        ${order.total.toFixed(2)}
                      </span>
                      <ChevronDown
                        size={16}
                        className={`text-[#6B7280] transition-transform ${
                          open ? "rotate-180" : ""
                        }`}
                      />
                    </div>
                  </button>

                  {open && (
                    <div className="border-t border-[#E5E7EB] bg-[#FAF9F6] px-5 py-4 text-sm">
                      <div className="mb-3 text-xs text-[#6B7280]">
                        Ship to: {order.customerName} ({order.shippingAddress},{" "}
                        {order.zipCode})
                      </div>
                      <div className="space-y-2">
                        {order.items.map(({ product, quantity }) => (
                          <div
                            key={product.id}
                            className="flex items-center justify-between text-xs"
                          >
                            <span className="text-[#111827]">
                              {product.name} × {quantity}
                            </span>
                            <span className="tabular-nums font-medium text-[#111827]">
                              ${(product.price * quantity).toFixed(2)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>

      <section className="h-fit rounded-xl border border-[#E5E7EB] bg-white p-6 lg:col-span-5">
        <div className="flex items-center justify-between gap-2">
          <h2 className="font-editorial text-2xl text-[#111827]">
            Live Shipment Tracker
          </h2>
          {wsLive && <Badge tone="emerald">Live WS</Badge>}
        </div>
        <p className="mt-1 text-xs text-[#6B7280]">
          Enter any Product UUID from your backend to stream real-time
          milestones.
        </p>

        <form onSubmit={handleTrack} className="mt-4 flex gap-2">
          <input
            required
            value={productId}
            onChange={(e) => setProductId(e.target.value)}
            placeholder="Paste product UUID..."
            className="flex-1 rounded-full border border-[#E5E7EB] bg-[#FAF9F6] px-4 py-2 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
          />
          <Button type="submit" disabled={loading}>
            <PackageSearch size={15} /> {loading ? "..." : "Track"}
          </Button>
        </form>

        {loading && (
          <div className="mt-5 space-y-3">
            <Skeleton className="h-5 w-1/2" />
            <Skeleton className="h-16 w-full" />
          </div>
        )}

        {tracked && !loading && (
          <div className="mt-6">
            <div className="flex items-center justify-between gap-2">
              <strong className="text-sm text-[#111827]">{tracked.name}</strong>
              <Badge tone={statusTone(tracked.status)}>
                {tracked.status.replace(/_/g, " ")}
              </Badge>
            </div>
            <p className="mt-1 tabular-nums text-xs text-[#6B7280]">
              ${tracked.price.toFixed(2)} • Destination Zip{" "}
              {tracked.destination}
            </p>

            <div className="mt-4 space-y-3 border-l-2 border-[#E5E7EB] pl-4">
              {tracked.timeline.map((ev) => (
                <div key={ev.id} className="relative text-xs">
                  <span className="absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full bg-[#2F4F4F]" />
                  <div className="font-semibold text-[#111827]">
                    {ev.status.replace(/_/g, " ").toUpperCase()} — Zip{" "}
                    {ev.location}
                  </div>
                  <div className="text-[#6B7280]">
                    {ev.description || "Status updated"} •{" "}
                    {new Date(ev.created_at).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>

            <a
              href={`${API_BASE_URL}/track?id=${encodeURIComponent(
                tracked.id
              )}`}
              target="_blank"
              rel="noreferrer"
              className="mt-4 inline-flex items-center gap-1 text-xs font-medium text-[#2F4F4F] hover:underline"
            >
              Open HTML tracking page <ExternalLink size={12} />
            </a>
          </div>
        )}
      </section>
    </div>
  );
}
