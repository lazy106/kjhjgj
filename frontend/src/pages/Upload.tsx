import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { api, type UploadResponse } from "@/lib/api";
import { formatCurrency, formatDate } from "@/lib/format";

export function Upload() {
  const nav = useNavigate();
  const qc = useQueryClient();
  const [file, setFile] = useState<File | null>(null);
  const [password, setPassword] = useState("");
  const [needsPassword, setNeedsPassword] = useState(false);
  const [result, setResult] = useState<UploadResponse | null>(null);

  const mutation = useMutation<UploadResponse, unknown, { file: File; password?: string }>({
    mutationFn: async ({ file, password }) => {
      const fd = new FormData();
      fd.append("file", file);
      if (password) fd.append("password", password);
      const r = await api.post<UploadResponse>("/upload", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return r.data;
    },
    onSuccess: (data) => {
      setResult(data);
      setNeedsPassword(false);
      qc.invalidateQueries({ queryKey: ["transactions"] });
      qc.invalidateQueries({ queryKey: ["insights"] });
    },
    onError: (e: unknown) => {
      const err = e as {
        response?: { status?: number; data?: { detail?: unknown } };
      };
      const detail = err?.response?.data?.detail;
      if (
        err?.response?.status === 401 &&
        typeof detail === "object" &&
        detail !== null &&
        (detail as { code?: string }).code === "password_required"
      ) {
        setNeedsPassword(true);
      }
    },
  });

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    mutation.mutate({ file, password: password || undefined });
  }

  const err = mutation.error as
    | { response?: { status?: number; data?: { detail?: unknown } } }
    | null;
  const errMsg =
    typeof err?.response?.data?.detail === "string"
      ? (err.response.data.detail as string)
      : err
      ? "Upload failed. Please try again."
      : null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Upload bank statement</h1>
        <p className="text-sm text-slate-500 mt-1">
          We support password-protected PDFs. We parse dates, descriptions, debits and credits, and
          auto-categorize each transaction.
        </p>
      </div>

      <form onSubmit={onSubmit} className="card p-6 max-w-2xl space-y-4">
        <div>
          <label className="label">PDF file</label>
          <input
            type="file"
            accept="application/pdf"
            onChange={(e) => {
              setFile(e.target.files?.[0] ?? null);
              setResult(null);
              setNeedsPassword(false);
              setPassword("");
            }}
            className="block w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-accent-500 file:text-white file:px-3 file:py-2 file:text-sm file:font-medium hover:file:bg-accent-400"
            required
          />
          {file ? (
            <p className="text-xs text-slate-500 mt-2">
              {file.name} · {(file.size / 1024 / 1024).toFixed(2)} MB
            </p>
          ) : null}
        </div>
        {needsPassword ? (
          <div>
            <label className="label">PDF password</label>
            <input
              type="password"
              className="input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoFocus
              required
            />
            <p className="text-xs text-slate-500 mt-1">
              This PDF is encrypted. Enter the password your bank sent you.
            </p>
          </div>
        ) : null}
        {errMsg ? <div className="text-sm text-rose-500">{errMsg}</div> : null}
        <div className="flex gap-3">
          <button className="btn-primary" disabled={!file || mutation.isPending}>
            {mutation.isPending ? "Uploading…" : "Upload & extract"}
          </button>
          {result ? (
            <button
              type="button"
              className="btn-secondary"
              onClick={() => nav("/transactions")}
            >
              View all transactions
            </button>
          ) : null}
        </div>
      </form>

      {result ? (
        <div className="card p-6">
          <h2 className="text-lg font-semibold">
            Extracted {result.num_transactions} transactions from {result.filename}
          </h2>
          <div className="mt-4 overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-200">
                  <th className="py-2 pr-4">Date</th>
                  <th className="py-2 pr-4">Description</th>
                  <th className="py-2 pr-4 text-right">Debit</th>
                  <th className="py-2 pr-4 text-right">Credit</th>
                  <th className="py-2 pr-4">Category</th>
                </tr>
              </thead>
              <tbody>
                {result.preview.map((t) => (
                  <tr key={t.id} className="border-b border-slate-100">
                    <td className="py-2 pr-4 text-slate-700">{formatDate(t.txn_date)}</td>
                    <td className="py-2 pr-4 text-slate-800 max-w-[420px] truncate">
                      {t.description}
                    </td>
                    <td className="py-2 pr-4 text-right text-rose-500">
                      {Number(t.debit) > 0 ? formatCurrency(t.debit) : ""}
                    </td>
                    <td className="py-2 pr-4 text-right text-mint-500">
                      {Number(t.credit) > 0 ? formatCurrency(t.credit) : ""}
                    </td>
                    <td className="py-2 pr-4">
                      <span className="inline-flex items-center rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                        {t.category}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </div>
  );
}
