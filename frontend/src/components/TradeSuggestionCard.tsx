import { useEffect, useState } from "react";

interface Props {
  token: string;
}

export default function TradeSuggestionCard({ token }: Props) {
  const [suggestion, setSuggestion] = useState<any>(null);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const headers = { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };

  const load = async () => {
    const res = await fetch("/api/v1/trade-suggestions/active", { headers });
    if (res.ok) {
      const d = await res.json();
      setSuggestion(d.suggestion || null);
    }
  };

  useEffect(() => {
    load();
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, [token]);

  useEffect(() => {
    if (!suggestion || suggestion.status !== "PENDING") {
      setSecondsLeft(0);
      return;
    }
    const tick = () => {
      const diff = Math.max(0, Math.floor((new Date(suggestion.expires_at).getTime() - Date.now()) / 1000));
      setSecondsLeft(diff);
      if (diff === 0) load();
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [suggestion]);

  const approve = async (lots: number) => {
    setError(null);
    setMsg(null);
    const res = await fetch(`/api/v1/trade-suggestions/${suggestion.id}/approve`, {
      method: "POST",
      headers,
      body: JSON.stringify({ lots }),
    });
    const d = await res.json().catch(() => ({}));
    if (!res.ok) {
      setError(d.detail || "Approval blocked");
      return;
    }
    setSuggestion(d.suggestion);
    setMsg(`Approved ${lots} lot(s) in PAPER mode.`);
  };

  if (!suggestion) {
    return (
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-2 text-xs">
        <div>
          <h3 className="text-sm font-semibold text-amber-400">Trade Suggestion Card (PAPER)</h3>
          <p className="text-zinc-500 mt-0.5">No active signal yet. Scenario only. Not a prediction or guarantee</p>
        </div>
        <span className="px-2.5 py-1 rounded bg-zinc-900 border border-zinc-800 text-zinc-400">Waiting for signal</span>
      </div>
    );
  }

  return (
    <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-white">
            {suggestion.symbol} {suggestion.strike} {suggestion.option_type} ({suggestion.expiry})
          </h3>
          <p className="text-zinc-400">
            Entry: ₹{suggestion.entry_price} • SL: ₹{suggestion.stop_loss} • Target: ₹{suggestion.target}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="px-2.5 py-1 rounded bg-zinc-900 border border-zinc-700 text-amber-300 font-bold">
            Checklist Score: {suggestion.checklist_score}
          </span>
          <span
            className={`px-2.5 py-1 rounded font-bold ${
              suggestion.status === "APPROVED"
                ? "bg-emerald-900/50 text-emerald-300"
                : suggestion.status === "SKIPPED"
                ? "bg-zinc-800 text-zinc-400"
                : "bg-amber-400 text-zinc-950"
            }`}
          >
            {suggestion.status === "PENDING" ? `PENDING (${secondsLeft}s)` : suggestion.status}
          </span>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {(suggestion.rules || []).map((r: any) => (
          <span
            key={r.name}
            title={r.detail}
            className={`px-2 py-0.5 rounded border text-[11px] font-semibold ${
              r.passed
                ? "bg-emerald-950/50 text-emerald-300 border-emerald-700/60"
                : "bg-rose-950/50 text-rose-300 border-rose-700/60"
            }`}
          >
            {r.name}: {r.passed ? "PASS" : "FAIL"}
          </span>
        ))}
      </div>

      {msg && <div className="text-emerald-400 font-semibold">{msg}</div>}
      {error && <div className="text-rose-400 font-semibold">{error}</div>}

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead className="text-zinc-400 border-b border-zinc-800">
            <tr>
              <th className="py-1.5">Lots (Qty)</th>
              <th className="py-1.5">Gross Loss / Profit</th>
              <th className="py-1.5">Est. Charges &amp; Slippage</th>
              <th className="py-1.5">Net Loss / Profit</th>
              <th className="py-1.5">R:R</th>
              <th className="py-1.5">Action</th>
            </tr>
          </thead>
          <tbody>
            {(suggestion.lot_table || []).map((row: any) => (
              <tr key={row.lots} className="border-b border-zinc-800/60">
                <td className="py-2 font-semibold text-white">
                  {row.lots} ({row.quantity})
                </td>
                <td className="py-2">
                  <span className="text-rose-400">-₹{row.gross_loss_sl}</span> /{" "}
                  <span className="text-emerald-400">+₹{row.gross_profit_target}</span>
                </td>
                <td className="py-2 text-zinc-300">₹{row.charges?.total_cost}</td>
                <td className="py-2">
                  <span className="text-rose-400">-₹{row.net_loss_sl}</span> /{" "}
                  <span className="text-emerald-400">+₹{row.net_profit_target}</span>
                </td>
                <td className="py-2 text-zinc-200">1:{row.risk_reward_ratio}</td>
                <td className="py-2">
                  {row.status === "BLOCKED" ? (
                    <span className="px-2 py-0.5 rounded bg-rose-900/50 text-rose-300 text-[10px] font-bold" title={row.block_reason}>
                      BLOCKED
                    </span>
                  ) : suggestion.status === "PENDING" ? (
                    <button
                      onClick={() => approve(row.lots)}
                      className="px-2.5 py-1 rounded bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-[11px]"
                    >
                      Approve
                    </button>
                  ) : (
                    <span className="text-zinc-500">—</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="text-[11px] text-zinc-400 italic">{suggestion.disclaimer}</p>
    </div>
  );
}
