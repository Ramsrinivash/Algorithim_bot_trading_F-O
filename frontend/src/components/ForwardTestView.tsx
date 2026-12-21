import { useEffect, useState } from "react";

export default function ForwardTestView({ token }: { token: string }) {
  const [summary, setSummary] = useState<any>(null);
  const [tests, setTests] = useState<any[]>([]);
  const [strategyName, setStrategyName] = useState("ORB + VWAP");
  const [underlying, setUnderlying] = useState("NIFTY");
  const [days, setDays] = useState(30);

  const headers = { "Content-Type": "application/json", Authorization: `Bearer ${token}` };

  const loadAll = async () => {
    const [sRes, lRes] = await Promise.all([
      fetch("/api/v1/forward-test/summary", { headers }),
      fetch("/api/v1/forward-test", { headers }),
    ]);
    if (sRes.ok) setSummary(await sRes.json());
    if (lRes.ok) setTests((await lRes.json()).items || []);
  };

  useEffect(() => {
    loadAll();
  }, [token]);

  const createTest = async () => {
    const res = await fetch("/api/v1/forward-test", {
      method: "POST",
      headers,
      body: JSON.stringify({ strategy_name: strategyName, underlying, duration_days: days }),
    });
    if (res.ok) loadAll();
  };

  const lifecycle = async (fid: string, action: "start" | "pause" | "resume" | "stop") => {
    if (action === "stop" && !window.confirm("Stop this forward test?")) return;
    await fetch(`/api/v1/forward-test/${fid}/${action}`, { method: "POST", headers });
    loadAll();
  };

  const exportCsv = async (fid: string) => {
    const res = await fetch(`/api/v1/forward-test/${fid}/export`, { headers });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${fid}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">30-Day Progress</div>
          <div className="text-xl font-bold text-amber-400 mt-1">
            {summary?.trading_days_completed ?? 0} / {summary?.target_days ?? 30} Days
          </div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Current Virtual Capital</div>
          <div className="text-xl font-bold text-zinc-100 mt-1">₹{summary?.current_capital ?? "50000.00"}</div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Cumulative Net P&L</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">₹{summary?.cumulative_net_pnl ?? "0.00"}</div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Risk Violations / Interruptions</div>
          <div className="text-xl font-bold text-zinc-100 mt-1">
            {summary?.risk_violations ?? 0} / {summary?.data_interruptions ?? 0}
          </div>
        </div>
      </div>

      {/* Create Forward Test */}
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 flex flex-wrap gap-2 text-xs">
        <input value={strategyName} onChange={(e) => setStrategyName(e.target.value)} className="px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
        <select value={underlying} onChange={(e) => setUnderlying(e.target.value)} className="px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100">
          <option value="NIFTY">NIFTY</option>
          <option value="BANKNIFTY">BANKNIFTY</option>
          <option value="SENSEX">SENSEX</option>
        </select>
        <input type="number" value={days} onChange={(e) => setDays(Number(e.target.value))} className="w-24 px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
        <button onClick={createTest} className="px-4 py-2 rounded-lg bg-amber-400 hover:bg-amber-300 text-zinc-950 font-bold">
          + New Forward Test
        </button>
      </div>

      {/* Forward Tests Table */}
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="text-zinc-400 border-b border-zinc-800">
            <tr>
              <th className="py-2">ID</th>
              <th className="py-2">Strategy</th>
              <th className="py-2">Underlying</th>
              <th className="py-2">Capital</th>
              <th className="py-2">Status</th>
              <th className="py-2 text-right">Controls</th>
            </tr>
          </thead>
          <tbody>
            {tests.length === 0 ? (
              <tr>
                <td colSpan={6} className="py-6 text-center text-zinc-500">No forward tests created yet.</td>
              </tr>
            ) : (
              tests.map((t) => (
                <tr key={t.id} className="border-b border-zinc-800/60">
                  <td className="py-2 font-mono">{t.id}</td>
                  <td className="py-2 font-semibold">{t.strategy_name}</td>
                  <td className="py-2">{t.underlying}</td>
                  <td className="py-2">₹{t.current_capital}</td>
                  <td className="py-2 font-bold text-amber-400">{t.status}</td>
                  <td className="py-2 text-right space-x-1.5">
                    {t.status !== "RUNNING" && <button onClick={() => lifecycle(t.id, t.status === "PAUSED" ? "resume" : "start")} className="px-2 py-0.5 rounded bg-emerald-600 text-white">Start</button>}
                    {t.status === "RUNNING" && <button onClick={() => lifecycle(t.id, "pause")} className="px-2 py-0.5 rounded bg-amber-600 text-white">Pause</button>}
                    {t.status !== "STOPPED" && <button onClick={() => lifecycle(t.id, "stop")} className="px-2 py-0.5 rounded bg-rose-600 text-white">Stop</button>}
                    <button onClick={() => exportCsv(t.id)} className="px-2 py-0.5 rounded bg-zinc-800 text-zinc-300">CSV</button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
