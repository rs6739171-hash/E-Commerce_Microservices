import { useEffect, useState } from "react";
import { LogOut, PlusCircle, Store, Tag as TagIcon, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { ALL_TAGS, type Product, type Seller, type TagName } from "../types/api";
import { GoogleSignInButton } from "./GoogleSignInButton";

interface Props {
  token: string | null;
  onTokenChange: (token: string | null) => void;
  onNotify: (type: "success" | "error", msg: string) => void;
}

export function SellerPortal({ token, onTokenChange, onNotify }: Props) {
  const [authMode, setAuthMode] = useState<"login" | "signup" | "forgot">("login");
  const [profile, setProfile] = useState<Seller | null>(null);
  const [busy, setBusy] = useState(false);

  // Auth form state
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [zipCode, setZipCode] = useState("");
  const [address, setAddress] = useState("");

  // Product creation state
  const [pName, setPName] = useState("");
  const [pPrice, setPPrice] = useState("49.99");
  const [pStock, setPStock] = useState("10");
  const [pDest, setPDest] = useState("");
  const [pEmail, setPEmail] = useState("");
  const [pPhone, setPPhone] = useState("");
  const [createdProduct, setCreatedProduct] = useState<Product | null>(null);
  const [tagToAdd, setTagToAdd] = useState<TagName>("express");

  useEffect(() => {
    if (!token) {
      setProfile(null);
      return;
    }
    api
      .sellerDashboard(token)
      .then(setProfile)
      .catch(() => {
        onTokenChange(null);
      });
  }, [token, onTokenChange]);

  async function handleAuth(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      if (authMode === "signup") {
        await api.sellerSignup({
          name,
          email,
          password,
          zip_code: zipCode ? Number(zipCode) : null,
          address: address || null,
        });
        onNotify(
          "success",
          "Seller registered! Check your email to verify before logging in."
        );
        setAuthMode("login");
      } else if (authMode === "forgot") {
        const res = await api.sellerForgotPassword(email);
        onNotify("success", res.detail);
      } else {
        const res = await api.sellerLogin(email, password);
        onTokenChange(res.access_token);
        onNotify("success", "Logged in as seller");
      }
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateProduct(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setBusy(true);
    try {
      const created = await api.createProduct(token, {
        name: pName,
        price: Number(pPrice),
        stock: Number(pStock),
        destination: Number(pDest),
        client_contact_email: pEmail,
        client_contact_phone: pPhone || null,
      });
      setCreatedProduct(created);
      onNotify("success", `Created product ${created.name} (${created.id})`);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Create failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleAddTag() {
    if (!createdProduct) return;
    try {
      const updated = await api.addTag(createdProduct.id, tagToAdd);
      setCreatedProduct(updated);
      onNotify("success", `Added tag "${tagToAdd}"`);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to add tag");
    }
  }

  async function handleRemoveTag(tag: TagName) {
    if (!createdProduct) return;
    try {
      const updated = await api.removeTag(createdProduct.id, tag);
      setCreatedProduct(updated);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Failed to remove tag");
    }
  }

  async function handleDeleteProduct() {
    if (!token || !createdProduct) return;
    try {
      await api.deleteProduct(token, createdProduct.id);
      onNotify("success", "Product deleted");
      setCreatedProduct(null);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Delete failed");
    }
  }

  async function handleLogout() {
    if (!token) return;
    try {
      await api.sellerLogout(token);
    } finally {
      onTokenChange(null);
      setCreatedProduct(null);
      onNotify("success", "Seller logged out");
    }
  }

  if (!token) {
    return (
      <div className="card" style={{ maxWidth: 480, margin: "0 auto" }}>
        <div className="card-header">
          <h2 className="card-title">
            <Store size={18} /> Seller Portal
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
              Business / Seller Name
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
                Zip Code
                <input
                  type="number"
                  value={zipCode}
                  onChange={(e) => setZipCode(e.target.value)}
                />
              </label>
              <label>
                Address
                <input value={address} onChange={(e) => setAddress(e.target.value)} />
              </label>
            </div>
          )}
          <button className="btn btn-primary" disabled={busy}>
            {busy
              ? "Please wait..."
              : authMode === "signup"
                ? "Create Seller Account"
                : authMode === "forgot"
                  ? "Send Password Reset Link"
                  : "Sign In"}
          </button>
        </form>

        {authMode === "login" && (
          <GoogleSignInButton
            onCredential={async (cred) => {
              try {
                const res = await api.sellerGoogleLogin(cred);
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
            <PlusCircle size={18} /> Create Product
          </h2>
          <button type="button" className="btn btn-secondary btn-sm" onClick={handleLogout}>
            <LogOut size={14} /> Logout
          </button>
        </div>
        {profile && (
          <p className="muted" style={{ marginTop: 0 }}>
            Signed in as <strong>{profile.name}</strong> ({profile.email})
          </p>
        )}

        <form onSubmit={handleCreateProduct} className="form-stack">
          <label>
            Product Name
            <input
              minLength={3}
              maxLength={100}
              value={pName}
              onChange={(e) => setPName(e.target.value)}
              placeholder="Wireless Mechanical Keyboard"
              required
            />
          </label>
          <div className="form-row">
            <label>
              Price (USD)
              <input
                type="number"
                step="0.01"
                min="0.01"
                max="1000"
                value={pPrice}
                onChange={(e) => setPPrice(e.target.value)}
                required
              />
            </label>
            <label>
              Stock
              <input
                type="number"
                min="1"
                value={pStock}
                onChange={(e) => setPStock(e.target.value)}
                required
              />
            </label>
            <label>
              Destination Zip
              <input
                type="number"
                value={pDest}
                onChange={(e) => setPDest(e.target.value)}
                placeholder="11001"
                required
              />
            </label>
          </div>
          <div className="form-row">
            <label>
              Customer Email
              <input
                type="email"
                value={pEmail}
                onChange={(e) => setPEmail(e.target.value)}
                placeholder="buyer@example.com"
                required
              />
            </label>
            <label>
              Customer Phone (optional)
              <input value={pPhone} onChange={(e) => setPPhone(e.target.value)} />
            </label>
          </div>
          <button className="btn btn-primary" disabled={busy}>
            {busy ? "Submitting..." : "Submit Order"}
          </button>
        </form>
      </section>

      <section className="card">
        <div className="card-header">
          <h2 className="card-title">
            <TagIcon size={18} /> Latest Product & Tags
          </h2>
          {createdProduct && (
            <button
              type="button"
              className="btn btn-danger btn-sm"
              onClick={handleDeleteProduct}
            >
              <Trash2 size={14} /> Delete
            </button>
          )}
        </div>

        {!createdProduct ? (
          <p className="muted">
            Create a product on the left to inspect its UUID, assigned timeline, and manage
            its tags.
          </p>
        ) : (
          <div className="form-stack">
            <div>
              <strong>{createdProduct.name}</strong>{" "}
              <span className={`pill ${createdProduct.status}`}>
                {createdProduct.status}
              </span>
              <div className="muted" style={{ marginTop: 4 }}>
                UUID: <code>{createdProduct.id}</code>
              </div>
            </div>

            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <select
                value={tagToAdd}
                onChange={(e) => setTagToAdd(e.target.value as TagName)}
              >
                {ALL_TAGS.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
              <button type="button" className="btn btn-secondary" onClick={handleAddTag}>
                Add Tag
              </button>
            </div>

            <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
              {createdProduct.tags.map((t) => (
                <span key={t.name} className="tag-chip">
                  {t.name}
                  <button
                    type="button"
                    aria-label={`Remove ${t.name}`}
                    onClick={() => handleRemoveTag(t.name)}
                  >
                    ×
                  </button>
                </span>
              ))}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
