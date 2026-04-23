import { NavLink, Outlet } from "react-router-dom";

import { useAuth } from "@/lib/auth";

const NAV = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/upload", label: "Upload" },
  { to: "/transactions", label: "Transactions" },
  { to: "/insights", label: "Insights" },
];

export function Layout() {
  const { user, logout } = useAuth();
  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900">
      <aside className="w-60 bg-ink-950 text-slate-100 flex flex-col">
        <div className="px-5 py-6 border-b border-ink-800">
          <div className="text-lg font-semibold tracking-tight">Expense Tracker</div>
          <div className="text-xs text-slate-400 mt-1">AI-powered spending insights</div>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              className={({ isActive }) =>
                [
                  "block px-3 py-2 rounded-lg text-sm font-medium transition-colors",
                  isActive
                    ? "bg-ink-700 text-white"
                    : "text-slate-300 hover:bg-ink-800 hover:text-white",
                ].join(" ")
              }
            >
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="px-3 py-4 border-t border-ink-800 text-xs text-slate-400">
          <div className="truncate">{user?.email ?? "—"}</div>
          <button
            onClick={logout}
            className="mt-2 w-full rounded-lg bg-ink-800 hover:bg-ink-700 text-white text-sm py-1.5"
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="flex-1 min-w-0">
        <div className="px-8 py-8 max-w-7xl mx-auto">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
