import { useEffect, useState } from "react";
import LiveDataFlowVisualizer from "./LiveDataFlowVisualizer";
import MarketSentimentCard from "./MarketSentimentCard";
import PriceChart from "./PriceChart";
import TradeSuggestionCard from "./TradeSuggestionCard";
import StatCard from "./StatCard";

const TIMEFRAMES = [
  { label: "1m", value: "ONE_MINUTE" },
  { label: "3m", value: "THREE_MINUTE" },
  { label: "5m", value: "FIVE_MINUTE" },
  { label: "15m", value: "FIFTEEN_MINUTE" },
] as const;

interface DashboardViewProps {
  token: string;
  realizedPnl: number;
  unrealizedPnl: number;
  sl: number;
  target: number;
  lotSize: number;
  onUpdateSlTarget: (sl: number, target: number) => void;
  trades: Array<{ symbol: string; side: string; entry: number; exit: number; pnl: number }>;
  candles: Array<{ time: number; open: number; high: number; low: number; close: number }>;
}

export default function DashboardView({
  token,
  realizedPnl,
  unrealizedPnl,
  sl,
  target,
  lotSize,
  onUpdateSlTarget,
  trades,
  candles,
}: DashboardViewProps) {
  const [symbol, setSymbol] = useState("NIFTY");
  const [tf, setTf] = useState("FIVE_MINUTE");
  const [tfCandles, setTfCandles] = useState<typeof candles | null>(() => {
    try {
      const saved = localStorage.getItem("dash_last_candles");
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [summary, setSummary] = useState<any>(null);
  const [indices, setIndices] = useState<any[]>(() => {
    try {
      const saved = localStorage.getItem("dash_last_indices");
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  const activeCandles = tfCandles ?? candles;

  const fetchCandles = async (sym: string, interval: string) => {
    const res = await fetch(`/api/v1/market/candles?symbol=${sym}&interval=${interval}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      const d = await res.json();
      if (d.candles && d.candles.length > 0) {
        setTfCandles(d.candles);
        try {
          localStorage.setItem("dash_last_candles", JSON.stringify(d.candles));
        } catch {}
      }
    }
  };

  const fetchDashboardData = async () => {
    const headers = { Authorization: `Bearer ${token}` };
    const [sRes, mRes] = await Promise.all([
      fetch("/api/v1/dashboard/summary", { headers }),
      fetch("/api/v1/dashboard/market-overview", { headers }),
    ]);
    if (sRes.ok) setSummary(await sRes.json());
    if (mRes.ok) {
      const m = await mRes.json();
      const nextItems = m.items || [];
      if (nextItems.length > 0 && nextItems.some((x: any) => x.ltp != null && x.ltp !== "N/A")) {
        setIndices(nextItems);
        try {
          localStorage.setItem("dash_last_indices", JSON.stringify(nextItems));
        } catch {}
      } else if (indices.length === 0) {
        setIndices(nextItems);
      }
    }
  };

  useEffect(() => {
    fetchDashboardData();
    fetchCandles(symbol, tf);
    const id = setInterval(() => {
      fetchCandles(symbol, tf);
      fetchDashboardData();
    }, 5000);
    return () => clearInterval(id);
  }, [symbol, tf, token]);

  return (
    <div className="space-y-4">
      {/* Capital & P&L Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <StatCard label="Initial Capital (Paper)" value={`₹${summary?.initial_capital ?? "50000.00"}`} sub="Isolated Paper" tone="amber" />
        <StatCard label="Available / Free Margin" value={`₹${summary?.available_balance ?? "50000.00"}`} sub={`Used: ₹${summary?.used_margin ?? "0.00"}`} />
        <StatCard
          label="Today's Realized P&L"
          value={`₹${summary?.realized_pnl ?? realizedPnl.toFixed(2)}`}
          tone={realizedPnl >= 0 ? "profit" : "loss"}
          sub={`Loss Util: ${summary?.daily_loss_utilization_pct ?? 0}%`}
        />
        <StatCard
          label="Unrealized P&L"
          value={`₹${summary?.unrealized_pnl ?? unrealizedPnl.toFixed(2)}`}
          tone={unrealizedPnl >= 0 ? "profit" : "loss"}
          sub={`Open Positions: ${summary?.open_positions ?? 0}`}
        />
        <StatCard label="Broker Status" value={summary?.broker_connected ? "Connected" : "Offline"} tone={summary?.broker_connected ? "profit" : "loss"} sub="Angel One SmartAPI" />
      </div>

      {/* Live Index Cards */}
      {indices.length > 0 && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
          {indices.map((idx) => (
            <div key={idx.name} className="bg-[#12151C] border border-zinc-800 rounded-xl p-3">
              <div className="text-xs text-zinc-400 font-medium">{idx.name}</div>
              <div className="flex items-baseline justify-between mt-1">
                <span className="text-base font-bold text-zinc-100">{idx.ltp !== null ? `₹${idx.ltp}` : "N/A"}</span>
                {idx.change_pct !== null && (
                  <span className={`text-xs font-semibold ${idx.change_pct >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                    {idx.change_pct >= 0 ? "+" : ""}{idx.change_pct}%
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Chart + Risk & SL/Target */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 bg-[#12151C] border border-zinc-800 rounded-xl p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-semibold text-amber-400">Market Overview</h2>
              <select
                value={symbol}
                onChange={(e) => {
                  setSymbol(e.target.value);
                  fetchCandles(e.target.value, tf);
                }}
                className="px-2 py-0.5 rounded bg-[#181B24] border border-zinc-700 text-xs text-zinc-100"
              >
                <option value="NIFTY">NIFTY 50</option>
                <option value="BANKNIFTY">BANKNIFTY</option>
                <option value="FINNIFTY">FINNIFTY</option>
              </select>
            </div>
            <div className="flex items-center gap-1.5">
              {TIMEFRAMES.map((t) => (
                <button
                  key={t.value}
                  onClick={() => {
                    setTf(t.value);
                    fetchCandles(symbol, t.value);
                  }}
                  className={`px-2 py-0.5 rounded text-[11px] font-semibold ${
                    tf === t.value ? "bg-amber-400 text-zinc-950" : "bg-zinc-800 text-zinc-400 hover:text-zinc-200"
                  }`}
                >
                  {t.label}
                </button>
              ))}
              <span className="text-[11px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-400 ml-1">
                {activeCandles.length > 0 ? `${activeCandles.length} Candles` : "Waiting"}
              </span>
            </div>
          </div>
          <PriceChart data={activeCandles as any} />
        </div>

        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 space-y-3">
          <h2 className="text-sm font-semibold text-amber-400">Risk Status & SL/Target (Max 200 pts)</h2>
          <div className="text-xs text-zinc-400">
            Active Strategies: <span className="text-zinc-200 font-semibold">1 (ORB + VWAP)</span>
          </div>
          <div>
            <div className="flex justify-between text-xs mb-1">
              <span>SL: {sl} pts</span>
              <span className="text-rose-400">Expected Loss: ₹{(sl * lotSize).toFixed(0)}</span>
            </div>
            <input
              type="range"
              min={1}
              max={200}
              value={sl}
              onChange={(e) => onUpdateSlTarget(Number(e.target.value), target)}
              className="w-full accent-amber-400"
            />
          </div>
          <div>
            <div className="flex justify-between text-xs mb-1">
              <span>Target: {target} pts</span>
              <span className="text-emerald-400">Expected Profit: ₹{(target * lotSize).toFixed(0)}</span>
            </div>
            <input
              type="range"
              min={1}
              max={200}
              value={target}
              onChange={(e) => onUpdateSlTarget(sl, Number(e.target.value))}
              className="w-full accent-amber-400"
            />
          </div>
        </div>
      </div>

      {/* Instrument Sentiment & Best Weekly Option (ATM) */}
      <MarketSentimentCard indices={indices} />

      {/* Trade Suggestion Card (PAPER) */}
      <TradeSuggestionCard token={token} />

      {/* Live API Data Flow Visualizer */}
      <LiveDataFlowVisualizer hasLiveCandles={activeCandles.length > 0} selectedSymbol={symbol} />

      {/* Recent Orders */}
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto">
        <h3 className="text-sm font-semibold text-amber-400 mb-3">Recent Orders</h3>
        {trades.length === 0 ? (
          <p className="text-xs text-zinc-500 py-4 text-center">No paper orders placed today.</p>
        ) : (
          <table className="w-full text-xs text-left">
            <thead className="text-zinc-400 border-b border-zinc-800">
              <tr>
                <th className="py-2">Symbol</th>
                <th className="py-2">Side</th>
                <th className="py-2">Entry</th>
                <th className="py-2">Exit</th>
                <th className="py-2">P&L</th>
              </tr>
            </thead>
            <tbody>
              {trades.map((t, i) => (
                <tr key={i} className="border-b border-zinc-800/60">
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
        )}
      </div>
    </div>
  );
}
