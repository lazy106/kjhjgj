import { useQuery } from "@tanstack/react-query";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { api, type Insights } from "@/lib/api";
import { formatCurrency } from "@/lib/format";

const PIE_COLORS = [
  "#6366f1",
  "#10b981",
  "#f59e0b",
  "#ef4444",
  "#06b6d4",
  "#8b5cf6",
  "#ec4899",
  "#84cc16",
];

export function Dashboard() {
  const q = useQuery<Insights>({
    queryKey: ["insights"],
    queryFn: async () => (await api.get<Insights>("/insights")).data,
  });

  if (q.isLoading)
    return <div className="text-slate-500">Loading dashboard…</div>;

  if (q.error)
    return <div className="text-rose-500">Could not load insights.</div>;

  const data = q.data!;
  const total_debit = Number(data.total_debit);
  const total_credit = Number(data.total_credit);
  const net = Number(data.net);

  const pieData = data.top_categories.map((c) => ({
    name: c.category,
    value: Number(c.total),
  }));

  const barData = data.monthly.map((m) => ({
    month: m.month,
    Debit: Number(m.debit),
    Credit: Number(m.credit),
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Dashboard</h1>
        <p className="text-sm text-slate-500 mt-1">{data.summary}</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Kpi label="Total spent" value={formatCurrency(total_debit)} tone="rose" />
        <Kpi label="Total credited" value={formatCurrency(total_credit)} tone="mint" />
        <Kpi
          label="Net"
          value={formatCurrency(net)}
          tone={net >= 0 ? "mint" : "rose"}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <h2 className="font-semibold">Category breakdown</h2>
          <div className="h-72 mt-4">
            {pieData.length === 0 ? (
              <EmptyChart />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                  >
                    {pieData.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(v: number) => formatCurrency(v)} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
        <div className="card p-6">
          <h2 className="font-semibold">Monthly trends</h2>
          <div className="h-72 mt-4">
            {barData.length === 0 ? (
              <EmptyChart />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={barData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip formatter={(v: number) => formatCurrency(v)} />
                  <Legend />
                  <Bar dataKey="Debit" fill="#f43f5e" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="Credit" fill="#10b981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <h2 className="font-semibold">Top categories</h2>
          <ul className="mt-4 space-y-2 text-sm">
            {data.top_categories.slice(0, 6).map((c) => (
              <li
                key={c.category}
                className="flex items-center justify-between py-1 border-b border-slate-100 last:border-0"
              >
                <span className="text-slate-700">{c.category}</span>
                <span className="text-slate-900 font-medium">
                  {formatCurrency(c.total)}
                </span>
              </li>
            ))}
            {data.top_categories.length === 0 ? (
              <li className="text-slate-500">No data yet — upload a statement to get started.</li>
            ) : null}
          </ul>
        </div>
        <div className="card p-6">
          <h2 className="font-semibold">Recurring expenses</h2>
          <ul className="mt-4 space-y-2 text-sm">
            {data.recurring.slice(0, 6).map((r) => (
              <li
                key={r.description}
                className="flex items-center justify-between py-1 border-b border-slate-100 last:border-0"
              >
                <div>
                  <div className="text-slate-800 font-medium">{r.description}</div>
                  <div className="text-xs text-slate-500">
                    {r.category} · {r.occurrences}× on record
                  </div>
                </div>
                <span className="text-slate-900 font-medium">
                  {formatCurrency(r.avg_amount)}
                </span>
              </li>
            ))}
            {data.recurring.length === 0 ? (
              <li className="text-slate-500">No recurring patterns detected yet.</li>
            ) : null}
          </ul>
        </div>
      </div>
    </div>
  );
}

function Kpi({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone: "mint" | "rose";
}) {
  const color = tone === "mint" ? "text-mint-500" : "text-rose-500";
  return (
    <div className="card p-6">
      <div className="text-sm text-slate-500">{label}</div>
      <div className={`kpi mt-1 ${color}`}>{value}</div>
    </div>
  );
}

function EmptyChart() {
  return (
    <div className="h-full flex items-center justify-center text-slate-400 text-sm">
      Not enough data yet.
    </div>
  );
}
