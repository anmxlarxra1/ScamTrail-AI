import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { Radar,
  BarChart3, Bot, History, Info, LayoutDashboard, Menu, Moon, ScanSearch, Sun, X, ShieldAlert,
} from "lucide-react";
import { Logo } from "./ui";
import { useTheme } from "../hooks/useTheme";
import { api } from "../services/api";

const NAV = [
  { to: "/scamtrail", label: "Check a message", icon: Radar },
  { to: "/model", label: "Model & evidence", icon: BarChart3 },
  { to: "/about", label: "About & Method", icon: Info },
  { to: "/analyze", label: "Classic analyzer", icon: ScanSearch, group: "Classic tools" },
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/history", label: "History", icon: History },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/assistant", label: "Safety tips (rule-based)", icon: Bot },
];

function BackendStatus() {
  const [h, setH] = useState(null);
  const [err, setErr] = useState(false);
  useEffect(() => {
    let alive = true;
    const check = () =>
      api.health()
        .then((d) => alive && (setH(d), setErr(false)))
        .catch(() => alive && setErr(true));
    check();
    // No fixed-interval polling: on a scale-to-zero cloud host it would keep the server (and its cost) awake.
    const onFocus = () => document.visibilityState === "visible" && check();
    document.addEventListener("visibilitychange", onFocus);
    return () => { alive = false; document.removeEventListener("visibilitychange", onFocus); };
  }, []);
  const ok = h && !err;
  const title = err ? "Backend unreachable" : h ? `API ${h.status} · model ${h.model_loaded ? "loaded" : "NOT loaded"}` : "Checking...";
  return (
    <div className="glass flex items-center gap-2 px-3 py-1.5 text-xs" title={title}>
      <span className={`h-2 w-2 rounded-full ${ok ? (h.model_loaded ? "bg-emerald-500" : "bg-amber-500") : err ? "bg-rose-500" : "bg-slate-400"} ${ok ? "animate-pulse" : ""}`} />
      <span className="hidden sm:inline">{err ? "API offline" : h ? "API online" : "Connecting"}</span>
    </div>
  );
}

function SidebarContent({ onNavigate }) {
  return (
    <div className="flex h-full flex-col">
      <div className="px-5 py-5"><Logo /></div>
      <nav className="flex-1 space-y-1 px-3">
        {NAV.map(({ to, label, icon: Icon, group }) => (
          <div key={to}>
          {group && <p className="eyebrow mt-5 mb-1 px-3">{group}</p>}
          <NavLink to={to} onClick={onNavigate}
            className={({ isActive }) =>
              `group flex items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? "bg-ink text-paper dark:bg-white/10 dark:text-white"
                  : "text-ink/70 hover:bg-ink/[0.05] hover:text-ink dark:text-white/60 dark:hover:bg-white/5 dark:hover:text-white"
              }`}>
            <Icon className="h-4.5 w-4.5 h-[18px] w-[18px]" />
            {label}
          </NavLink>
          </div>
        ))}
      </nav>
      <div className="m-3 rounded-md border-l-4 border-alarm bg-alarm/[0.06] p-4">
        <ShieldAlert className="mb-2 h-5 w-5 text-alarm" />
        <p className="text-xs font-semibold text-ink dark:text-white">Lost money to a job scam?</p>
        <p className="muted mt-1 text-xs">Call <b>1930</b> or report at cybercrime.gov.in immediately.</p>
      </div>
    </div>
  );
}

export default function Layout() {
  const { theme, toggle } = useTheme();
  const [open, setOpen] = useState(false);
  const loc = useLocation();
  useEffect(() => setOpen(false), [loc.pathname]);

  return (
    <div className="app-bg min-h-screen">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-paper-line bg-paper-deep dark:border-navy-700 dark:bg-navy-900 lg:block">
        <SidebarContent />
      </aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-black/50" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-72 animate-fade-up bg-paper-deep dark:bg-navy-900">
            <button className="absolute right-3 top-5 p-1" onClick={() => setOpen(false)} aria-label="Close menu"><X className="h-5 w-5" /></button>
            <SidebarContent onNavigate={() => setOpen(false)} />
          </aside>
        </div>
      )}

      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex items-center justify-between gap-3 border-b border-paper-line bg-paper/95 px-4 py-3 dark:border-navy-700 dark:bg-navy-950/95 md:px-8">
          <div className="flex items-center gap-3">
            <button className="btn-ghost p-2 lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu className="h-5 w-5" /></button>
            <div className="lg:hidden"><Logo compact /></div>
          </div>
          <div className="flex items-center gap-2">
            <BackendStatus />
            <Link to="/scamtrail" className="btn-primary hidden py-2 sm:inline-flex"><Radar className="h-4 w-4" /> Check a message</Link>
            <button className="btn-ghost p-2" onClick={toggle} aria-label="Toggle dark mode" title="Toggle theme">
              {theme === "dark" ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </button>
          </div>
        </header>
        <main className="mx-auto max-w-7xl px-4 py-6 md:px-8 md:py-8">
          <div key={loc.pathname} className="animate-fade-up"><Outlet /></div>
        </main>
      </div>
    </div>
  );
}
