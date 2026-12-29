import { useState } from "react";
import { UserCheck } from "lucide-react";
import { api } from "../api/client";
import { GoogleSignInButton } from "./GoogleSignInButton";
import { Button } from "./ui/Button";

interface Props {
  title?: string;
  subtitle?: string;
  onAuthenticated: (token: string) => void;
  onNotify: (type: "success" | "error", msg: string) => void;
}

const inputCls =
  "mt-1.5 w-full rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-3.5 py-2.5 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none";

export function CustomerAuthCard({
  title = "Customer Account",
  subtitle = "Sign in to place database-backed orders, view history, and request refunds via Support.",
  onAuthenticated,
  onNotify,
}: Props) {
  const [mode, setMode] = useState<"login" | "signup" | "forgot">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [zipCode, setZipCode] = useState("");
  const [address, setAddress] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      if (mode === "signup") {
        await api.customerSignup({
          name,
          email,
          password,
          zip_code: zipCode ? Number(zipCode) : null,
          address: address || null,
        });
        onNotify(
          "success",
          "Customer account created! Verify your email before signing in."
        );
        setMode("login");
      } else if (mode === "forgot") {
        const res = await api.customerForgotPassword(email);
        onNotify("success", res.detail);
      } else {
        const res = await api.customerLogin(email, password);
        onAuthenticated(res.access_token);
        onNotify("success", "Signed in as customer");
      }
    } catch (err) {
      onNotify(
        "error",
        err instanceof Error ? err.message : "Authentication failed"
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="rounded-xl border border-[#E5E7EB] bg-white p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 font-editorial text-2xl text-[#111827]">
          <UserCheck size={18} className="text-[#2F4F4F]" /> {title}
        </h2>
        <div className="inline-flex rounded-full border border-[#E5E7EB] bg-[#FAF9F6] p-1 text-xs">
          {(["login", "signup", "forgot"] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setMode(m)}
              className={`rounded-full px-3 py-1 font-medium capitalize cursor-pointer ${
                mode === m ? "bg-[#2F4F4F] text-white" : "text-[#6B7280]"
              }`}
            >
              {m === "forgot" ? "Reset" : m}
            </button>
          ))}
        </div>
      </div>
      <p className="mt-1 text-xs text-[#6B7280]">{subtitle}</p>

      <form onSubmit={handleSubmit} className="mt-4 space-y-3.5">
        {mode === "signup" && (
          <label className="block text-xs font-medium text-[#6B7280]">
            Full Name
            <input
              required
              className={inputCls}
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </label>
        )}
        <label className="block text-xs font-medium text-[#6B7280]">
          Email
          <input
            required
            type="email"
            className={inputCls}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        {mode !== "forgot" && (
          <label className="block text-xs font-medium text-[#6B7280]">
            Password
            <input
              required
              minLength={6}
              type="password"
              className={inputCls}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
        )}
        {mode === "signup" && (
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="block text-xs font-medium text-[#6B7280]">
              Zip Code
              <input
                type="number"
                className={`${inputCls} tabular-nums`}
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
            : mode === "signup"
              ? "Create Customer Account"
              : mode === "forgot"
                ? "Send Reset Link"
                : "Sign In"}
        </Button>
      </form>

      {mode === "login" && (
        <GoogleSignInButton
          onCredential={async (cred) => {
            setBusy(true);
            try {
              const res = await api.customerGoogleLogin(cred);
              onAuthenticated(res.access_token);
              onNotify("success", "Signed in with Google");
            } catch (err) {
              onNotify(
                "error",
                err instanceof Error ? err.message : "Google login failed"
              );
            } finally {
              setBusy(false);
            }
          }}
        />
      )}
    </div>
  );
}
