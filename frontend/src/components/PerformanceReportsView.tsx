import { useEffect, useState } from "react";

interface Props {
  token: string;
}

type ReportTab =
  | "overview"
  | "pnl"
  | "strategies"
  | "instruments"
  | "risk"
  | "quality"
  | "bfs"
  | "costs"
  | "journal";

export default function PerformanceReportsView({ token }: Props) {
  const [tab, setTab] = useState<ReportTab>("overview");
  const [mode, setMode] = useState<"PAPER" | "LIVE">("PAPER");
  const [rangeDays, setRangeDays] = useState(30);
  const [summary, setSummary] = useState<Record<string, any> | null>(null);
  const [bfs, setBfs] = useState<Record<string, any> | null>(null);
  const [journalRep, setJournalRep] = useState<Record<string, any> | null>(null);
  const [error, setError] = useState<string | null>(null);

  const headers = { Authorization: `Bearer ${token}` };

  const loadAll = async () => {
    try {
      setError(null);
      const [sRes, bRes, jRes] = await Promise.all([
        fetch(`/api/v1/reports/summary?mode=${mode}&range_days=${rangeDays}`, { headers }),
        fetch(`/api/v1/reports/backtest-forward-shadow`, { headers }),
        fetch(`/api/v1/reports/journal?mode=${mode}`, { headers }),
      ]);
      if (sRes.ok) setSummary(await sRes.json());
      if (bRes.ok) setBfs(await bRes.json());
      if (jRes.ok) setJournalRep(await jRes.json());
    } catch (e: any) {
      setError(e?.message || "Failed to load performance reports");
    }
  };

  useEffect(() => {
    loadAll();
  }, [mode, rangeDays]);

  const exportCsv = async () => {
    const res = await fetch(`/api/v1/reports/export?mode=${mode}`, { headers });
    if (!res.ok) return;
    const data = await res.json();
    const blob = new Blob([data.content || ""], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `performance_report_${mode.toLowerCase()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const tabs: Array<{ id: ReportTab; label: string }> = [
    { id: "overview", label: "Performance Overview" },
    { id: "pnl", label: "P&L Analysis" },
    { id: "strategies", label: "Strategy Reports" },
    { id: "instruments", label: "Instrument Reports" },
    { id: "risk", label: "Risk Reports" },
    { id: "quality", label: "Execution Quality" },
    { id: "bfs", label: "Backtest vs Forward vs Shadow" },
    { id: "costs", label: "Cost Analysis" },
    { id: "journal", label: "Journal Analytics" },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 bg-[#14171c] border border-zinc-800 rounded-xl p-4">
        <div>
          <h2 className="text-base font-bold text-white">Performance Reports &amp; Analytics</h2>
          <p className="text-xs text-zinc-400">
            Read-only analytics ({mode} mode — LIVE disabled).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={rangeDays}
            onChange={(e) => setRangeDays(Number(e.target.value))}
            className="bg-zinc-900 border border-zinc-800 rounded-lg px-2.5 py-1 text-xs text-white"
          >
            <option value={1}>Today</option>
            <option value={7}>Last 7 days</option>
            <option value={15}>Last 15 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>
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
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {[
            { label: "Total Net P&L", value: `₹${summary?.total_net_pnl ?? "0.00"}` },
            { label: "Realized P&L", value: `₹${summary?.realized_pnl ?? "0.00"}` },
            { label: "Unrealized P&L", value: `₹${summary?.unrealized_pnl ?? "0.00"}` },
            { label: "Total Trades", value: summary?.total_trades ?? 0 },
            { label: "Winning Trades", value: summary?.winning_trades ?? 0 },
            { label: "Losing Trades", value: summary?.losing_trades ?? 0 },
            { label: "Win Rate", value: `${summary?.win_rate_pct ?? "0.00"}%` },
            { label: "Profit Factor", value: summary?.profit_factor ?? "0.00" },
            { label: "Max Drawdown", value: `${summary?.max_drawdown_pct ?? "0.00"}%` },
            { label: "Avg Profit", value: `₹${summary?.avg_profit_per_trade ?? "0.00"}` },
            { label: "Avg Loss", value: `₹${summary?.avg_loss_per_trade ?? "0.00"}` },
            { label: "Trading Costs", value: `₹${summary?.total_trading_costs ?? "0.00"}` },
          ].map((c) => (
            <div key={c.label} className="bg-[#14171c] border border-zinc-800 rounded-xl p-3">
              <div className="text-[11px] text-zinc-400">{c.label}</div>
              <div className="text-lg font-bold text-white mt-1">{c.value}</div>
            </div>
          ))}
        </div>
      )}

      {tab === "bfs" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-2 text-xs text-zinc-300">
          <div className="text-amber-300 font-semibold">{bfs?.warning}</div>
          <div>Backtest Source: {bfs?.backtest?.source} ({bfs?.backtest?.status})</div>
          <div>Forward Test Source: {bfs?.forward_test?.source} ({bfs?.forward_test?.status})</div>
          <div>Shadow Source: {bfs?.shadow?.source} (Fills: {bfs?.shadow?.total_fills ?? 0})</div>
        </div>
      )}

      {tab === "journal" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
          <div>Reviewed Trades: <span className="text-white font-bold">{journalRep?.reviewed_trades ?? 0}</span></div>
          <div>Unreviewed Trades: <span className="text-white font-bold">{journalRep?.unreviewed_trades ?? 0}</span></div>
          <div>Daily Reviews: <span className="text-white font-bold">{journalRep?.daily_reviews_count ?? 0}</span></div>
          <div>Weekly Reviews: <span className="text-white font-bold">{journalRep?.weekly_reviews_count ?? 0}</span></div>
        </div>
      )}

      {tab !== "overview" && tab !== "bfs" && tab !== "journal" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-6 text-center text-xs text-zinc-500">
          No recorded {mode} data available for this report tab in the selected {rangeDays}-day window.
        </div>
      )}
    </div>
  );
}
