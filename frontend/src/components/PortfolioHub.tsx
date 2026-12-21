import { useEffect, useState } from "react";

interface Props {
  token: string;
}

type PortfolioTab = "overview" | "open" | "closed" | "exposure" | "strategy" | "trades";

export default function PortfolioHub({ token }: Props) {
  const [tab, setTab] = useState<PortfolioTab>("overview");
  const [mode, setMode] = useState<"PAPER" | "LIVE">("PAPER");
  const [summary, setSummary] = useState<Record<string, any> | null>(null);
  const [positions, setPositions] = useState<any[]>([]);
  const [trades, setTrades] = useState<any[]>([]);
  const [strategies, setStrategies] = useState<any[]>([]);
  const [risk, setRisk] = useState<Record<string, any> | null>(null);
  const [error, setError] = useState<string | null>(null);

  const headers = { Authorization: `Bearer ${token}` };

  const loadData = async () => {
    try {
      setError(null);
      const [sRes, pRes, tRes, stRes, rRes] = await Promise.all([
        fetch(`/api/v1/portfolio/summary?mode=${mode}`, { headers }),
        fetch(`/api/v1/portfolio/positions?mode=${mode}`, { headers }),
        fetch(`/api/v1/portfolio/trades?mode=${mode}`, { headers }),
        fetch(`/api/v1/portfolio/strategy-breakdown?mode=${mode}`, { headers }),
        fetch(`/api/v1/portfolio/risk-overview?mode=${mode}`, { headers }),
      ]);
      if (sRes.ok) setSummary(await sRes.json());
      if (pRes.ok) setPositions((await pRes.json()).positions || []);
      if (tRes.ok) setTrades((await tRes.json()).trades || []);
      if (stRes.ok) setStrategies((await stRes.json()).strategies || []);
      if (rRes.ok) setRisk(await rRes.json());
    } catch (e: any) {
      setError(e?.message || "Failed to load portfolio data");
    }
  };

  useEffect(() => {
    loadData();
  }, [mode]);

  const exportCsv = async () => {
    const res = await fetch(`/api/v1/portfolio/export?mode=${mode}`, { headers });
    if (!res.ok) return;
    const data = await res.json();
    const blob = new Blob([data.content || ""], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `portfolio_${mode.toLowerCase()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const tabs: Array<{ id: PortfolioTab; label: string }> = [
    { id: "overview", label: "Portfolio Overview" },
    { id: "open", label: "Open Positions" },
    { id: "closed", label: "Closed Positions" },
    { id: "exposure", label: "Exposure Analysis" },
    { id: "strategy", label: "Strategy Breakdown" },
    { id: "trades", label: "Trade History" },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 bg-[#14171c] border border-zinc-800 rounded-xl p-4">
        <div>
          <h2 className="text-base font-bold text-white">Portfolio &amp; Position Analytics</h2>
          <p className="text-xs text-zinc-400">
            Isolated {mode} accounting — LIVE trading disabled.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-lg bg-zinc-900 border border-zinc-800 p-0.5 text-xs font-bold">
            {(["PAPER", "LIVE"] as const).map((m) => (
              <button
                key={m}
                onClick={() => m === "PAPER" && setMode(m)}
                disabled={m === "LIVE"}
                title={m === "LIVE" ? "LIVE mode requires Live Pilot authorization" : "PAPER mode"}
                className={`px-3 py-1 rounded-md transition ${
                  mode === m ? "bg-emerald-500 text-zinc-950" : "text-zinc-500 cursor-not-allowed"
                }`}
              >
                {m}
              </button>
            ))}
          </div>
          <button
            onClick={exportCsv}
            className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs text-zinc-200 font-semibold"
          >
            Export CSV
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-rose-900/30 border border-rose-700 text-rose-200 px-4 py-2 rounded-lg text-xs">
          {error}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2 border-b border-zinc-800 pb-2">
        {tabs.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
              tab === t.id
                ? "bg-amber-400 text-zinc-950"
                : "bg-zinc-900 text-zinc-400 hover:text-white border border-zinc-800"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {[
              { label: "Initial Capital", value: `₹${summary?.initial_capital ?? "0.00"}` },
              { label: "Available Capital", value: `₹${summary?.available_capital ?? "0.00"}` },
              { label: "Used Capital", value: `₹${summary?.used_capital ?? "0.00"}` },
              { label: "Total Net P&L", value: `₹${summary?.total_net_pnl ?? "0.00"}` },
              { label: "Realized P&L", value: `₹${summary?.realized_pnl ?? "0.00"}` },
              { label: "Unrealized P&L", value: `₹${summary?.unrealized_pnl ?? "0.00"}` },
              { label: "Return %", value: `${summary?.return_pct ?? "0.00"}%` },
              { label: "Utilization %", value: `${summary?.utilization_pct ?? "0.00"}%` },
            ].map((c) => (
              <div key={c.label} className="bg-[#14171c] border border-zinc-800 rounded-xl p-3">
                <div className="text-[11px] text-zinc-400">{c.label}</div>
                <div className="text-lg font-bold text-white mt-1">{c.value}</div>
              </div>
            ))}
          </div>
          <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 text-xs text-zinc-300 flex flex-wrap justify-between gap-2">
            <span>Daily Loss Limit: ₹{risk?.daily_loss_limit ?? "1000.00"} (Used: ₹{risk?.daily_loss_used ?? "0.00"})</span>
            <span>Max Open Positions: {risk?.max_open_positions ?? 3}</span>
            <span>Emergency Stop: {risk?.emergency_stop ? "ACTIVE" : "READY"}</span>
          </div>
        </div>
      )}

      {tab === "open" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4">
          {positions.length === 0 ? (
            <p className="text-xs text-zinc-500 text-center py-6">No open {mode} positions.</p>
          ) : (
            <table className="w-full text-left text-xs text-zinc-300">
              <thead className="text-zinc-400 border-b border-zinc-800">
                <tr>
                  <th className="py-2">Symbol</th>
                  <th className="py-2">Side</th>
                  <th className="py-2">Qty</th>
                  <th className="py-2">Fill Price</th>
                  <th className="py-2">Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {positions.map((p, idx) => (
                  <tr key={idx} className="border-b border-zinc-800/60">
                    <td className="py-2 font-semibold text-white">{p.symbol}</td>
                    <td className="py-2">{p.side}</td>
                    <td className="py-2">{p.quantity}</td>
                    <td className="py-2">₹{p.simulated_fill_price}</td>
                    <td className="py-2 text-zinc-400">{p.timestamp}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {tab === "closed" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-6 text-center text-xs text-zinc-500">
          No closed {mode} positions recorded yet.
        </div>
      )}

      {tab === "exposure" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-6 text-center text-xs text-zinc-500">
          No active instrument exposure in {mode} mode.
        </div>
      )}

      {tab === "strategy" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4">
          {strategies.length === 0 ? (
            <p className="text-xs text-zinc-500 text-center py-6">No strategy breakdown available for {mode} mode.</p>
          ) : (
            <table className="w-full text-left text-xs text-zinc-300">
              <thead className="text-zinc-400 border-b border-zinc-800">
                <tr>
                  <th className="py-2">Strategy</th>
                  <th className="py-2">Session</th>
                  <th className="py-2">Active Positions</th>
                  <th className="py-2">Net P&amp;L</th>
                </tr>
              </thead>
              <tbody>
                {strategies.map((s, idx) => (
                  <tr key={idx} className="border-b border-zinc-800/60">
                    <td className="py-2 font-semibold text-white">{s.strategy_id}</td>
                    <td className="py-2">{s.session_id}</td>
                    <td className="py-2">{s.active_positions}</td>
                    <td className="py-2">₹{s.net_pnl}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {tab === "trades" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4">
          {trades.length === 0 ? (
            <p className="text-xs text-zinc-500 text-center py-6">No {mode} trade history recorded yet.</p>
          ) : (
            <table className="w-full text-left text-xs text-zinc-300">
              <thead className="text-zinc-400 border-b border-zinc-800">
                <tr>
                  <th className="py-2">Symbol</th>
                  <th className="py-2">Side</th>
                  <th className="py-2">Qty</th>
                  <th className="py-2">Price</th>
                  <th className="py-2">Slippage</th>
                </tr>
              </thead>
              <tbody>
                {trades.map((t, idx) => (
                  <tr key={idx} className="border-b border-zinc-800/60">
                    <td className="py-2 font-semibold text-white">{t.symbol}</td>
                    <td className="py-2">{t.side}</td>
                    <td className="py-2">{t.quantity}</td>
                    <td className="py-2">₹{t.simulated_fill_price}</td>
                    <td className="py-2">{t.slippage_points}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
