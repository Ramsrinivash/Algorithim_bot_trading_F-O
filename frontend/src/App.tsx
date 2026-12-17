import { useEffect, useState } from "react";

interface DashboardState {
  mode: string;
  connected: boolean;
  daily_pnl: number;
  kill_switch: boolean;
  sl_points: number;
  target_points: number;
  lot_size: number;
  daily_loss_limit: number;
  signal: string | null;
  signal_reason: string;
  strike: string | null;
  range_high: number | null;
  range_low: number | null;
  vwap: number | null;
  trades: Array<{ symbol: string; side: string; entry: number; exit: number; pnl: number }>;
}

export default function App() {
  const [authed, setAuthed] = useState(false);
  const [password, setPassword] = useState("");
  const [loginErr, setLoginErr] = useState("");
  const [state, setState] = useState<DashboardState | null>(null);
  const [sl, setSl] = useState(10);
  const [target, setTarget] = useState(20);

  useEffect(() => {
    if (!authed) return;
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${window.location.host}/ws/dashboard`);
    ws.onmessage = (ev) => {
      const data: DashboardState = JSON.parse(ev.data);
      setState(data);
      setSl(data.sl_points);
      setTarget(data.target_points);
    };
    return () => ws.close();
  }, [authed]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password }),
    });
    if (!res.ok) {
      setLoginErr("Invalid password");
      return;
    }
    setAuthed(true);
  };

  const updateSlTarget = async (newSl: number, newTarget: number) => {
    setSl(newSl);
    setTarget(newTarget);
    const res = await fetch("/api/risk/sl-target", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sl_points: newSl, target_points: newTarget }),
    });
    if (res.ok) {
      const d = await res.json();
      setSl(d.sl_points);
      setTarget(d.target_points);
    }
  };

  const triggerKillSwitch = async () => {
    if (!window.confirm("Trigger KILL SWITCH? All paper positions will square off.")) return;
    await fetch("/api/kill-switch", { method: "POST" });
    setState((prev) => (prev ? { ...prev, kill_switch: true } : prev));
  };

  if (!authed) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4 bg-slate-950">
        <form onSubmit={handleLogin} className="w-full max-w-sm bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
          <h1 className="text-xl font-bold text-slate-100">Options Bot Login</h1>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Dashboard Password"
            className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
          />
          {loginErr && <p className="text-sm text-rose-400">{loginErr}</p>}
          <button type="submit" className="w-full py-2 rounded-lg bg-blue-600 hover:bg-blue-500 font-semibold">
            Login
          </button>
        </form>
      </div>
    );
  }

  const lotSize = state?.lot_size ?? 75;
  const maxSl = Math.max(1, Math.floor(((state?.daily_loss_limit ?? 1000) - 110) / lotSize));

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-4 max-w-5xl mx-auto space-y-4">
      <header className="flex flex-wrap items-center justify-between gap-3 bg-slate-900 border border-slate-800 rounded-xl p-4">
        <div className="flex items-center gap-3">
          <span className="px-3 py-1 rounded-full text-xs font-bold bg-blue-900 text-blue-200">PAPER</span>
          <span className={`text-xs font-medium ${state?.connected ? "text-emerald-400" : "text-rose-400"}`}>
            {state?.connected ? "WS Connected" : "Disconnected"}
          </span>
        </div>
        <div className="flex items-center gap-4">
          <div className="text-right">
            <div className="text-xs text-slate-400">Daily P&L</div>
            <div className={`text-lg font-bold ${(state?.daily_pnl ?? 0) >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
              ₹{state?.daily_pnl ?? 0}
            </div>
          </div>
          <button
            onClick={triggerKillSwitch}
            disabled={state?.kill_switch}
            className="px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 disabled:opacity-50 font-bold text-sm"
          >
            {state?.kill_switch ? "KILLED" : "KILL SWITCH"}
          </button>
        </div>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <section className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2">
          <h2 className="font-semibold text-slate-200">Range, VWAP & Signal</h2>
          <div className="text-sm text-slate-400">
            9:15–9:30 Range: {state?.range_low ?? "--"} – {state?.range_high ?? "--"} | VWAP: {state?.vwap ?? "--"}
          </div>
          <div className="text-sm">
            Signal: <span className="font-bold text-amber-300">{state?.signal ?? "NONE"}</span> | Strike:{" "}
            <span className="font-semibold">{state?.strike ?? "--"}</span>
          </div>
          <p className="text-xs text-slate-400">{state?.signal_reason}</p>
        </section>

        <section className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
          <h2 className="font-semibold text-slate-200">SL / Target (Clamped to Daily Limit)</h2>
          <div>
            <div className="flex justify-between text-xs mb-1">
              <span>SL: {sl} pts</span>
              <span className="text-rose-400">Expected Loss: ₹{(sl * lotSize).toFixed(0)}</span>
            </div>
            <input
              type="range"
              min={1}
              max={maxSl}
              value={sl}
              onChange={(e) => updateSlTarget(Number(e.target.value), target)}
              className="w-full"
            />
          </div>
          <div>
            <div className="flex justify-between text-xs mb-1">
              <span>Target: {target} pts</span>
              <span className="text-emerald-400">Expected Profit: ₹{(target * lotSize).toFixed(0)}</span>
            </div>
            <input
              type="range"
              min={5}
              max={60}
              value={target}
              onChange={(e) => updateSlTarget(sl, Number(e.target.value))}
              className="w-full"
            />
          </div>
        </section>
      </div>

      <section className="bg-slate-900 border border-slate-800 rounded-xl p-4 overflow-x-auto">
        <h2 className="font-semibold text-slate-200 mb-3">Trade History</h2>
        <table className="w-full text-sm text-left">
          <thead className="text-xs text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2">Symbol</th>
              <th className="py-2">Side</th>
              <th className="py-2">Entry</th>
              <th className="py-2">Exit</th>
              <th className="py-2">P&L</th>
            </tr>
          </thead>
          <tbody>
            {(state?.trades ?? []).map((t, i) => (
              <tr key={i} className="border-b border-slate-800/50">
                <td className="py-2">{t.symbol}</td>
                <td className="py-2">{t.side}</td>
                <td className="py-2">{t.entry}</td>
                <td className="py-2">{t.exit}</td>
                <td className={`py-2 font-semibold ${t.pnl >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                  ₹{t.pnl}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
