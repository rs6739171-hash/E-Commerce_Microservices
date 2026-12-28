import { useState } from "react";
import { Clock, MessageSquare, Send } from "lucide-react";
import { toast } from "sonner";
import { api } from "../api/client";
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
}

const QUICK_PROMPTS = [
  "What is your return policy?",
  "Check order ORD-1002",
  "Request a refund for ORD-1002",
];

export function SupportChatDrawer({ open, onClose }: Props) {
  const [threadId, setThreadId] = useState<string | null>(() =>
    localStorage.getItem("shoply_support_thread_id")
  );
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Hello! I'm Shoply's Support Assistant. Share an order ID (e.g. ORD-1001) or ask about returns, shipping, or refunds.",
    },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  async function sendMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    setInput("");
    setMessages((prev) => [
      ...prev,
      { id: `${Date.now()}-u`, role: "user", content: trimmed },
    ]);
    setSending(true);
    try {
      const res = await api.assistantChat(trimmed, threadId);
      setThreadId(res.thread_id);
      localStorage.setItem("shoply_support_thread_id", res.thread_id);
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

  return (
    <Drawer
      open={open}
      onClose={onClose}
      title="Customer Support"
      footer={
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
            placeholder="Ask about an order or refund..."
            className="flex-1 rounded-full border border-[#E5E7EB] bg-white px-4 py-2 text-sm text-[#111827] focus:border-[#2F4F4F] focus:outline-none"
          />
          <Button type="submit" disabled={sending || !input.trim()}>
            <Send size={14} />
          </Button>
        </form>
      }
    >
      <div className="mb-4 flex flex-wrap gap-1.5">
        {QUICK_PROMPTS.map((q) => (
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
          </div>
        ))}
        {sending && (
          <div className="mr-4 rounded-xl border border-[#E5E7EB] bg-[#FAF9F6] px-4 py-3 text-xs text-[#6B7280]">
            Checking policies and order records...
          </div>
        )}
      </div>
    </Drawer>
  );
}
