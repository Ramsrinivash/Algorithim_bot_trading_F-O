import { useEffect, useState } from "react";

interface Props {
  token: string;
}

type JournalTab = "overview" | "trades" | "review" | "strategy" | "instrument" | "daily" | "weekly";

export default function TradingJournalView({ token }: Props) {
  const [tab, setTab] = useState<JournalTab>("overview");
  const [mode, setMode] = useState<"PAPER" | "LIVE">("PAPER");
  const [summary, setSummary] = useState<Record<string, any> | null>(null);
  const [trades, setTrades] = useState<any[]>([]);
  const [dailyReviews, setDailyReviews] = useState<any[]>([]);
  const [weeklyReviews, setWeeklyReviews] = useState<any[]>([]);
  const [dailyNotes, setDailyNotes] = useState("");
  const [weeklyNotes, setWeeklyNotes] = useState("");
  const [error, setError] = useState<string | null>(null);

  const headers = { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };

  const loadAll = async () => {
    try {
      setError(null);
      const [sRes, tRes, dRes, wRes] = await Promise.all([
        fetch(`/api/v1/journal/summary?mode=${mode}`, { headers }),
        fetch(`/api/v1/journal/trades?mode=${mode}`, { headers }),
        fetch(`/api/v1/journal/daily-reviews`, { headers }),
        fetch(`/api/v1/journal/weekly-reviews`, { headers }),
      ]);
      if (sRes.ok) setSummary(await sRes.json());
      if (tRes.ok) setTrades((await tRes.json()).trades || []);
      if (dRes.ok) setDailyReviews((await dRes.json()).reviews || []);
      if (wRes.ok) setWeeklyReviews((await wRes.json()).reviews || []);
    } catch (e: any) {
      setError(e?.message || "Failed to load journal");
    }
  };

  useEffect(() => {
    loadAll();
  }, [mode]);

  const exportCsv = async () => {
    const res = await fetch(`/api/v1/journal/export?mode=${mode}`, { headers });
    if (!res.ok) return;
    const data = await res.json();
    const blob = new Blob([data.content || ""], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `trading_journal_${mode.toLowerCase()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const tabs: Array<{ id: JournalTab; label: string }> = [
    { id: "overview", label: "Journal Overview" },
    { id: "trades", label: "All Trades" },
    { id: "review", label: "Trade Review" },
    { id: "strategy", label: "Strategy Analysis" },
    { id: "instrument", label: "Instrument Analysis" },
    { id: "daily", label: "Daily Review" },
    { id: "weekly", label: "Weekly Review" },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 bg-[#14171c] border border-zinc-800 rounded-xl p-4">
        <div>
          <h2 className="text-base font-bold text-white">Trading Journal &amp; Performance Review</h2>
          <p className="text-xs text-zinc-400">
            Isolated {mode} trade review &amp; discipline tracking — LIVE disabled.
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
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {[
            { label: "Total Trades", value: summary?.total_trades ?? 0 },
            { label: "Reviewed Trades", value: summary?.reviewed_trades ?? 0 },
            { label: "Unreviewed Trades", value: summary?.unreviewed_trades ?? 0 },
            { label: "Win Rate", value: `${summary?.win_rate_pct ?? "0.00"}%` },
            { label: "Net Realized P&L", value: `₹${summary?.net_realized_pnl ?? "0.00"}` },
            { label: "Winning Trades", value: summary?.winning_trades ?? 0 },
            { label: "Losing Trades", value: summary?.losing_trades ?? 0 },
            { label: "Mode", value: mode },
          ].map((c) => (
            <div key={c.label} className="bg-[#14171c] border border-zinc-800 rounded-xl p-3">
              <div className="text-[11px] text-zinc-400">{c.label}</div>
              <div className="text-lg font-bold text-white mt-1">{c.value}</div>
            </div>
          ))}
        </div>
      )}

      {(tab === "trades" || tab === "review") && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4">
          {trades.length === 0 ? (
            <p className="text-xs text-zinc-500 text-center py-6">
              No completed trades yet. Your journal will automatically populate when PAPER or SHADOW trades are completed.
            </p>
          ) : (
            <table className="w-full text-left text-xs text-zinc-300">
              <thead className="text-zinc-400 border-b border-zinc-800">
                <tr>
                  <th className="py-2">Trade ID</th>
                  <th className="py-2">Symbol</th>
                  <th className="py-2">Side</th>
                  <th className="py-2">Qty</th>
                  <th className="py-2">Price</th>
                  <th className="py-2">Reviewed</th>
                </tr>
              </thead>
              <tbody>
                {trades.map((t) => (
                  <tr key={t.trade_id} className="border-b border-zinc-800/60">
                    <td className="py-2 font-semibold text-white">{t.trade_id}</td>
                    <td className="py-2">{t.symbol}</td>
                    <td className="py-2">{t.side}</td>
                    <td className="py-2">{t.quantity}</td>
                    <td className="py-2">₹{t.entry_price}</td>
                    <td className="py-2">{t.reviewed ? "Yes" : "Pending"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {(tab === "strategy" || tab === "instrument") && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-6 text-center text-xs text-zinc-500">
          No completed {mode} trades available for {tab} analysis yet.
        </div>
      )}

      {tab === "daily" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-3">
          <div className="flex gap-2">
            <input
              value={dailyNotes}
              onChange={(e) => setDailyNotes(e.target.value)}
              placeholder="Write today's trading review notes..."
              className="flex-1 bg-zinc-900 border border-zinc-800 rounded-lg px-3 py-1.5 text-xs text-white"
            />
            <button
              onClick={async () => {
                if (!dailyNotes.trim()) return;
                await fetch("/api/v1/journal/daily-reviews", {
                  method: "POST",
                  headers,
                  body: JSON.stringify({ review_date: new Date().toISOString().slice(0, 10), notes: dailyNotes }),
                });
                setDailyNotes("");
                await loadAll();
              }}
              className="px-3 py-1.5 rounded-lg bg-amber-400 text-zinc-950 text-xs font-bold"
            >
              Save Daily Review
            </button>
          </div>
          {dailyReviews.map((r) => (
            <div key={r.id} className="p-2.5 rounded-lg bg-zinc-900 border border-zinc-800 text-xs text-zinc-300">
              <span className="text-amber-300 font-semibold">{r.review_date}:</span> {r.notes}
            </div>
          ))}
        </div>
      )}

      {tab === "weekly" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-3">
          <div className="flex gap-2">
            <input
              value={weeklyNotes}
              onChange={(e) => setWeeklyNotes(e.target.value)}
              placeholder="Write weekly review notes..."
              className="flex-1 bg-zinc-900 border border-zinc-800 rounded-lg px-3 py-1.5 text-xs text-white"
            />
            <button
              onClick={async () => {
                if (!weeklyNotes.trim()) return;
                await fetch("/api/v1/journal/weekly-reviews", {
                  method: "POST",
                  headers,
                  body: JSON.stringify({ week_label: "Current Week", notes: weeklyNotes }),
                });
                setWeeklyNotes("");
                await loadAll();
              }}
              className="px-3 py-1.5 rounded-lg bg-amber-400 text-zinc-950 text-xs font-bold"
            >
              Save Weekly Review
            </button>
          </div>
          {weeklyReviews.map((r) => (
            <div key={r.id} className="p-2.5 rounded-lg bg-zinc-900 border border-zinc-800 text-xs text-zinc-300">
              <span className="text-amber-300 font-semibold">{r.week_label}:</span> {r.notes}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
