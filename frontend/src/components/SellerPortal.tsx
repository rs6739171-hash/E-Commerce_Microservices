import { useEffect, useState } from "react";
import { LogOut, PlusCircle, Store, Tag as TagIcon, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { ALL_TAGS, type Product, type Seller, type TagName } from "../types/api";
import { GoogleSignInButton } from "./GoogleSignInButton";
import { Badge, statusTone } from "./ui/Badge";
import { Button } from "./ui/Button";

interface Props {
  token: string | null;
  onTokenChange: (token: string | null) => void;
  onNotify: (type: "success" | "error", msg: string) => void;
  onCatalogChanged: () => void;
}

const inputCls =
  "mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none";

export function SellerPortal({
  token,
  onTokenChange,
  onNotify,
  onCatalogChanged,
}: Props) {
  const [authMode, setAuthMode] = useState<"login" | "signup" | "forgot">("login");
  const [profile, setProfile] = useState<Seller | null>(null);
  const [busy, setBusy] = useState(false);

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [zipCode, setZipCode] = useState("");
  const [address, setAddress] = useState("");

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
      .catch(() => onTokenChange(null));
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
      onCatalogChanged();
      onNotify("success", `Created product ${created.name}`);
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
      onCatalogChanged();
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
      onCatalogChanged();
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
      onCatalogChanged();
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
      <div className="mx-auto max-w-md rounded-xl border border-[#E5E7EB] bg-white p-7">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="flex items-center gap-2 font-editorial text-3xl text-[#111827]">
            <Store size={20} className="text-[#2F4F4F]" /> Seller Portal
          </h1>
          <div className="inline-flex rounded-full border border-[#E5E7EB] bg-[#FAF9F6] p-1 text-xs">
            {(["login", "signup", "forgot"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setAuthMode(m)}
                className={`rounded-full px-3 py-1 font-medium capitalize cursor-pointer ${
                  authMode === m ? "bg-[#2F4F4F] text-white" : "text-[#6B7280]"
                }`}
              >
                {m === "forgot" ? "Reset" : m}
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={handleAuth} className="mt-6 space-y-4">
          {authMode === "signup" && (
            <label className="block text-xs font-medium text-[#6B7280]">
              Business / Seller Name
              <input
                className={inputCls}
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </label>
          )}
          <label className="block text-xs font-medium text-[#6B7280]">
            Email
            <input
              type="email"
              className={inputCls}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
          {authMode !== "forgot" && (
            <label className="block text-xs font-medium text-[#6B7280]">
              Password
              <input
                type="password"
                className={inputCls}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </label>
          )}
          {authMode === "signup" && (
            <div className="grid grid-cols-2 gap-3">
              <label className="block text-xs font-medium text-[#6B7280]">
                Zip Code
                <input
                  type="number"
                  className={inputCls}
                  value={zipCode}
                  onChange={(e) => setZipCode(e.target.value)}
                />
              </label>
              <label className="block text-xs font-medium text-[#6B7280]">
                Address
                <input
                  className={inputCls}
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                />
              </label>
            </div>
          )}
          <Button type="submit" size="lg" className="w-full" disabled={busy}>
            {busy
              ? "Please wait..."
              : authMode === "signup"
                ? "Create Seller Account"
                : authMode === "forgot"
                  ? "Send Password Reset Link"
                  : "Sign In"}
          </Button>
        </form>

        {authMode === "login" && (
          <GoogleSignInButton
            onCredential={async (cred) => {
              try {
                const res = await api.sellerGoogleLogin(cred);
                onTokenChange(res.access_token);
                onNotify("success", "Signed in with Google");
              } catch (err) {
                onNotify(
                  "error",
                  err instanceof Error ? err.message : "Google login failed"
                );
              }
            }}
          />
        )}
      </div>
    );
  }

  return (
    <div className="grid gap-8 lg:grid-cols-2">
      <section className="rounded-xl border border-[#E5E7EB] bg-white p-6">
        <div className="flex items-center justify-between gap-3">
          <h2 className="flex items-center gap-2 font-editorial text-3xl text-[#111827]">
            <PlusCircle size={20} className="text-[#2F4F4F]" /> Create Product
          </h2>
          <Button variant="secondary" size="sm" onClick={handleLogout}>
            <LogOut size={14} /> Logout
          </Button>
        </div>
        {profile && (
          <p className="mt-1 text-xs text-[#6B7280]">
            Signed in as <strong className="text-[#111827]">{profile.name}</strong>{" "}
            ({profile.email}). Create listings below to auto-assign a delivery
            partner and notify customers.
          </p>
        )}

        <form onSubmit={handleCreateProduct} className="mt-5 space-y-4">
          <label className="block text-xs font-medium text-[#6B7280]">
            Product Name
            <input
              className={inputCls}
              minLength={3}
              maxLength={100}
              value={pName}
              onChange={(e) => setPName(e.target.value)}
              placeholder="Wireless Mechanical Keyboard"
              required
            />
          </label>
          <div className="grid grid-cols-3 gap-3">
            <label className="block text-xs font-medium text-[#6B7280]">
              Price (USD)
              <input
                type="number"
                step="0.01"
                min="0.01"
                max="1000"
                className={`${inputCls} tabular-nums`}
                value={pPrice}
                onChange={(e) => setPPrice(e.target.value)}
                required
              />
            </label>
            <label className="block text-xs font-medium text-[#6B7280]">
              Stock
              <input
                type="number"
                min="1"
                className={`${inputCls} tabular-nums`}
                value={pStock}
                onChange={(e) => setPStock(e.target.value)}
                required
              />
            </label>
            <label className="block text-xs font-medium text-[#6B7280]">
              Dest. Zip
              <input
                type="number"
                className={`${inputCls} tabular-nums`}
                value={pDest}
                onChange={(e) => setPDest(e.target.value)}
                placeholder="11001"
                required
              />
            </label>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="block text-xs font-medium text-[#6B7280]">
              Customer Email
              <input
                type="email"
                className={inputCls}
                value={pEmail}
                onChange={(e) => setPEmail(e.target.value)}
                placeholder="buyer@example.com"
                required
              />
            </label>
            <label className="block text-xs font-medium text-[#6B7280]">
              Customer Phone (optional)
              <input
                className={inputCls}
                value={pPhone}
                onChange={(e) => setPPhone(e.target.value)}
              />
            </label>
          </div>
          <Button type="submit" size="lg" className="w-full" disabled={busy}>
            {busy ? "Submitting..." : "Submit Product"}
          </Button>
        </form>
      </section>

      <section className="rounded-xl border border-[#E5E7EB] bg-white p-6">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 font-editorial text-3xl text-[#111827]">
              <TagIcon size={20} className="text-[#2F4F4F]" /> Product & Tags
            </h2>
            <p className="mt-1 text-xs text-[#6B7280]">
              Categorize your listing with discovery tags or remove it from the
              storefront.
            </p>
          </div>
          {createdProduct && (
            <Button variant="danger" size="sm" onClick={handleDeleteProduct}>
              <Trash2 size={14} /> Delete
            </Button>
          )}
        </div>

        {!createdProduct ? (
          <p className="mt-4 text-sm text-[#6B7280]">
            Create a product on the left to inspect its UUID and attach catalog
            tags.
          </p>
        ) : (
          <div className="mt-5 space-y-4">
            <div className="rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] p-4">
              <div className="flex items-center justify-between gap-2">
                <strong className="text-sm text-[#111827]">
                  {createdProduct.name}
                </strong>
                <Badge tone={statusTone(createdProduct.status)}>
                  {createdProduct.status}
                </Badge>
              </div>
              <div className="mt-1 font-mono text-xs text-[#6B7280]">
                {createdProduct.id}
              </div>
            </div>

            <div className="flex gap-2">
              <select
                value={tagToAdd}
                onChange={(e) => setTagToAdd(e.target.value as TagName)}
                className="flex-1 rounded-full border border-[#E5E7EB] bg-[#FAF9F6] px-4 py-2 text-sm text-[#111827]"
              >
                {ALL_TAGS.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
              <Button variant="secondary" onClick={handleAddTag}>
                Add Tag
              </Button>
            </div>

            <div className="flex flex-wrap gap-2">
              {createdProduct.tags.map((t) => (
                <span
                  key={t.name}
                  className="inline-flex items-center gap-1.5 rounded-full border border-[#E5E7EB] bg-[#FAF9F6] px-3 py-1 text-xs font-medium text-[#111827]"
                >
                  {t.name}
                  <button
                    type="button"
                    aria-label={`Remove ${t.name}`}
                    onClick={() => handleRemoveTag(t.name)}
                    className="text-[#6B7280] hover:text-red-700 cursor-pointer"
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
