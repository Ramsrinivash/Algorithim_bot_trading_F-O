import { useEffect, useState } from "react";
import AdministrationOverviewView from "./components/AdministrationOverviewView";
import AlgoExecutionView from "./components/AlgoExecutionView";
import AngelOneConnectionView from "./components/AngelOneConnectionView";
import BacktestView from "./components/BacktestView";
import ConfirmModal from "./components/ConfirmModal";
import DashboardView from "./components/DashboardView";
import ForwardTestView from "./components/ForwardTestView";
import LivePilotView from "./components/LivePilotView";
import MarketWatchHub from "./components/MarketWatchHub";
import MobileBottomNav from "./components/MobileBottomNav";
import ModuleView from "./components/ModuleView";
import { NotificationItem } from "./components/NotificationPanel";
import OptionsChainView from "./components/OptionsChainView";
import OrderManagementView from "./components/OrderManagementView";
import PerformanceReportsView from "./components/PerformanceReportsView";
import PortfolioHub from "./components/PortfolioHub";
import RiskManagementHub from "./components/RiskManagementHub";
import SettingsView from "./components/SettingsView";
import { ShadowTradingView } from "./components/ShadowTradingView";
import Sidebar from "./components/Sidebar";
import StrategyBuilderView from "./components/StrategyBuilderView";
import SystemLogsView from "./components/SystemLogsView";
import SystemReadinessView from "./components/SystemReadinessView";
import TopBar from "./components/TopBar";
import TradingJournalView from "./components/TradingJournalView";

interface DashboardState {
  mode: string;
  connected: boolean;
  daily_pnl: number;
  kill_switch: boolean;
  sl_points: number;
  target_points: number;
  lot_size: number;
  daily_loss_limit: number;
  trades: Array<{ symbol: string; side: string; entry: number; exit: number; pnl: number }>;
  candles?: Array<{ time: number; open: number; high: number; low: number; close: number }>;
}

