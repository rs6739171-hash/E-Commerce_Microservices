import { useCallback, useEffect, useState } from "react";
import { LogOut, RefreshCw, ShieldCheck } from "lucide-react";
import { WS_BASE_URL, api } from "../api/client";
import type {
  AdminDashboard,
  DeliveryPartner,
  Product,
  Review,
  Seller,
} from "../types/api";
import { GoogleSignInButton } from "./GoogleSignInButton";

interface Props {
  token: string | null;
  onTokenChange: (token: string | null) => void;
  onNotify: (type: "success" | "error", msg: string) => void;
}

type AdminTab = "products" | "sellers" | "partners" | "reviews";

export function AdminPortal({ token, onTokenChange, onNotify }: Props) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  const [tab, setTab] = useState<AdminTab>("products");
  const [dashboard, setDashboard] = useState<AdminDashboard | null>(null);
  const [products, setProducts] = useState<Product[]>([]);
  const [sellers, setSellers] = useState<Seller[]>([]);
  const [partners, setPartners] = useState<DeliveryPartner[]>([]);
  const [reviews, setReviews] = useState<Review[]>([]);

  const loadAll = useCallback(
    async (activeToken: string) => {
      setBusy(true);
      try {
        const [dash, prods, sell, part, revs] = await Promise.all([
          api.adminDashboard(activeToken),
          api.adminProducts(activeToken),
          api.adminSellers(activeToken),
          api.adminPartners(activeToken),
          api.adminReviews(activeToken),
        ]);
        setDashboard(dash);
        setProducts(prods);
        setSellers(sell);
        setPartners(part);
        setReviews(revs);
      } catch (err) {
        onNotify("error", err instanceof Error ? err.message : "Failed to load admin data");
        onTokenChange(null);
      } finally {
        setBusy(false);
      }
    },
    [onNotify, onTokenChange]
  );

  useEffect(() => {
    if (!token) {
      setDashboard(null);
      return;
    }
    void loadAll(token);
    const ws = new WebSocket(`${WS_BASE_URL}/ws/admin?token=${encodeURIComponent(token)}`);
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
      <div className="card" style={{ maxWidth: 460, margin: "0 auto" }}>
        <div className="card-header">
          <h2 className="card-title">
            <ShieldCheck size={18} /> Store Admin Login
          </h2>
        </div>
        <p className="muted" style={{ marginTop: 0 }}>
          Sign in with your configured <code>ADMIN_EMAIL</code> and{" "}
          <code>ADMIN_PASSWORD</code> from <code>.env</code>.
        </p>
        <form onSubmit={handleLogin} className="form-stack">
          <label>
            Admin Email
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
          <label>
            Admin Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>
          <button className="btn btn-primary" disabled={busy}>
            {busy ? "Signing in..." : "Sign In to Admin Console"}
          </button>
        </form>

        <GoogleSignInButton
          onCredential={async (cred) => {
            try {
              const res = await api.adminGoogleLogin(cred);
              onTokenChange(res.access_token);
              onNotify("success", "Signed in as Store Admin with Google");
            } catch (err) {
              onNotify("error", err instanceof Error ? err.message : "Google login failed");
            }
          }}
        />
      </div>
    );
  }

  return (
    <div className="form-stack" style={{ gap: 20 }}>
      <div className="card-header" style={{ marginBottom: 0 }}>
        <div>
          <h2 className="card-title">
            <ShieldCheck size={18} /> {dashboard?.admin_name || "Store Admin"}
          </h2>
          <span className="muted">{dashboard?.admin_email}</span>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => token && void loadAll(token)}
            disabled={busy}
          >
            <RefreshCw size={14} /> Refresh
          </button>
          <button type="button" className="btn btn-secondary btn-sm" onClick={handleLogout}>
            <LogOut size={14} /> Logout
          </button>
        </div>
      </div>

      <div className="grid-4">
        <div className="stat-card">
          <div className="stat-label">Products</div>
          <div className="stat-value">{dashboard?.total_products ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Sellers</div>
          <div className="stat-value">{dashboard?.total_sellers ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Delivery Partners</div>
          <div className="stat-value">{dashboard?.total_delivery_partners ?? 0}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Reviews</div>
          <div className="stat-value">{dashboard?.total_reviews ?? 0}</div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div className="segmented">
            {(["products", "sellers", "partners", "reviews"] as AdminTab[]).map((t) => (
              <button
                key={t}
                type="button"
                className={tab === t ? "active" : ""}
                onClick={() => setTab(t)}
              >
                {t.charAt(0).toUpperCase() + t.slice(1)}
              </button>
            ))}
          </div>
        </div>

        <div className="table-wrap">
          {tab === "products" && (
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Seller</th>
                  <th>Status</th>
                  <th>Price</th>
                  <th>Zip</th>
                </tr>
              </thead>
              <tbody>
                {products.map((p) => (
                  <tr key={p.id}>
                    <td>
                      <div>{p.name}</div>
                      <code className="muted">{p.id}</code>
                    </td>
                    <td>{p.seller.name}</td>
                    <td>
                      <span className={`pill ${p.status}`}>{p.status}</span>
                    </td>
                    <td>${p.price.toFixed(2)}</td>
                    <td>{p.destination}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {tab === "sellers" && (
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Zip Code</th>
                  <th>Address</th>
                </tr>
              </thead>
              <tbody>
                {sellers.map((s) => (
                  <tr key={s.email}>
                    <td>{s.name}</td>
                    <td>{s.email}</td>
                    <td>{s.zip_code ?? "—"}</td>
                    <td>{s.address ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {tab === "partners" && (
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Capacity</th>
                  <th>Serviceable Zips</th>
                </tr>
              </thead>
              <tbody>
                {partners.map((p) => (
                  <tr key={p.id}>
                    <td>{p.name}</td>
                    <td>{p.email}</td>
                    <td>{p.max_handling_capacity}</td>
                    <td>{p.serviceable_zipcode.join(", ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {tab === "reviews" && (
            <table>
              <thead>
                <tr>
                  <th>Product ID</th>
                  <th>Rating</th>
                  <th>Comments</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {reviews.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <code>{r.product_id}</code>
                    </td>
                    <td>{"★".repeat(r.rating)}</td>
                    <td>{r.comments ?? "—"}</td>
                    <td>{new Date(r.created_at).toLocaleString()}</td>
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
