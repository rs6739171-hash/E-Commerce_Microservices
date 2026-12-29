import { useEffect, useState } from "react";
import { LogOut, Truck } from "lucide-react";
import { api } from "../api/client";
import {
  ALL_STATUSES,
  type DeliveryIssueType,
  type DeliveryPartner,
  type ProductStatus,
} from "../types/api";
import { GoogleSignInButton } from "./GoogleSignInButton";
import { Button } from "./ui/Button";

interface Props {
  token: string | null;
  onTokenChange: (token: string | null) => void;
  onNotify: (type: "success" | "error", msg: string) => void;
}

const inputCls =
  "mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none";

export function PartnerPortal({ token, onTokenChange, onNotify }: Props) {
  const [authMode, setAuthMode] = useState<"login" | "signup" | "forgot">("login");
  const [partner, setPartner] = useState<DeliveryPartner | null>(null);
  const [busy, setBusy] = useState(false);

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [zipsInput, setZipsInput] = useState("11001, 11002");
  const [capacity, setCapacity] = useState("10");

  const [editZips, setEditZips] = useState("");
  const [editCapacity, setEditCapacity] = useState("");

  const [productId, setProductId] = useState("");
  const [status, setStatus] = useState<ProductStatus>("in_transit");
  const [location, setLocation] = useState("");
  const [description, setDescription] = useState("");

  const [issueProductId, setIssueProductId] = useState("");
  const [issueType, setIssueType] = useState<DeliveryIssueType>("damaged");
  const [issueLocation, setIssueLocation] = useState("");
  const [issueDesc, setIssueDesc] = useState("");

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
      onNotify("success", `Updated ${updated.name} → ${updated.status}`);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Shipment update failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleReportIssue(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setBusy(true);
    try {
      const updated = await api.reportProductIssue(token, issueProductId.trim(), {
        issue_type: issueType,
        location: issueLocation ? Number(issueLocation) : undefined,
        description: issueDesc.trim(),
      });
      setIssueDesc("");
      onNotify("success", `Reported ${issueType.replace(/_/g, " ")} on ${updated.name}`);
    } catch (err) {
      onNotify("error", err instanceof Error ? err.message : "Issue report failed");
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
      <div className="mx-auto max-w-md rounded-xl border border-[#E5E7EB] bg-white p-7">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="flex items-center gap-2 font-editorial text-3xl text-[#111827]">
            <Truck size={20} className="text-[#2F4F4F]" /> Partner Portal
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
              Partner Name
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
                Serviceable Zips
                <input
                  className={inputCls}
                  value={zipsInput}
                  onChange={(e) => setZipsInput(e.target.value)}
                  required
                />
              </label>
              <label className="block text-xs font-medium text-[#6B7280]">
                Max Capacity
                <input
                  type="number"
                  min="1"
                  className={`${inputCls} tabular-nums`}
                  value={capacity}
                  onChange={(e) => setCapacity(e.target.value)}
                  required
                />
              </label>
            </div>
          )}
          <Button type="submit" size="lg" className="w-full" disabled={busy}>
            {busy
              ? "Please wait..."
              : authMode === "signup"
                ? "Register Partner"
                : authMode === "forgot"
                  ? "Send Password Reset Link"
                  : "Sign In"}
          </Button>
        </form>

        {authMode === "login" && (
          <GoogleSignInButton
            onCredential={async (cred) => {
              try {
                const res = await api.partnerGoogleLogin(cred);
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
          <div>
            <h2 className="flex items-center gap-2 font-editorial text-3xl text-[#111827]">
              <Truck size={20} className="text-[#2F4F4F]" /> Update Shipment
            </h2>
            <p className="mt-1 text-xs text-[#6B7280]">
              Record transit milestones to trigger live WebSocket updates and
              customer email notifications.
            </p>
          </div>
          <Button variant="secondary" size="sm" onClick={handleLogout}>
            <LogOut size={14} /> Logout
          </Button>
        </div>

        <form onSubmit={handleUpdateShipment} className="mt-5 space-y-4">
          <label className="block text-xs font-medium text-[#6B7280]">
            Product UUID
            <input
              className={inputCls}
              value={productId}
              onChange={(e) => setProductId(e.target.value)}
              placeholder="Assigned product UUID"
              required
            />
          </label>
          <div className="grid grid-cols-2 gap-3">
            <label className="block text-xs font-medium text-[#6B7280]">
              Status
              <select
                className={inputCls}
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
            <label className="block text-xs font-medium text-[#6B7280]">
              Location Zip
              <input
                type="number"
                className={`${inputCls} tabular-nums`}
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="11003"
              />
            </label>
          </div>
          <label className="block text-xs font-medium text-[#6B7280]">
            Event Description
            <input
              className={inputCls}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Out for delivery"
            />
          </label>
          <Button type="submit" size="lg" className="w-full" disabled={busy}>
            Update Shipment Status
          </Button>
        </form>
      </section>

      <section className="rounded-xl border border-[#E5E7EB] bg-white p-6">
        <h2 className="font-editorial text-3xl text-[#111827]">
          Partner Profile
        </h2>
        <p className="mt-1 text-xs text-[#6B7280]">
          Configure serviceable postal codes and concurrent shipment capacity
          for automatic order assignment.
        </p>
        {partner && (
          <p className="mt-1 text-xs text-[#6B7280]">
            <strong className="text-[#111827]">{partner.name}</strong> (
            {partner.email})
          </p>
        )}
        <form onSubmit={handleUpdateProfile} className="mt-5 space-y-4">
          <label className="block text-xs font-medium text-[#6B7280]">
            Serviceable Zip Codes (comma-separated)
            <input
              className={inputCls}
              value={editZips}
              onChange={(e) => setEditZips(e.target.value)}
              required
            />
          </label>
          <label className="block text-xs font-medium text-[#6B7280]">
            Max Handling Capacity
            <input
              type="number"
              min="1"
              className={`${inputCls} tabular-nums`}
              value={editCapacity}
              onChange={(e) => setEditCapacity(e.target.value)}
              required
            />
          </label>
          <Button type="submit" variant="secondary" size="lg" disabled={busy}>
            Save Profile
          </Button>
        </form>
      </section>

      <section className="rounded-xl border border-[#E5E7EB] bg-white p-6 lg:col-span-2">
        <h2 className="font-editorial text-3xl text-[#111827]">
          Report Delivery Issue
        </h2>
        <p className="mt-1 text-xs text-[#6B7280]">
          Delivery partners report exceptions here (damaged package, failed delivery attempt, or return to origin). Customer refunds are initiated only by the customer who placed the order.
        </p>
        <form onSubmit={handleReportIssue} className="mt-5 grid gap-4 md:grid-cols-12">
          <label className="block text-xs font-medium text-[#6B7280] md:col-span-4">
            Product UUID
            <input
              className={inputCls}
              value={issueProductId}
              onChange={(e) => setIssueProductId(e.target.value)}
              placeholder="Assigned product UUID"
              required
            />
          </label>
          <label className="block text-xs font-medium text-[#6B7280] md:col-span-3">
            Issue Type
            <select
              className={inputCls}
              value={issueType}
              onChange={(e) => setIssueType(e.target.value as DeliveryIssueType)}
            >
              <option value="damaged">Damaged package</option>
              <option value="failed_attempt">Failed delivery attempt</option>
              <option value="return_to_origin">Return to origin</option>
            </select>
          </label>
          <label className="block text-xs font-medium text-[#6B7280] md:col-span-2">
            Location Zip
            <input
              type="number"
              className={`${inputCls} tabular-nums`}
              value={issueLocation}
              onChange={(e) => setIssueLocation(e.target.value)}
              placeholder="11003"
            />
          </label>
          <label className="block text-xs font-medium text-[#6B7280] md:col-span-9">
            Exception Details
            <input
              className={inputCls}
              value={issueDesc}
              onChange={(e) => setIssueDesc(e.target.value)}
              placeholder="Describe package damage or delivery failure"
              minLength={3}
              required
            />
          </label>
          <div className="flex items-end md:col-span-3">
            <Button type="submit" variant="danger" size="lg" className="w-full" disabled={busy}>
              Report Issue
            </Button>
          </div>
        </form>
      </section>
    </div>
  );
}
