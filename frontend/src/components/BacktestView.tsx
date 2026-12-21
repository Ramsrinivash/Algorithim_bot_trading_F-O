import { useState } from "react";

export default function BacktestView({ title, token }: { title: string; token: string }) {
  const [underlying, setUnderlying] = useState("NIFTY");
  const [startDate, setStartDate] = useState("2026-12-01");
  const [endDate, setEndDate] = useState("2026-12-18");
  const [slippage, setSlippage] = useState(1.5);
  const [report, setReport] = useState<any>(null);
  const [error, setError] = useState("");

  const runBacktest = async () => {
    setError("");
    const res = await fetch("/api/v1/backtest/run", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        underlying,
        start_date: startDate,
        end_date: endDate,
        slippage_points: slippage,
      }),
    });
    const d = await res.json();
    if (!res.ok) {
      setError(d.detail || "Backtest failed");
      return;
    }
    setReport(d);
  };

  const exportCsv = async () => {
    if (!report?.id) return;
    const res = await fetch(`/api/v1/backtest/${report.id}/export`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${report.id}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-bold text-amber-400">{title}</h2>
        <span className="text-xs text-zinc-400">In-Sample / Out-of-Sample • No Look-Ahead</span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
        <select value={underlying} onChange={(e) => setUnderlying(e.target.value)} className="px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100">
          <option value="NIFTY">NIFTY</option>
          <option value="BANKNIFTY">BANKNIFTY</option>
          <option value="SENSEX">SENSEX</option>
        </select>
        <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} className="px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
        <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} className="px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
        <input type="number" step="0.5" value={slippage} onChange={(e) => setSlippage(Number(e.target.value))} placeholder="Slippage pts" className="px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
        <button onClick={runBacktest} className="px-4 py-2 rounded-lg bg-amber-400 hover:bg-amber-300 text-zinc-950 font-bold">
          Run Backtest
        </button>
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-950/50 border border-rose-800 text-xs text-rose-300">{error}</div>}
      {report?.data_warning && (
        <div className="p-3 rounded-lg bg-amber-950/40 border border-amber-800 text-xs text-amber-300">
          {report.data_warning}
        </div>
      )}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
        <div className="p-3 rounded-lg bg-[#181B24]">
          <div className="text-zinc-500">Net P&L</div>
          <div className="font-bold text-zinc-200 mt-1">₹{report?.net_pnl ?? "0.00"}</div>
        </div>
        <div className="p-3 rounded-lg bg-[#181B24]">
          <div className="text-zinc-500">Win Rate</div>
          <div className="font-bold text-zinc-200 mt-1">{report ? `${report.win_rate}%` : "--%"}</div>
        </div>
        <div className="p-3 rounded-lg bg-[#181B24]">
          <div className="text-zinc-500">Profit Factor</div>
          <div className="font-bold text-zinc-200 mt-1">{report?.profit_factor ?? "N/A"}</div>
        </div>
        <div className="p-3 rounded-lg bg-[#181B24]">
          <div className="text-zinc-500">Max Drawdown</div>
          <div className="font-bold text-zinc-200 mt-1">₹{report?.max_drawdown ?? "0.00"}</div>
        </div>
      </div>

      {report?.id && (
        <button onClick={exportCsv} className="px-3 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-xs text-amber-400 font-semibold">
          Export Backtest CSV
        </button>
      )}
    </div>
  );
}
