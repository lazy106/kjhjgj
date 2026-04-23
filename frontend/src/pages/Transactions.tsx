import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { API_URL, api, getToken, type Transaction } from "@/lib/api";
import { formatCurrency, formatDate } from "@/lib/format";

const CATEGORIES = [
  "Food & Dining",
  "Groceries",
  "Transport",
  "Travel",
  "Shopping",
  "Entertainment",
  "Utilities",
  "Rent & Housing",
  "Health",
  "Education",
  "Subscriptions",
  "Transfers",
  "Salary",
  "Investments",
  "Fees & Charges",
  "Cash",
  "Other",
  "Uncategorized",
];

export function Transactions() {
  const qc = useQueryClient();
  const [filter, setFilter] = useState("");
  const [category, setCategory] = useState<string>("");

  const q = useQuery<Transaction[]>({
    queryKey: ["transactions", category],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (category) params.set("category", category);
      const r = await api.get<Transaction[]>(
        `/transactions${params.toString() ? `?${params}` : ""}`
      );
      return r.data;
    },
  });

  const update = useMutation({
    mutationFn: async (vars: { id: number; patch: Partial<Transaction> }) => {
      const r = await api.patch<Transaction>(`/transactions/${vars.id}`, vars.patch);
      return r.data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["transactions"] });
      qc.invalidateQueries({ queryKey: ["insights"] });
    },
  });

  const filtered = useMemo(() => {
    const rows = q.data ?? [];
    if (!filter) return rows;
    const f = filter.toLowerCase();
    return rows.filter(
      (t) =>
        t.description.toLowerCase().includes(f) ||
        t.category.toLowerCase().includes(f)
    );
  }, [q.data, filter]);

  async function exportCsv() {
    const res = await fetch(`${API_URL}/api/v1/transactions/export.csv`, {
      headers: { Authorization: `Bearer ${getToken() ?? ""}` },
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "transactions.csv";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Transactions</h1>
          <p className="text-sm text-slate-500 mt-1">
            Edit categories and descriptions inline. Changes save automatically.
          </p>
        </div>
        <div className="flex items-end gap-3 flex-wrap">
          <div>
            <label className="label">Search</label>
            <input
              className="input w-56"
              placeholder="description or category"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            />
          </div>
          <div>
            <label className="label">Category</label>
            <select
              className="input w-48"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              <option value="">All</option>
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <button className="btn-secondary" onClick={exportCsv}>
            Export CSV
          </button>
        </div>
      </div>

      <div className="card p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-slate-500 border-b border-slate-200 bg-slate-50">
                <th className="py-3 px-4">Date</th>
                <th className="py-3 px-4">Description</th>
                <th className="py-3 px-4 text-right">Debit</th>
                <th className="py-3 px-4 text-right">Credit</th>
                <th className="py-3 px-4">Category</th>
              </tr>
            </thead>
            <tbody>
              {q.isLoading ? (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-slate-400">
                    Loading…
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-8 text-center text-slate-400">
                    No transactions. Upload a PDF to get started.
                  </td>
                </tr>
              ) : (
                filtered.map((t) => (
                  <tr key={t.id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="py-2 px-4 text-slate-700 whitespace-nowrap">
                      {formatDate(t.txn_date)}
                    </td>
                    <td className="py-2 px-4 text-slate-800 max-w-[480px]">
                      <EditableText
                        value={t.description}
                        onSave={(v) => update.mutate({ id: t.id, patch: { description: v } })}
                      />
                    </td>
                    <td className="py-2 px-4 text-right text-rose-500 whitespace-nowrap">
                      {Number(t.debit) > 0 ? formatCurrency(t.debit) : ""}
                    </td>
                    <td className="py-2 px-4 text-right text-mint-500 whitespace-nowrap">
                      {Number(t.credit) > 0 ? formatCurrency(t.credit) : ""}
                    </td>
                    <td className="py-2 px-4">
                      <select
                        className="input py-1 text-xs w-44"
                        value={t.category}
                        onChange={(e) =>
                          update.mutate({ id: t.id, patch: { category: e.target.value } })
                        }
                      >
                        {CATEGORIES.map((c) => (
                          <option key={c} value={c}>
                            {c}
                          </option>
                        ))}
                      </select>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function EditableText({
  value,
  onSave,
}: {
  value: string;
  onSave: (v: string) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [v, setV] = useState(value);

  if (!editing) {
    return (
      <button
        className="text-left hover:underline decoration-dotted"
        onClick={() => {
          setV(value);
          setEditing(true);
        }}
      >
        {value}
      </button>
    );
  }

  return (
    <input
      className="input py-1 text-sm"
      value={v}
      autoFocus
      onChange={(e) => setV(e.target.value)}
      onBlur={() => {
        if (v !== value && v.trim()) onSave(v.trim());
        setEditing(false);
      }}
      onKeyDown={(e) => {
        if (e.key === "Enter") {
          (e.target as HTMLInputElement).blur();
        } else if (e.key === "Escape") {
          setEditing(false);
        }
      }}
    />
  );
}