export default function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem("algo_token") || "");
  const [authed, setAuthed] = useState(() => Boolean(sessionStorage.getItem("algo_token")));
  const [authLoading, setAuthLoading] = useState(() => !sessionStorage.getItem("algo_token"));
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [loginErr, setLoginErr] = useState("");
  const [state, setState] = useState<DashboardState | null>(null);
  const [wsOpen, setWsOpen] = useState(false);
  const [sl, setSl] = useState(10);
  const [target, setTarget] = useState(20);
  const [activePage, setActivePage] = useState(() => {
    try {
      return localStorage.getItem("algo_active_page") || "Dashboard";
    } catch {
      return "Dashboard";
    }
  });
  useEffect(() => {
    try {
      localStorage.setItem("algo_active_page", activePage);
    } catch {}
  }, [activePage]);
  const [tradingMode, setTradingMode] = useState<"PAPER" | "LIVE">("PAPER");
  const [killModalOpen, setKillModalOpen] = useState(false);
  const [liveModalOpen, setLiveModalOpen] = useState(false);
  const [liveErr, setLiveErr] = useState("");
  const [liveAck, setLiveAck] = useState(false);
  const [collapsed, setCollapsed] = useState(() => {
    try {
      return localStorage.getItem("algo_sidebar_collapsed") === "true";
    } catch {
      return false;
    }
  });
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifications, setNotifications] = useState<NotificationItem[]>([
    {
      id: "init-1",
      title: "Paper Mode Active",
      detail: "Initial capital ₹50,000.00 isolated from live trading.",
      time: "IST",
      level: "info",
    },
  ]);

  useEffect(() => {
    if (token) return;
    if (sessionStorage.getItem("algo_logged_out") === "1") {
      setAuthLoading(false);
      return;
    }
    fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: "", totp: "" }),
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d?.token) {
          sessionStorage.setItem("algo_token", d.token);
          setToken(d.token);
          setAuthed(true);
        }
      })
      .catch(() => {})
      .finally(() => setAuthLoading(false));
  }, [token]);

  useEffect(() => {
    if (!authed || !token) return;
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`ws://127.0.0.1:8000/ws/dashboard?token=${encodeURIComponent(token)}`);
    ws.onopen = () => setWsOpen(true);
    ws.onclose = () => {
      setWsOpen(false);
    };
    ws.onmessage = (ev) => {
      const data: DashboardState = JSON.parse(ev.data);
      setState(data);
      setSl(data.sl_points);
      setTarget(data.target_points);
    };
    return () => ws.close();
  }, [authed, token]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginErr("");
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password, totp }),
    });
    if (!res.ok) {
      setLoginErr("Invalid password or 2FA code");
      return;
    }
    const data = await res.json();
    sessionStorage.setItem("algo_token", data.token);
    setToken(data.token);
    setAuthed(true);
  };

  const updateSlTarget = async (newSl: number, newTarget: number) => {
    setSl(newSl);
    setTarget(newTarget);
    const res = await fetch("/api/risk/sl-target", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ sl_points: newSl, target_points: newTarget }),
    });
    if (res.ok) {
      const d = await res.json();
      setSl(d.sl_points);
      setTarget(d.target_points);
    }
  };

  const executeKillSwitch = async () => {
    setKillModalOpen(false);
    await fetch("/api/kill-switch", {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
    setState((prev) => (prev ? { ...prev, kill_switch: true } : prev));
    setNotifications((prev) => [
      { id: String(Date.now()), title: "Kill Switch", detail: "All paper entries blocked.", time: "Now", level: "warn" },
      ...prev,
    ]);
  };

  const triggerKillSwitch = () => {
    setKillModalOpen(true);
  };

  if (authLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0B0D11] text-zinc-400 text-sm">
        Connecting to Algo F&O...
      </div>
    );
  }

  if (!authed) {
    return (
      <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-[#0B0D11] text-zinc-100">
        <div className="lg:col-span-5 flex flex-col justify-center p-8 sm:p-12 bg-[#12151C] border-r border-zinc-800">
          <div className="w-full max-w-sm mx-auto space-y-6">
            <div className="inline-flex items-center px-3 py-1.5 rounded bg-amber-400 text-zinc-950 font-extrabold text-sm">
              ALGO F&O
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">Welcome to Algo F&O</h1>
              <p className="text-sm text-zinc-400 mt-1">Institutional Paper Trading Terminal</p>
            </div>
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-zinc-400 mb-1.5">Admin Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter password"
                  className="w-full px-3.5 py-2.5 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100 focus:outline-none focus:border-amber-400"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-zinc-400 mb-1.5">2FA Code (6-digit TOTP)</label>
                <input
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  value={totp}
                  onChange={(e) => setTotp(e.target.value)}
                  placeholder="6-digit TOTP"
                  className="w-full px-3.5 py-2.5 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100 focus:outline-none focus:border-amber-400"
                />
              </div>
              {loginErr && <p className="text-sm text-rose-400">{loginErr}</p>}
              <button
                type="submit"
                className="w-full py-2.5 rounded-lg bg-amber-400 hover:bg-amber-300 text-zinc-950 font-bold transition"
              >
                Login
              </button>
            </form>
            <p className="text-xs text-zinc-500">PAPER Mode • Capital ₹50,000 • Asia/Kolkata</p>
          </div>
        </div>

        <div className="hidden lg:flex lg:col-span-7 items-center justify-center p-12 bg-gradient-to-br from-[#18221D] via-[#121619] to-[#0B0D11]">
          <div className="max-w-md bg-amber-50 text-zinc-900 rounded-2xl p-6 shadow-2xl space-y-2">
            <div className="text-xs font-bold uppercase tracking-wider text-amber-700">PAPER TRADING TERMINAL</div>
            <h2 className="text-lg font-bold">F&O Algo Trader</h2>
            <p className="text-sm text-zinc-700">
              20 integrated modules for strategy building, options chain, risk monitoring, backtesting, and paper execution.
            </p>
          </div>
        </div>
      </div>
    );
  }

  const lotSize = state?.lot_size ?? 75;
  const maxSl = Math.max(1, Math.floor(((state?.daily_loss_limit ?? 1000) - 110) / lotSize));

  return (
    <div className="min-h-screen bg-[#0B0D11] text-zinc-100">
      <Sidebar
        activePage={activePage}
        onSelect={setActivePage}
        collapsed={collapsed}
        onToggleCollapse={() => setCollapsed((c) => !c)}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className={`transition-all duration-200 ${collapsed ? "lg:pl-16" : "lg:pl-60"}`}>
        <TopBar
          pageTitle={activePage}
          tradingMode={tradingMode}
          wsConnected={wsOpen || Boolean(state?.connected) || (state?.candles?.length ?? 0) > 0}
          killSwitch={Boolean(state?.kill_switch)}
          notifications={notifications}
          onClearNotifications={() => setNotifications([])}
          onOpenMobileMenu={() => setMobileOpen(true)}
          onSelectPaper={async () => {
            const res = await fetch("/api/v1/trading-mode/paper", {
              method: "POST",
              headers: { Authorization: `Bearer ${token}` },
            });
            if (res.ok) setTradingMode("PAPER");
          }}
          onRequestLive={() => {
            setLiveErr("");
            setLiveAck(false);
            setLiveModalOpen(true);
          }}
          onKillSwitch={triggerKillSwitch}
          onLogout={() => {
            sessionStorage.setItem("algo_logged_out", "1");
            sessionStorage.removeItem("algo_token");
            setAuthed(false);
            setToken("");
          }}
        />

        <ConfirmModal
          open={killModalOpen}
          title="Trigger Emergency Kill Switch?"
          message="All open PAPER positions will be squared off and new entries will be blocked immediately."
          confirmLabel="Trigger Kill Switch"
          variant="danger"
          onCancel={() => setKillModalOpen(false)}
          onConfirm={executeKillSwitch}
        />

        {liveModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
            <div className="w-full max-w-md bg-[#12151C] border border-rose-800 rounded-2xl p-6 space-y-4">
              <h3 className="text-base font-bold text-rose-400">Authorize LIVE Trading Mode</h3>
              <p className="text-xs text-zinc-300">
                Real money will be at risk. Backend requires valid SmartAPI credentials, verified Static IP, and 2FA.
              </p>
              <label className="flex items-center gap-2 text-xs text-zinc-300">
                <input type="checkbox" checked={liveAck} onChange={(e) => setLiveAck(e.target.checked)} />
                I acknowledge real-money trading risk.
              </label>
              {liveErr && <p className="text-xs text-rose-400">{liveErr}</p>}
              <div className="flex justify-end gap-2">
                <button onClick={() => setLiveModalOpen(false)} className="px-3 py-1.5 rounded-lg bg-zinc-800 text-xs">
                  Cancel
                </button>
                <button
                  onClick={async () => {
                    const r1 = await fetch("/api/v1/trading-mode/request-live", {
                      method: "POST",
                      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
                      body: JSON.stringify({ password, totp, acknowledge_risk: liveAck }),
                    });
                    const d1 = await r1.json();
                    if (!r1.ok) {
                      setLiveErr(d1.detail || "Live authorization blocked");
                      return;
                    }
                    const r2 = await fetch("/api/v1/trading-mode/confirm-live", {
                      method: "POST",
                      headers: { Authorization: `Bearer ${token}` },
                    });
                    if (r2.ok) {
                      setTradingMode("LIVE");
                      setLiveModalOpen(false);
                    }
                  }}
                  className="px-4 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold"
                >
                  Authorize LIVE
                </button>
              </div>
            </div>
          </div>
        )}

        <main className="p-3 sm:p-6 pb-20 lg:pb-6 max-w-7xl mx-auto overflow-x-hidden">
          {activePage === "Dashboard" ? (
            <DashboardView
              token={token}
              realizedPnl={state?.daily_pnl ?? 0}
              unrealizedPnl={0}
              sl={sl}
              target={target}
              lotSize={lotSize}
              onUpdateSlTarget={updateSlTarget}
              trades={state?.trades ?? []}
              candles={state?.candles ?? []}
            />
          ) : activePage === "Market Watch" ? (
            <MarketWatchHub token={token} />
          ) : activePage === "Portfolio" ? (
            <PortfolioHub token={token} />
          ) : activePage === "Options Chain" ? (
            <OptionsChainView token={token} />
          ) : activePage === "Strategy Builder" ? (
            <StrategyBuilderView token={token} />
          ) : activePage === "Algo Execution" ? (
            <AlgoExecutionView token={token} />
          ) : activePage === "Risk Management" ? (
            <RiskManagementHub token={token} />
          ) : activePage === "Backtesting" || activePage === "Strategy Optimizer" ? (
            <BacktestView title={activePage} token={token} />
          ) : activePage === "Forward Testing" ? (
            <ForwardTestView token={token} />
          ) : activePage === "Trading Journal" ? (
            <TradingJournalView token={token} />
          ) : activePage === "Orders" ? (
            <OrderManagementView token={token} />
          ) : activePage === "Execution Quality" ? (
            <ShadowTradingView token={token} />
          ) : activePage === "Alerts & Notifications" ? (
            <ModuleView moduleName="Alerts" token={token} />
          ) : activePage === "Performance Reports" ? (
            <PerformanceReportsView token={token} />
          ) : activePage === "Administration Overview" ? (
            <AdministrationOverviewView token={token} />
          ) : activePage === "System Readiness" ? (
            <SystemReadinessView token={token} />
          ) : activePage === "Angel One Connection" ? (
            <AngelOneConnectionView token={token} />
          ) : activePage === "System Logs" ? (
            <SystemLogsView token={token} />
          ) : activePage === "Live Pilot" ? (
            <LivePilotView token={token} />
          ) : activePage === "Settings" ? (
            <SettingsView token={token} />
          ) : (
            <ModuleView moduleName={activePage} token={token} />
          )}
        </main>
        <MobileBottomNav
          activePage={activePage}
          onSelect={setActivePage}
          onOpenMore={() => setMobileOpen(true)}
        />
      </div>
    </div>
  );
}
