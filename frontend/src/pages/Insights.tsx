import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { api, type Insights as InsightsData } from "@/lib/api";
import { formatCurrency } from "@/lib/format";

export function Insights() {
  const q = useQuery<InsightsData>({
    queryKey: ["insights"],
    queryFn: async () => (await api.get<InsightsData>("/insights")).data,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Insights</h1>
        <p className="text-sm text-slate-500 mt-1">
          AI-generated observations and suggestions about your spending.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <h2 className="font-semibold">Summary</h2>
          <p className="text-sm text-slate-700 mt-2">{q.data?.summary ?? "Loading…"}</p>
          <div className="mt-4 grid grid-cols-3 gap-4 text-sm">
            <Stat label="Spent" value={formatCurrency(q.data?.total_debit ?? 0)} />
            <Stat label="Credited" value={formatCurrency(q.data?.total_credit ?? 0)} />
            <Stat label="Net" value={formatCurrency(q.data?.net ?? 0)} />
          </div>
        </div>
        <div className="card p-6">
          <h2 className="font-semibold">Savings suggestions</h2>
          <ul className="mt-3 space-y-2 text-sm text-slate-700 list-disc pl-5">
            {(q.data?.suggestions ?? []).map((s, i) => (
              <li key={i}>{s}</li>
            ))}
            {!q.isLoading && (q.data?.suggestions ?? []).length === 0 ? (
              <li className="text-slate-500 list-none pl-0">No suggestions available yet.</li>
            ) : null}
          </ul>
        </div>
      </div>

      <div className="card p-6">
        <h2 className="font-semibold">Recurring expenses</h2>
        {(q.data?.recurring ?? []).length === 0 ? (
          <p className="text-sm text-slate-500 mt-2">
            No recurring patterns detected yet. Upload more statements for better detection.
          </p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-200">
                  <th className="py-2 pr-4">Merchant</th>
                  <th className="py-2 pr-4">Category</th>
                  <th className="py-2 pr-4 text-right">Avg amount</th>
                  <th className="py-2 pr-4 text-right">Occurrences</th>
                </tr>
              </thead>
              <tbody>
                {(q.data?.recurring ?? []).map((r) => (
                  <tr key={r.description} className="border-b border-slate-100">
                    <td className="py-2 pr-4 text-slate-800">{r.description}</td>
                    <td className="py-2 pr-4 text-slate-600">{r.category}</td>
                    <td className="py-2 pr-4 text-right">{formatCurrency(r.avg_amount)}</td>
                    <td className="py-2 pr-4 text-right">{r.occurrences}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Chat />
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-slate-50 p-3">
      <div className="text-xs text-slate-500">{label}</div>
      <div className="text-base font-semibold text-slate-900 mt-0.5">{value}</div>
    </div>
  );
}

interface Message {
  role: "user" | "assistant";
  text: string;
}

function Chat() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      text: "Hi! Ask me anything about your spending — e.g. 'Where did I overspend last month?' or 'What are my biggest recurring charges?'",
    },
  ]);
  const [text, setText] = useState("");

  const ask = useMutation({
    mutationFn: async (message: string) => {
      const r = await api.post<{ reply: string }>("/chat", { message });
      return r.data.reply;
    },
    onSuccess: (reply) => {
      setMessages((m) => [...m, { role: "assistant", text: reply }]);
    },
    onError: () => {
      setMessages((m) => [
        ...m,
        { role: "assistant", text: "Sorry, I couldn't answer that right now." },
      ]);
    },
  });

  function send() {
    const t = text.trim();
    if (!t) return;
    setMessages((m) => [...m, { role: "user", text: t }]);
    setText("");
    ask.mutate(t);
  }

  return (
    <div className="card p-6">
      <h2 className="font-semibold">Ask about your spending</h2>
      <div className="mt-4 space-y-3 max-h-80 overflow-y-auto pr-2">
        {messages.map((m, i) => (
          <div
            key={i}
            className={`text-sm leading-relaxed ${
              m.role === "user" ? "text-right" : "text-left"
            }`}
          >
            <span
              className={`inline-block rounded-2xl px-3 py-2 ${
                m.role === "user"
                  ? "bg-accent-500 text-white"
                  : "bg-slate-100 text-slate-800"
              }`}
            >
              {m.text}
            </span>
          </div>
        ))}
        {ask.isPending ? (
          <div className="text-sm text-slate-500">Thinking…</div>
        ) : null}
      </div>
      <div className="mt-4 flex gap-2">
        <input
          className="input flex-1"
          placeholder="Type your question"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") send();
          }}
        />
        <button className="btn-primary" onClick={send} disabled={ask.isPending}>
          Send
        </button>
      </div>
    </div>
  );
}
