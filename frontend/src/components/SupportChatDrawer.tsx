import { useEffect, useState } from "react";
import { Clock, Lock, MessageSquare, Send } from "lucide-react";
import { toast } from "sonner";
import { WS_BASE_URL, api } from "../api/client";
import type { SupportMessage, UserRole } from "../types/api";
import { Badge, statusTone } from "./ui/Badge";
import { Button } from "./ui/Button";
import { Drawer } from "./ui/Drawer";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  refundStatus?: string;
  waitingMessage?: string | null;
}

interface Props {
  open: boolean;
  onClose: () => void;
  authToken: string | null;
  authRole: UserRole | null;
  onRequestCustomerLogin: () => void;
}

const CUSTOMER_PROMPTS = [
  "What is your return policy?",
  "What are your shipping timelines?",
  "How do refunds work?",
];

const STAFF_PROMPTS = [
  "What is your return policy?",
  "What is the damaged-package policy?",
];

export function SupportChatDrawer({
  open,
  onClose,
  authToken,
  authRole,
  onRequestCustomerLogin,
}: Props) {
  const threadKey = `shoply_support_thread_${authRole ?? "anon"}`;
  const [threadId, setThreadId] = useState<string | null>(() =>
    localStorage.getItem(threadKey)
  );
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Hello! I'm Shoply's Support Assistant. Customers can check their own orders and request refunds; Sellers and Partners can ask about store policies.",
    },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  // Sync thread ID when role changes
  useEffect(() => {
    setThreadId(localStorage.getItem(threadKey));
  }, [threadKey]);

  // Load persisted messages (including async Admin HITL decisions)
  useEffect(() => {
    if (!open || !authToken || !threadId) return;
    api
      .assistantThreadMessages(authToken, threadId)
      .then((rows) => {
        if (rows.length > 0) {
          setMessages(
            rows.map((r: SupportMessage) => ({
              id: r.id,
              role: r.role === "user" ? "user" : "assistant",
              content: r.content ?? "",
            }))
          );
        }
      })
      .catch(() => {
        // Ignore stale or inaccessible thread IDs; a fresh thread starts on send
      });
  }, [open, authToken, threadId]);

  // Subscribe to real-time Store Manager HITL refund decisions
  useEffect(() => {
    if (!open || !authToken || !threadId) return;
    const ws = new WebSocket(
      `${WS_BASE_URL}/ws/support/${encodeURIComponent(threadId)}?token=${encodeURIComponent(authToken)}`
    );
    ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data) as {
          type?: string;
          decision?: string;
          order_id?: string;
          message?: SupportMessage;
        };
        if (data.type === "refund_decision" && data.message) {
          const incoming = data.message;
          setMessages((prev) =>
            prev.some((m) => m.id === incoming.id)
              ? prev
              : [
                  ...prev,
                  {
                    id: incoming.id,
                    role: "assistant",
                    content: incoming.content ?? "",
                    refundStatus: data.decision,
                  },
                ]
          );
          toast.success(
            `Refund for ${data.order_id ?? "your order"} ${data.decision ?? "updated"}`
          );
        }
      } catch {
        // ignore non-JSON frames
      }
    };
    return () => ws.close();
  }, [open, authToken, threadId]);

  async function sendMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed || sending || !authToken) return;
    setInput("");
    setMessages((prev) => [
      ...prev,
      { id: `${Date.now()}-u`, role: "user", content: trimmed },
    ]);
    setSending(true);
    try {
      const res = await api.assistantChat(authToken, trimmed, threadId);
      setThreadId(res.thread_id);
      localStorage.setItem(threadKey, res.thread_id);
      setMessages((prev) => [
        ...prev,
        {
          id: `${Date.now()}-a`,
          role: "assistant",
          content: res.answer,
          refundStatus: res.refund_status,
          waitingMessage: res.waiting_message,
        },
      ]);
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : "Failed to reach support assistant"
      );
    } finally {
      setSending(false);
    }
  }

  const isCustomerOrAdmin = authRole === "customer" || authRole === "admin";
  const prompts = isCustomerOrAdmin ? CUSTOMER_PROMPTS : STAFF_PROMPTS;

  return (
    <Drawer
      open={open}
      onClose={onClose}
      title="Customer Support"
      footer={
        authToken ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void sendMessage(input);
            }}
            className="flex gap-2"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                isCustomerOrAdmin
                  ? "Ask about your order or refund..."
                  : "Ask about store policies..."
              }
              className="flex-1 rounded-full border border-[#E5E7EB] bg-white px-4 py-2 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
            />
            <Button type="submit" disabled={sending || !input.trim()}>
              <Send size={14} />
            </Button>
          </form>
        ) : (
          <Button
            className="w-full"
            onClick={() => {
              onClose();
              onRequestCustomerLogin();
            }}
          >
            Sign in as Customer to Chat
          </Button>
        )
      }
    >
      {!authToken ? (
        <div className="rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] p-6 text-center">
          <Lock size={20} className="mx-auto text-[#2F4F4F]" />
          <h3 className="mt-2 font-editorial text-xl text-[#111827]">
            Sign in required
          </h3>
          <p className="mt-1 text-xs text-[#6B7280]">
            For security and order privacy, the support assistant requires an
            authenticated session. Only customers can inspect their own orders
            or request refunds.
          </p>
        </div>
      ) : (
        <>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <Badge tone={isCustomerOrAdmin ? "forest" : "amber"}>
              Role: {authRole}
              {!isCustomerOrAdmin ? " · Policy Q&A only" : ""}
            </Badge>
            {threadId && (
              <span className="font-mono text-[10px] text-[#6B7280]">
                {threadId.slice(0, 8)}
              </span>
            )}
          </div>

          {!isCustomerOrAdmin && (
            <p className="mb-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
              Only the customer who placed an order can request a refund.
              Delivery partners should use <strong>Report Issue</strong> in the
              Partner Portal.
            </p>
          )}

          <div className="mb-4 flex flex-wrap gap-1.5">
            {prompts.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => void sendMessage(q)}
                className="rounded-full border border-[#E5E7EB] bg-[#FAF9F6] px-3 py-1 text-xs text-[#111827] hover:border-[#2F4F4F] cursor-pointer"
              >
                {q}
              </button>
            ))}
          </div>

          <div className="space-y-3">
            {messages.map((m) => (
              <div
                key={m.id}
                className={`rounded-xl border px-4 py-3 text-sm leading-relaxed ${
                  m.role === "user"
                    ? "ml-6 border-[#2F4F4F]/20 bg-[#2F4F4F] text-white"
                    : "mr-4 border-[#E5E7EB] bg-[#FAF9F6] text-[#111827]"
                }`}
              >
                <div className="mb-1 flex items-center gap-2 text-[11px] opacity-75">
                  <MessageSquare size={11} />
                  <span>{m.role === "user" ? "You" : "Shoply Assistant"}</span>
                </div>
                <p className="whitespace-pre-wrap">{m.content}</p>
                {m.refundStatus === "pending_approval" && (
                  <div className="mt-2.5 flex items-center gap-2">
                    <Badge tone={statusTone("pending")}>
                      <Clock size={11} /> Pending Manager Approval
                    </Badge>
                  </div>
                )}
                {(m.refundStatus === "approved" ||
                  m.refundStatus === "rejected") && (
                  <div className="mt-2.5 flex items-center gap-2">
                    <Badge tone={statusTone(m.refundStatus)}>
                      {m.refundStatus}
                    </Badge>
                  </div>
                )}
              </div>
            ))}
            {sending && (
              <div className="mr-4 rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-4 py-3 text-xs text-[#6B7280]">
                Checking policies and order records...
              </div>
            )}
          </div>
        </>
      )}
    </Drawer>
  );
}
