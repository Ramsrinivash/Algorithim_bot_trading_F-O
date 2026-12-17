import { useState } from "react";

const CATEGORIES = {
  TECHNICAL: ["Opening Range Breakout", "VWAP", "Supertrend", "RSI", "MACD", "Moving Average Crossover", "Breakout"],
  FUTURES: ["Trend Following", "Momentum", "Breakout", "Moving Average Crossover"],
  OPTIONS_BUYING: ["Call Buying (ATM)", "Put Buying (ATM)", "ITM Momentum Buying"],
  OPTIONS_SELLING: ["Short Straddle", "Short Strangle", "Iron Condor", "Bull Put Spread", "Bear Call Spread"],
} as const;

export default function StrategyBuilderView({ token }: { token: string }) {
  const [category, setCategory] = useState<keyof typeof CATEGORIES>("TECHNICAL");
  const [template, setTemplate] = useState<string>(CATEGORIES.TECHNICAL[0]);
  const [name, setName] = useState("NIFTY ORB + VWAP");
  const [underlying, setUnderlying] = useState("NIFTY");
  const [sl, setSl] = useState(10);
  const [target, setTarget] = useState(20);
  const [qty, setQty] = useState(75);
  const [msg, setMsg] = useState("");

  const saveStrategy = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await fetch("/api/v1/strategies", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({
        name,
        category,
        template,
        underlying,
        stop_loss_points: sl,
        target_points: target,
        quantity: qty,
      }),
    });
    const data = await res.json();
    setMsg(res.ok ? `Saved strategy: ${data.name} (${data.id})` : data.detail || "Validation failed");
  };

  return (
    <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-base font-bold text-amber-400">Strategy Builder (Paper Mode)</h2>
        <span className="text-xs text-zinc-400">Validated before activation</span>
      </div>

      <form onSubmit={saveStrategy} className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        <div>
          <label className="block text-zinc-400 mb-1">Strategy Name</label>
          <input value={name} onChange={(e) => setName(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
        </div>
        <div>
          <label className="block text-zinc-400 mb-1">Category</label>
          <select
            value={category}
            onChange={(e) => {
              const c = e.target.value as keyof typeof CATEGORIES;
              setCategory(c);
              setTemplate(CATEGORIES[c][0]);
            }}
            className="w-full px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100"
          >
            <option value="TECHNICAL">Technical Strategies</option>
            <option value="FUTURES">Futures Strategies</option>
            <option value="OPTIONS_BUYING">Options Buying</option>
            <option value="OPTIONS_SELLING">Options Selling</option>
          </select>
        </div>
        <div>
          <label className="block text-zinc-400 mb-1">Template</label>
          <select value={template} onChange={(e) => setTemplate(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100">
            {CATEGORIES[category].map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-zinc-400 mb-1">Underlying</label>
          <select value={underlying} onChange={(e) => setUnderlying(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100">
            <option value="NIFTY">NIFTY</option>
            <option value="BANKNIFTY">BANKNIFTY</option>
            <option value="FINNIFTY">FINNIFTY</option>
            <option value="SENSEX">SENSEX</option>
          </select>
        </div>
        <div>
          <label className="block text-zinc-400 mb-1">Stop-Loss (pts)</label>
          <input type="number" value={sl} onChange={(e) => setSl(Number(e.target.value))} className="w-full px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
        </div>
        <div>
          <label className="block text-zinc-400 mb-1">Target (pts)</label>
          <input type="number" value={target} onChange={(e) => setTarget(Number(e.target.value))} className="w-full px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
        </div>
        <div>
          <label className="block text-zinc-400 mb-1">Quantity (Lot-validated)</label>
          <input type="number" value={qty} onChange={(e) => setQty(Number(e.target.value))} className="w-full px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
        </div>
        <div className="md:col-span-2 flex items-end">
          <button type="submit" className="px-5 py-2 rounded-lg bg-amber-400 hover:bg-amber-300 text-zinc-950 font-bold">
            Save & Validate Strategy
          </button>
        </div>
      </form>
      {msg && <p className="text-xs text-emerald-400">{msg}</p>}
    </div>
  );
}
