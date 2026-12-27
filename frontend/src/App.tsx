import { useCallback, useState } from "react";
import { Package, ShieldCheck, Store, Truck } from "lucide-react";
import { AdminPortal } from "./components/AdminPortal";
import { PartnerPortal } from "./components/PartnerPortal";
import { SellerPortal } from "./components/SellerPortal";
import { TrackExplorer } from "./components/TrackExplorer";

type PortalTab = "track" | "seller" | "partner" | "admin";

export function App() {
  const [tab, setTab] = useState<PortalTab>("track");
  const [sellerToken, setSellerToken] = useState<string | null>(() =>
    localStorage.getItem("shoply_seller_token")
  );
  const [partnerToken, setPartnerToken] = useState<string | null>(() =>
    localStorage.getItem("shoply_partner_token")
  );
  const [adminToken, setAdminToken] = useState<string | null>(() =>
    localStorage.getItem("shoply_admin_token")
  );
  const [notice, setNotice] = useState<{
    type: "success" | "error";
    msg: string;
  } | null>(null);

  const notify = useCallback((type: "success" | "error", msg: string) => {
    setNotice({ type, msg });
  }, []);

  const updateSellerToken = useCallback((t: string | null) => {
    setSellerToken(t);
    if (t) localStorage.setItem("shoply_seller_token", t);
    else localStorage.removeItem("shoply_seller_token");
  }, []);

  const updatePartnerToken = useCallback((t: string | null) => {
    setPartnerToken(t);
    if (t) localStorage.setItem("shoply_partner_token", t);
    else localStorage.removeItem("shoply_partner_token");
  }, []);

  const updateAdminToken = useCallback((t: string | null) => {
    setAdminToken(t);
    if (t) localStorage.setItem("shoply_admin_token", t);
    else localStorage.removeItem("shoply_admin_token");
  }, []);

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-badge">
            <Package size={18} />
          </div>
          <span>Shoply Console</span>
        </div>

        <nav className="nav-tabs" aria-label="Portal navigation">
          <button
            type="button"
            className={`nav-tab ${tab === "track" ? "active" : ""}`}
            onClick={() => setTab("track")}
          >
            <Package size={16} /> Track & Tags
          </button>
          <button
            type="button"
            className={`nav-tab ${tab === "seller" ? "active" : ""}`}
            onClick={() => setTab("seller")}
          >
            <Store size={16} /> Seller
          </button>
          <button
            type="button"
            className={`nav-tab ${tab === "partner" ? "active" : ""}`}
            onClick={() => setTab("partner")}
          >
            <Truck size={16} /> Delivery Partner
          </button>
          <button
            type="button"
            className={`nav-tab ${tab === "admin" ? "active" : ""}`}
            onClick={() => setTab("admin")}
          >
            <ShieldCheck size={16} /> Admin
          </button>
        </nav>
      </header>

      {notice && (
        <div className={`alert ${notice.type}`} role="status">
          <span>{notice.msg}</span>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setNotice(null)}
          >
            Dismiss
          </button>
        </div>
      )}

      <main>
        {tab === "track" && <TrackExplorer onNotify={notify} />}
        {tab === "seller" && (
          <SellerPortal
            token={sellerToken}
            onTokenChange={updateSellerToken}
            onNotify={notify}
          />
        )}
        {tab === "partner" && (
          <PartnerPortal
            token={partnerToken}
            onTokenChange={updatePartnerToken}
            onNotify={notify}
          />
        )}
        {tab === "admin" && (
          <AdminPortal
            token={adminToken}
            onTokenChange={updateAdminToken}
            onNotify={notify}
          />
        )}
      </main>
    </div>
  );
}
export default App;
