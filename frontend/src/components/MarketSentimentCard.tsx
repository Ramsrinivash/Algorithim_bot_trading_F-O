interface IndexItem {
  symbol?: string;
  name?: string;
  label?: string;
  ltp?: number | string | null;
  change_pct?: number | string | null;
  pct_change?: number | string | null;
  oi_change_pct?: number | string | null;
  market_cycle?: string | null;
}

const DEFAULT_NAMES = ["NIFTY 50", "BANKNIFTY", "FINNIFTY", "SENSEX", "MIDCPNIFTY", "NIFTYNXT50"];

function getStrikeStep(symbol: string): number {
  const s = symbol.toUpperCase();
  if (s.includes("BANKNIFTY") || s.includes("SENSEX")) return 100;
  return 50;
}

function getMarketCycle(row: IndexItem, chg: number): { label: string; cls: string } {
  if (row.market_cycle) {
    const mc = row.market_cycle.toUpperCase();
    if (mc.includes("LONG BUILD")) return { label: "Long Buildup ↑↑", cls: "bg-emerald-950/60 text-emerald-300 border-emerald-700/60" };
    if (mc.includes("SHORT BUILD")) return { label: "Short Buildup ↓↑", cls: "bg-rose-950/60 text-rose-300 border-rose-700/60" };
    if (mc.includes("LONG UNWIND")) return { label: "Long Unwinding ↓↓", cls: "bg-amber-950/50 text-amber-300 border-amber-700/60" };
    if (mc.includes("SHORT COVER")) return { label: "Short Covering ↑↓", cls: "bg-cyan-950/50 text-cyan-300 border-cyan-700/60" };
  }
  const oiChg = Number(row.oi_change_pct);
  if (Number.isFinite(oiChg) && oiChg !== 0) {
    if (chg > 0 && oiChg > 0) return { label: "Long Buildup ↑↑", cls: "bg-emerald-950/60 text-emerald-300 border-emerald-700/60" };
    if (chg < 0 && oiChg > 0) return { label: "Short Buildup ↓↑", cls: "bg-rose-950/60 text-rose-300 border-rose-700/60" };
    if (chg < 0 && oiChg < 0) return { label: "Long Unwinding ↓↓", cls: "bg-amber-950/50 text-amber-300 border-amber-700/60" };
    if (chg > 0 && oiChg < 0) return { label: "Short Covering ↑↓", cls: "bg-cyan-950/50 text-cyan-300 border-cyan-700/60" };
  }
  return { label: "OI N/A", cls: "bg-zinc-900 text-zinc-500 border-zinc-800" };
}

export default function MarketSentimentCard({ indices }: { indices: IndexItem[] }) {
  return (
    <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div>
          <h3 className="text-sm font-semibold text-amber-400">
            Instrument Sentiment, Market Cycle &amp; Best Weekly Option (ATM)
          </h3>
          <p className="text-[11px] text-zinc-400">
            Live index change%, OI buildup cycle &amp; ATM strike — PAPER / informational only.
          </p>
        </div>
        <span className="px-2 py-0.5 rounded bg-zinc-900 border border-zinc-700 text-[10px] font-semibold text-zinc-300">
          Nearest Weekly Expiry
        </span>
      </div>

      {!indices || indices.length === 0 ? (
        <div className="py-4 text-xs text-zinc-500">
          Waiting for live index quotes from Angel One SmartAPI...
        </div>
      ) : (
        <table className="w-full text-xs text-left min-w-[640px]">
          <thead className="text-zinc-400 border-b border-zinc-800">
            <tr>
              <th className="py-2">Instrument</th>
              <th className="py-2">Live LTP</th>
              <th className="py-2">Change %</th>
              <th className="py-2">Market Cycle</th>
              <th className="py-2">Sentiment</th>
              <th className="py-2">Best Weekly Strike</th>
              <th className="py-2">Suggested Side</th>
            </tr>
          </thead>
          <tbody>
            {indices.map((row, idx) => {
              const label = row.name || row.symbol || row.label || DEFAULT_NAMES[idx] || `INDEX ${idx + 1}`;
              const ltpNum = Number(row.ltp);
              const hasLtp = Number.isFinite(ltpNum) && ltpNum > 0;
              const chg = Number(row.change_pct ?? row.pct_change ?? 0);
              const step = getStrikeStep(label);
              const atmStrike = hasLtp ? Math.round(ltpNum / step) * step : null;
              const sentiment = chg > 0.15 ? "BULLISH" : chg < -0.15 ? "BEARISH" : "NEUTRAL";
              const side = sentiment === "BULLISH" ? "CE (Call)" : sentiment === "BEARISH" ? "PE (Put)" : "WAIT";
              const cycle = getMarketCycle(row, chg);

              return (
                <tr key={`${label}-${idx}`} className="border-b border-zinc-800/60">
                  <td className="py-2.5 font-semibold text-white">{label}</td>
                  <td className="py-2.5 text-zinc-200">{hasLtp ? `₹${ltpNum.toFixed(2)}` : "N/A"}</td>
                  <td className={`py-2.5 font-semibold ${chg >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                    {Number.isFinite(chg) ? `${chg >= 0 ? "+" : ""}${chg.toFixed(2)}%` : "N/A"}
                  </td>
                  <td className="py-2.5">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${cycle.cls}`}>
                      {cycle.label}
                    </span>
                  </td>
                  <td className="py-2.5">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold border ${
                        sentiment === "BULLISH"
                          ? "bg-emerald-950/50 text-emerald-300 border-emerald-700/60"
                          : sentiment === "BEARISH"
                          ? "bg-rose-950/50 text-rose-300 border-rose-700/60"
                          : "bg-zinc-900 text-zinc-400 border-zinc-700"
                      }`}
                    >
                      {sentiment}
                    </span>
                  </td>
                  <td className="py-2.5 font-mono text-amber-300">
                    {atmStrike ? `${atmStrike} ${sentiment === "BEARISH" ? "PE" : sentiment === "BULLISH" ? "CE" : "ATM"}` : "—"}
                  </td>
                  <td className="py-2.5 font-semibold text-zinc-300">{side}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </div>
  );
}
