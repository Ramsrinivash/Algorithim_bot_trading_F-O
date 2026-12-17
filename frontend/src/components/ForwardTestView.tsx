import { useEffect, useState } from "react";

export default function ForwardTestView({ token }: { token: string }) {
  const [summary, setSummary] = useState<any>(null);

  useEffect(() => {
    fetch("/api/v1/forward-test/summary", {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => setSummary(d))
      .catch(() => {});
  }, [token]);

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

      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 text-xs text-zinc-400">
        Forward testing runs strictly in <strong className="text-amber-400">PAPER</strong> mode on live market data. Non-trading days and data interruptions are recorded explicitly without fabricating results.
      </div>
    </div>
  );
}
