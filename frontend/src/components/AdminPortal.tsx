import { useCallback, useEffect, useState } from "react";
import { LogOut, RefreshCw, ShieldCheck } from "lucide-react";
import { WS_BASE_URL, api } from "../api/client";
import type {
  AdminDashboard,
  DeliveryPartner,
  Product,
  RefundRequest,
  Review,
  Seller,
} from "../types/api";
import { GoogleSignInButton } from "./GoogleSignInButton";
import { Badge, statusTone } from "./ui/Badge";
import { Button } from "./ui/Button";
import { Skeleton } from "./ui/Skeleton";

interface Props {
  token: string | null;
  onTokenChange: (token: string | null) => void;
  onNotify: (type: "success" | "error", msg: string) => void;
  onPendingCountChange?: (count: number) => void;
}

type AdminTab = "products" | "sellers" | "partners" | "reviews" | "refunds";

const inputCls =
  "mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none";

export function AdminPortal({
  token,
  onTokenChange,
  onNotify,
  onPendingCountChange,
}: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  const [tab, setTab] = useState<AdminTab>("products");
  const [dashboard, setDashboard] = useState<AdminDashboard | null>(null);
  const [products, setProducts] = useState<Product[]>([]);
  const [sellers, setSellers] = useState<Seller[]>([]);
  const [partners, setPartners] = useState<DeliveryPartner[]>([]);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [refunds, setRefunds] = useState<RefundRequest[]>([]);
  const [decisionNotes, setDecisionNotes] = useState<Record<string, string>>({});

  const loadAll = useCallback(
    async (activeToken: string) => {
      setBusy(true);
      try {
        const [dash, prods, sell, part, revs, reqs] = await Promise.all([
          api.adminDashboard(activeToken),
          api.adminProducts(activeToken),
          api.adminSellers(activeToken),
          api.adminPartners(activeToken),
          api.adminReviews(activeToken),
          api.adminRefundRequests(activeToken),
        ]);
        setDashboard(dash);
        setProducts(prods);
        setSellers(sell);
        setPartners(part);
        setReviews(revs);
        setRefunds(reqs);
        const pendingCount = reqs.filter((r) => r.decision === "pending").length;
        onPendingCountChange?.(pendingCount);
      } catch (err) {
        onNotify(
          "error",
          err instanceof Error ? err.message : "Failed to load admin data"
        );
        onTokenChange(null);
      } finally {
        setBusy(false);
      }
    },
    [onNotify, onTokenChange, onPendingCountChange]
  );

  useEffect(() => {
    if (!token) {
      setDashboard(null);
      return;
    }
    void loadAll(token);
    const ws = new WebSocket(
      `${WS_BASE_URL}/ws/admin?token=${encodeURIComponent(token)}`
    );
    ws.onmessage = () => {
      void loadAll(token);
    };
    return () => ws.close();
  }, [token, loadAll]);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await api.adminLogin(email, password);
      onTokenChange(res.access_token);
      onNotify("success", "Signed in as Store Admin");
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Admin login failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleDecideRefund(id: string, approved: boolean) {
    if (!token) return;
    try {
      const note = (decisionNotes[id] ?? "").trim();
      const res = await api.adminDecideRefund(token, id, approved, note);
      onNotify(
        "success",
        `Refund for ${res.order_id} ${res.decision} — customer notified`
      );
      void loadAll(token);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Action failed");
    }
  }

  async function handleLogout() {
    if (!token) return;
    try {
      await api.adminLogout(token);
    } finally {
      onTokenChange(null);
      onNotify("success", "Admin logged out");
    }
  }

  if (!token) {
    return (
      <div className="mx-auto max-w-md rounded-xl border border-[#E5E7EB] bg-white p-7">
        <h1 className="flex items-center gap-2 font-editorial text-3xl text-[#111827]">
          <ShieldCheck size={20} className="text-[#2F4F4F]" /> Store Admin
        </h1>
        <p className="mt-1 text-xs text-[#6B7280]">
          Sign in with your configured <code>ADMIN_EMAIL</code> and{" "}
          <code>ADMIN_PASSWORD</code>.
        </p>

        <form onSubmit={handleLogin} className="mt-5 space-y-4">
          <label className="block text-xs font-medium text-[#6B7280]">
            Admin Email
            <input
              type="email"
              className={inputCls}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
          <label className="block text-xs font-medium text-[#6B7280]">
            Admin Password
            <input
              type="password"
              className={inputCls}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>
          <Button type="submit" size="lg" className="w-full" disabled={busy}>
            {busy ? "Signing in..." : "Sign In to Admin Console"}
          </Button>
        </form>

        <GoogleSignInButton
          onCredential={async (cred) => {
            try {
              const res = await api.adminGoogleLogin(cred);
              onTokenChange(res.access_token);
              onNotify("success", "Signed in as Store Admin with Google");
            } catch (err) {
              onNotify(
                "error",
                err instanceof Error ? err.message : "Google login failed"
              );
            }
          }}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 font-editorial text-4xl text-[#111827]">
            <ShieldCheck size={22} className="text-[#2F4F4F]" />{" "}
            {dashboard?.admin_name || "Store Admin"}
          </h1>
          <p className="mt-1 text-xs text-[#6B7280]">
            {dashboard?.admin_email} • Monitor store-wide products, sellers,
            delivery partners, and customer reviews in real time.
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            size="sm"
            disabled={busy}
            onClick={() => token && void loadAll(token)}
          >
            <RefreshCw size={14} /> Refresh
          </Button>
          <Button variant="secondary" size="sm" onClick={handleLogout}>
            <LogOut size={14} /> Logout
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        {[
          { label: "Products", value: dashboard?.total_products ?? 0 },
          { label: "Sellers", value: dashboard?.total_sellers ?? 0 },
          { label: "Partners", value: dashboard?.total_delivery_partners ?? 0 },
          { label: "Reviews", value: dashboard?.total_reviews ?? 0 },
          { label: "Pending Refunds", value: dashboard?.pending_refund_requests ?? 0 },
        ].map((stat) => (
          <div
            key={stat.label}
            className="rounded-xl border border-[#E5E7EB] bg-white p-5"
          >
            <div className="text-xs font-medium uppercase tracking-wider text-[#6B7280]">
              {stat.label}
            </div>
            {busy && !dashboard ? (
              <Skeleton className="mt-2 h-8 w-16" />
            ) : (
              <div className="tabular-nums mt-1.5 text-3xl font-semibold text-[#111827]">
                {stat.value}
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-[#E5E7EB] bg-white p-6">
        <div className="mb-5 inline-flex flex-wrap rounded-full border border-[#E5E7EB] bg-[#FAF9F6] p-1 text-xs">
          {(["products", "sellers", "partners", "reviews", "refunds"] as AdminTab[]).map(
            (t) => {
              const pendingCount = refunds.filter((r) => r.decision === "pending").length;
              return (
                <button
                  key={t}
                  type="button"
                  onClick={() => setTab(t)}
                  className={`inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 font-medium capitalize cursor-pointer ${
                    tab === t ? "bg-[#2F4F4F] text-white" : "text-[#6B7280]"
                  }`}
                >
                  <span>{t}</span>
                  {t === "refunds" && pendingCount > 0 && (
                    <span className="inline-flex h-4 min-w-4 items-center justify-center rounded-full bg-amber-500 px-1 text-[10px] font-bold text-white tabular-nums">
                      {pendingCount}
                    </span>
                  )}
                </button>
              );
            }
          )}
        </div>

        <div className="overflow-x-auto">
          {tab === "products" && (
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                  <th className="py-3 pr-4">Name</th>
                  <th className="py-3 pr-4">Seller</th>
                  <th className="py-3 pr-4">Status</th>
                  <th className="py-3 pr-4">Price</th>
                  <th className="py-3">Zip</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {products.map((p) => (
                  <tr key={p.id}>
                    <td className="py-3 pr-4">
                      <div className="font-medium text-[#111827]">{p.name}</div>
                      <code className="text-xs text-[#6B7280]">{p.id}</code>
                    </td>
                    <td className="py-3 pr-4 text-[#6B7280]">
                      {p.seller.name}
                    </td>
                    <td className="py-3 pr-4">
                      <Badge tone={statusTone(p.status)}>
                        {p.status.replace(/_/g, " ")}
                      </Badge>
                    </td>
                    <td className="tabular-nums py-3 pr-4 font-medium">
                      ${p.price.toFixed(2)}
                    </td>
                    <td className="tabular-nums py-3 text-[#6B7280]">
                      {p.destination}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {tab === "sellers" && (
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                  <th className="py-3 pr-4">Name</th>
                  <th className="py-3 pr-4">Email</th>
                  <th className="py-3 pr-4">Zip</th>
                  <th className="py-3">Address</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {sellers.map((s) => (
                  <tr key={s.email}>
                    <td className="py-3 pr-4 font-medium">{s.name}</td>
                    <td className="py-3 pr-4 text-[#6B7280]">{s.email}</td>
                    <td className="tabular-nums py-3 pr-4">
                      {s.zip_code ?? "—"}
                    </td>
                    <td className="py-3 text-[#6B7280]">{s.address ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {tab === "partners" && (
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                  <th className="py-3 pr-4">Name</th>
                  <th className="py-3 pr-4">Email</th>
                  <th className="py-3 pr-4">Capacity</th>
                  <th className="py-3">Serviceable Zips</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {partners.map((p) => (
                  <tr key={p.id}>
                    <td className="py-3 pr-4 font-medium">{p.name}</td>
                    <td className="py-3 pr-4 text-[#6B7280]">{p.email}</td>
                    <td className="tabular-nums py-3 pr-4">
                      {p.max_handling_capacity}
                    </td>
                    <td className="tabular-nums py-3 text-[#6B7280]">
                      {p.serviceable_zipcode.join(", ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {tab === "reviews" && (
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                  <th className="py-3 pr-4">Product ID</th>
                  <th className="py-3 pr-4">Rating</th>
                  <th className="py-3 pr-4">Comments</th>
                  <th className="py-3">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {reviews.map((r) => (
                  <tr key={r.id}>
                    <td className="py-3 pr-4 font-mono text-xs text-[#6B7280]">
                      {r.product_id}
                    </td>
                    <td className="py-3 pr-4 text-amber-600">
                      {"★".repeat(r.rating)}
                    </td>
                    <td className="py-3 pr-4">{r.comments ?? "—"}</td>
                    <td className="py-3 text-xs text-[#6B7280]">
                      {new Date(r.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {tab === "refunds" && (
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[#E5E7EB] text-xs uppercase text-[#6B7280]">
                  <th className="py-3 pr-4">Order ID</th>
                  <th className="py-3 pr-4">Amount</th>
                  <th className="py-3 pr-4">Decision</th>
                  <th className="py-3 pr-4">Requested</th>
                  <th className="py-3">HITL Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {refunds.map((req) => (
                  <tr key={req.id}>
                    <td className="py-3 pr-4 font-mono text-xs font-semibold text-[#111827]">
                      {req.order_id}
                    </td>
                    <td className="tabular-nums py-3 pr-4 font-medium">
                      ${Number(req.amount).toFixed(2)}
                    </td>
                    <td className="py-3 pr-4">
                      <Badge tone={statusTone(req.decision)}>
                        {req.decision}
                      </Badge>
                    </td>
                    <td className="py-3 pr-4 text-xs text-[#6B7280]">
                      {new Date(req.created_at).toLocaleString()}
                    </td>
                    <td className="py-3">
                      {req.decision === "pending" ? (
                        <div className="space-y-2">
                          <input
                            value={decisionNotes[req.id] ?? ""}
                            onChange={(e) =>
                              setDecisionNotes((prev) => ({
                                ...prev,
                                [req.id]: e.target.value,
                              }))
                            }
                            placeholder="Optional manager note for customer"
                            className="w-full min-w-48 rounded-lg border border-[#E5E7EB] bg-[#FAF9F6] px-2.5 py-1.5 text-xs text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
                          />
                          <div className="flex gap-2">
                            <Button
                              size="sm"
                              onClick={() => void handleDecideRefund(req.id, true)}
                            >
                              Approve
                            </Button>
                            <Button
                              size="sm"
                              variant="danger"
                              onClick={() => void handleDecideRefund(req.id, false)}
                            >
                              Reject
                            </Button>
                          </div>
                        </div>
                      ) : (
                        <div className="text-xs text-[#6B7280]">
                          <div>
                            Decided{" "}
                            {req.decided_at
                              ? new Date(req.decided_at).toLocaleDateString()
                              : ""}
                          </div>
                          {req.manager_note && (
                            <div className="mt-0.5 text-[#111827]">
                              Note: {req.manager_note}
                            </div>
                          )}
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
