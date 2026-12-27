import { useEffect, useState } from "react";
import { LogOut, Truck } from "lucide-react";
import { api } from "../api/client";
import {
  ALL_STATUSES,
  type DeliveryPartner,
  type ProductStatus,
} from "../types/api";
import { GoogleSignInButton } from "./GoogleSignInButton";

interface Props {
  token: string | null;
  onTokenChange: (token: string | null) => void;
  onNotify: (type: "success" | "error", msg: string) => void;
}

export function PartnerPortal({ token, onTokenChange, onNotify }: Props) {
  const [authMode, setAuthMode] = useState<"login" | "signup" | "forgot">("login");
  const [partner, setPartner] = useState<DeliveryPartner | null>(null);
  const [busy, setBusy] = useState(false);

  // Auth form
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [zipsInput, setZipsInput] = useState("11001, 11002");
  const [capacity, setCapacity] = useState("10");

  // Profile edit
  const [editZips, setEditZips] = useState("");
  const [editCapacity, setEditCapacity] = useState("");

  // Shipment update
  const [productId, setProductId] = useState("");
  const [status, setStatus] = useState<ProductStatus>("in_transit");
  const [location, setLocation] = useState("");
  const [description, setDescription] = useState("");

  useEffect(() => {
    if (!token) {
      setPartner(null);
      return;
    }
    api
      .partnerDashboard(token)
      .then((data) => {
        setPartner(data);
        setEditZips(data.serviceable_zipcode.join(", "));
        setEditCapacity(String(data.max_handling_capacity));
      })
      .catch(() => onTokenChange(null));
  }, [token, onTokenChange]);

  async function handleAuth(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      if (authMode === "signup") {
        const zips = zipsInput
          .split(",")
          .map((s) => Number(s.trim()))
          .filter((n) => !Number.isNaN(n) && n > 0);
        await api.partnerSignup({
          name,
          email,
          password,
          serviceable_zipcode: zips,
          max_handling_capacity: Number(capacity),
        });
        onNotify(
          "success",
          "Partner registered! Verify your email before logging in."
        );
        setAuthMode("login");
      } else if (authMode === "forgot") {
        const res = await api.partnerForgotPassword(email);
        onNotify("success", res.detail);
      } else {
        const res = await api.partnerLogin(email, password);
        onTokenChange(res.access_token);
        onNotify("success", "Logged in as delivery partner");
      }
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleUpdateProfile(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setBusy(true);
    try {
      const zips = editZips
        .split(",")
        .map((s) => Number(s.trim()))
        .filter((n) => !Number.isNaN(n) && n > 0);
      const updated = await api.partnerUpdateProfile(token, {
        serviceable_zipcode: zips,
        max_handling_capacity: Number(editCapacity),
      });
      setPartner(updated);
      onNotify("success", "Partner profile updated");
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Update failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleUpdateShipment(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setBusy(true);
    try {
      const updated = await api.updateProductStatus(token, productId.trim(), {
        status,
        location: location ? Number(location) : undefined,
        description: description || undefined,
      });
      onNotify("success", `Updated ${updated.name} -> ${updated.status}`);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Shipment update failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleLogout() {
    if (!token) return;
    try {
      await api.partnerLogout(token);
    } finally {
      onTokenChange(null);
      onNotify("success", "Partner logged out");
    }
  }

  if (!token) {
    return (
      <div className="card" style={{ maxWidth: 480, margin: "0 auto" }}>
        <div className="card-header">
          <h2 className="card-title">
            <Truck size={18} /> Delivery Partner Portal
          </h2>
          <div className="segmented">
            <button
              type="button"
              className={authMode === "login" ? "active" : ""}
              onClick={() => setAuthMode("login")}
            >
              Login
            </button>
            <button
              type="button"
              className={authMode === "signup" ? "active" : ""}
              onClick={() => setAuthMode("signup")}
            >
              Signup
            </button>
            <button
              type="button"
              className={authMode === "forgot" ? "active" : ""}
              onClick={() => setAuthMode("forgot")}
            >
              Reset
            </button>
          </div>
        </div>

        <form onSubmit={handleAuth} className="form-stack">
          {authMode === "signup" && (
            <label>
              Partner Name
              <input value={name} onChange={(e) => setName(e.target.value)} required />
            </label>
          )}
          <label>
            Email
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
          {authMode !== "forgot" && (
            <label>
              Password
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </label>
          )}
          {authMode === "signup" && (
            <div className="form-row">
              <label>
                Serviceable Zips (comma-separated)
                <input
                  value={zipsInput}
                  onChange={(e) => setZipsInput(e.target.value)}
                  required
                />
              </label>
              <label>
                Max Capacity
                <input
                  type="number"
                  min="1"
                  value={capacity}
                  onChange={(e) => setCapacity(e.target.value)}
                  required
                />
              </label>
            </div>
          )}
          <button className="btn btn-primary" disabled={busy}>
            {busy
              ? "Please wait..."
              : authMode === "signup"
                ? "Register Partner"
                : authMode === "forgot"
                  ? "Send Password Reset Link"
                  : "Sign In"}
          </button>
        </form>

        {authMode === "login" && (
          <GoogleSignInButton
            onCredential={async (cred) => {
              try {
                const res = await api.partnerGoogleLogin(cred);
                onTokenChange(res.access_token);
                onNotify("success", "Signed in with Google");
              } catch (err) {
                onNotify("error", err instanceof Error ? err.message : "Google login failed");
              }
            }}
          />
        )}
      </div>
    );
  }

  return (
    <div className="grid-2">
      <section className="card">
        <div className="card-header">
          <h2 className="card-title">
            <Truck size={18} /> Update Shipment Status
          </h2>
          <button type="button" className="btn btn-secondary btn-sm" onClick={handleLogout}>
            <LogOut size={14} /> Logout
          </button>
        </div>

        <form onSubmit={handleUpdateShipment} className="form-stack">
          <label>
            Product UUID
            <input
              value={productId}
              onChange={(e) => setProductId(e.target.value)}
              placeholder="Assigned product UUID"
              required
            />
          </label>
          <div className="form-row">
            <label>
              Status
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as ProductStatus)}
              >
                {ALL_STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Location Zip
              <input
                type="number"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="11003"
              />
            </label>
          </div>
          <label>
            Event Description
            <input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Out for delivery"
            />
          </label>
          <button className="btn btn-primary" disabled={busy}>
            Update Shipment
          </button>
        </form>
      </section>

      <section className="card">
        <div className="card-header">
          <h2 className="card-title">Partner Profile</h2>
        </div>
        {partner && (
          <p className="muted" style={{ marginTop: 0 }}>
            <strong>{partner.name}</strong> ({partner.email})
          </p>
        )}
        <form onSubmit={handleUpdateProfile} className="form-stack">
          <label>
            Serviceable Zip Codes (comma-separated)
            <input
              value={editZips}
              onChange={(e) => setEditZips(e.target.value)}
              required
            />
          </label>
          <label>
            Max Handling Capacity
            <input
              type="number"
              min="1"
              value={editCapacity}
              onChange={(e) => setEditCapacity(e.target.value)}
              required
            />
          </label>
          <button className="btn btn-secondary" disabled={busy}>
            Save Profile
          </button>
        </form>
      </section>
    </div>
  );
}
