import { useEffect, useState } from "react";
import { ChevronDown, ExternalLink, LogOut, PackageSearch } from "lucide-react";
import { toast } from "sonner";
import { API_BASE_URL, WS_BASE_URL, api } from "../api/client";
import type {
  Customer,
  OrderRecord,
  Product,
  ProductEvent,
  ProductStatus,
} from "../types/api";
import { CustomerAuthCard } from "./CustomerAuthCard";
import { Badge, statusTone } from "./ui/Badge";
import { Button } from "./ui/Button";
import { Skeleton } from "./ui/Skeleton";

interface Props {
  customerToken: string | null;
  onCustomerTokenChange: (token: string | null) => void;
  orders: OrderRecord[];
  loadingOrders: boolean;
  onNotify: (type: "success" | "error", msg: string) => void;
  onBrowseCatalog: () => void;
}

export function OrdersAndTrackView({
  customerToken,
  onCustomerTokenChange,
  orders,
  loadingOrders,
  onNotify,
  onBrowseCatalog,
}: Props) {
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [expandedId, setExpandedId] = useState<string | null>(
    orders[0]?.id ?? null
  );
  const [productId, setProductId] = useState("");
  const [tracked, setTracked] = useState<Product | null>(null);
  const [loading, setLoading] = useState(false);
  const [wsLive, setWsLive] = useState(false);

  useEffect(() => {
    if (!customerToken) {
      setCustomer(null);
      return;
    }
    api
      .customerDashboard(customerToken)
      .then(setCustomer)
      .catch(() => onCustomerTokenChange(null));
  }, [customerToken, onCustomerTokenChange]);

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

  async function trackProductById(id: string) {
    const trimmed = id.trim();
    if (!trimmed) return;
    setProductId(trimmed);
    setLoading(true);
    try {
      const p = await api.getProduct(trimmed);
      setTracked(p);
    } catch (err) {
      setTracked(null);
      toast.error(err instanceof Error ? err.message : "Product not found");
    } finally {
      setLoading(false);
    }
  }

  async function handleLogout() {
    if (!customerToken) return;
    try {
      await api.customerLogout(customerToken);
    } finally {
      onCustomerTokenChange(null);
      onNotify("success", "Signed out");
    }
  }

  return (
    <div className="grid gap-8 lg:grid-cols-12">
      <section className="space-y-4 lg:col-span-7">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h1 className="font-editorial text-4xl text-[#111827]">
              Order History
            </h1>
            <p className="mt-1 text-sm text-[#6B7280]">
              Orders are persisted in PostgreSQL and scoped to your Customer
              account.
            </p>
          </div>
          {customer && (
            <div className="flex items-center gap-3 text-xs text-[#6B7280]">
              <span>
                Signed in as{" "}
                <strong className="text-[#111827]">{customer.email}</strong>
              </span>
              <Button variant="secondary" size="sm" onClick={() => void handleLogout()}>
                <LogOut size={13} /> Sign Out
              </Button>
            </div>
          )}
        </div>

        {!customerToken ? (
          <CustomerAuthCard
            onAuthenticated={onCustomerTokenChange}
            onNotify={onNotify}
          />
        ) : loadingOrders ? (
          <div className="space-y-3">
            <Skeleton className="h-20 w-full" />
            <Skeleton className="h-20 w-full" />
          </div>
        ) : orders.length === 0 ? (
          <div className="rounded-xl border border-[#E5E7EB] bg-white p-10 text-center">
            <h2 className="font-editorial text-2xl text-[#111827]">
              No orders yet
            </h2>
            <p className="mt-1 text-sm text-[#6B7280]">
              Once you place an order at checkout, it will appear here with
              live tracking and refund support.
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
              const statusLabel = order.refunded
                ? "Refunded"
                : order.status || (order.delivered ? "Delivered" : "Processing");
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
                        <Badge tone={statusTone(statusLabel)}>
                          {statusLabel}
                        </Badge>
                      </div>
                      <p className="mt-1 text-xs text-[#6B7280]">
                        {order.created_at
                          ? new Date(order.created_at).toLocaleString()
                          : "Recorded order"}{" "}
                        • Qty {order.quantity}
                      </p>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="tabular-nums text-sm font-semibold text-[#111827]">
                        ${Number(order.amount ?? 0).toFixed(2)}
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
                    <div className="space-y-2 border-t border-[#E5E7EB] bg-[#FAF9F6] px-5 py-4 text-xs text-[#6B7280]">
                      {order.shipping_address && (
                        <div>
                          Ship to: {order.shipping_address}
                          {order.destination_zip
                            ? `, ${order.destination_zip}`
                            : ""}
                        </div>
                      )}
                      {order.product_id && (
                        <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                          <span className="font-mono">
                            Product: {order.product_id}
                          </span>
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() =>
                              void trackProductById(order.product_id!)
                            }
                          >
                            Track Shipment
                          </Button>
                        </div>
                      )}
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

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void trackProductById(productId);
          }}
          className="mt-4 flex gap-2"
        >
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
