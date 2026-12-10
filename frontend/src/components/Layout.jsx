import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { Radar,
  BarChart3, Bot, History, Info, LayoutDashboard, Menu, Moon, ScanSearch, Sun, X, ShieldAlert,
} from "lucide-react";
import { Logo } from "./ui";
import { useTheme } from "../hooks/useTheme";
import { api } from "../services/api";

const NAV = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/scamtrail", label: "ScamTrail (AI model)", icon: Radar },
  { to: "/analyze", label: "Job Analyzer", icon: ScanSearch },
  { to: "/history", label: "History", icon: History },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/assistant", label: "AI Assistant", icon: Bot },
  { to: "/about", label: "About & Method", icon: Info },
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
    const t = setInterval(check, 30000);
    return () => { alive = false; clearInterval(t); };
  }, []);
  const ok = h && !err;
  const title = err ? "Backend unreachable" : h ? `API ${h.status} · model ${h.model_loaded ? "loaded" : "NOT loaded"}` : "Checking...";
  return (
    <div className="glass flex items-center gap-2 px-3 py-1.5 text-xs" title={title}>
      <span className={`h-2 w-2 rounded-full ${ok ? (h.model_loaded ? "bg-emerald-500" : "bg-amber-500") : err ? "bg-rose-500" : "bg-slate-400"} ${ok ? "animate-pulse" : ""}`} />
      <span className="hidden sm:inline">{err ? "API offline" : h ? (h.model_loaded ? "AI model online" : "Rules only") : "Connecting"}</span>
    </div>
  );
}

function SidebarContent({ onNavigate }) {
  return (
    <div className="flex h-full flex-col">
      <div className="px-5 py-5"><Logo /></div>
      <nav className="flex-1 space-y-1 px-3">
        {NAV.map(({ to, label, icon: Icon }) => (
          <NavLink key={to} to={to} onClick={onNavigate}
            className={({ isActive }) =>
              `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? "bg-gradient-to-r from-brand-purple/20 to-brand-blue/10 text-slate-900 ring-1 ring-brand-purple/30 dark:text-white"
                  : "text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-white/5 dark:hover:text-white"
              }`}>
            <Icon className="h-4.5 w-4.5 h-[18px] w-[18px]" />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="m-3 rounded-2xl border border-brand-purple/20 bg-gradient-to-br from-brand-purple/15 to-brand-blue/5 p-4">
        <ShieldAlert className="mb-2 h-5 w-5 text-brand-purple" />
        <p className="text-xs font-semibold text-slate-900 dark:text-white">Lost money to a job scam?</p>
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
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-slate-200 bg-white/70 backdrop-blur-xl dark:border-white/5 dark:bg-navy-900/60 lg:block">
        <SidebarContent />
      </aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-black/50" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-72 animate-fade-up bg-white dark:bg-navy-900">
            <button className="absolute right-3 top-5 p-1" onClick={() => setOpen(false)} aria-label="Close menu"><X className="h-5 w-5" /></button>
            <SidebarContent onNavigate={() => setOpen(false)} />
          </aside>
        </div>
      )}

      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex items-center justify-between gap-3 border-b border-slate-200 bg-slate-50/70 px-4 py-3 backdrop-blur-xl dark:border-white/5 dark:bg-navy-950/60 md:px-8">
          <div className="flex items-center gap-3">
            <button className="btn-ghost p-2 lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu className="h-5 w-5" /></button>
            <div className="lg:hidden"><Logo compact /></div>
          </div>
          <div className="flex items-center gap-2">
            <BackendStatus />
            <Link to="/analyze" className="btn-primary hidden py-2 sm:inline-flex"><ScanSearch className="h-4 w-4" /> Analyze job</Link>
            <button className="btn-ghost p-2" onClick={toggle} aria-label="Toggle dark mode" title="Toggle theme">
              {theme === "dark" ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </button>
          </div>
        </header>
        <main className="mx-auto max-w-7xl px-4 py-6 md:px-8 md:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
