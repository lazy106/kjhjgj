import axios from "axios";

export const API_URL =
  (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ||
  "http://localhost:8000";

export const api = axios.create({
  baseURL: `${API_URL}/api/v1`,
  headers: { "Content-Type": "application/json" },
});

const TOKEN_KEY = "et_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers = config.headers ?? {};
    (config.headers as Record<string, string>).Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err?.response?.status === 401) {
      setToken(null);
      if (typeof window !== "undefined" && !window.location.pathname.startsWith("/login")) {
        window.location.href = "/login";
      }
    }
    return Promise.reject(err);
  }
);

export interface Transaction {
  id: number;
  txn_date: string;
  description: string;
  debit: string;
  credit: string;
  category: string;
  notes: string | null;
  upload_id: number | null;
  created_at: string;
}

export interface UploadResponse {
  upload_id: number;
  filename: string;
  num_transactions: number;
  preview: Transaction[];
}

export interface Insights {
  total_debit: string;
  total_credit: string;
  net: string;
  top_categories: { category: string; total: string; count: number }[];
  monthly: { month: string; debit: string; credit: string }[];
  recurring: {
    description: string;
    category: string;
    avg_amount: string;
    occurrences: number;
  }[];
  suggestions: string[];
  summary: string;
}
