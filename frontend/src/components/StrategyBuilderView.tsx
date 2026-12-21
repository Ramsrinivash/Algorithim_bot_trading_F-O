import { useEffect, useState } from "react";

const CATEGORIES = {
  TECHNICAL: ["Opening Range Breakout", "EMA Crossover", "RSI Momentum", "VWAP Reversal", "Supertrend", "MACD Momentum"],
  FUTURES: ["Futures Trend Following", "Momentum", "Breakout", "Moving Average Crossover"],
  OPTIONS_BUYING: ["Options Buying Momentum", "Call Buying (ATM)", "Put Buying (ATM)", "ITM Momentum Buying"],
  OPTIONS_SELLING: ["Short Straddle", "Short Strangle", "Iron Condor", "Bull Put Spread", "Bear Call Spread"],
} as const;

export default function StrategyBuilderView({ token }: { token: string }) {
  const [strategies, setStrategies] = useState<any[]>([]);
  const [category, setCategory] = useState<keyof typeof CATEGORIES>("TECHNICAL");
  const [template, setTemplate] = useState<string>(CATEGORIES.TECHNICAL[0]);
  const [name, setName] = useState("NIFTY ORB + VWAP");
  const [underlying, setUnderlying] = useState("NIFTY");
  const [entryCond, setEntryCond] = useState("EMA(9) CROSSES_ABOVE EMA(21) AND RSI(14) > 55");
  const [exitCond, setExitCond] = useState("SL OR TARGET OR 14:30_SQUARE_OFF");
  const [sl, setSl] = useState(10);
  const [target, setTarget] = useState(20);
  const [trailingSl, setTrailingSl] = useState(0);
  const [qty, setQty] = useState(75);
  const [msg, setMsg] = useState("");

  const headers = { "Content-Type": "application/json", Authorization: `Bearer ${token}` };

  const loadStrategies = async () => {
    const res = await fetch("/api/v1/strategies", { headers });
    if (res.ok) setStrategies((await res.json()).items || []);
  };

  useEffect(() => {
    loadStrategies();
  }, [token]);

  const saveStrategy = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await fetch("/api/v1/strategies", {
      method: "POST",
      headers,
      body: JSON.stringify({
        name,
        category,
        template,
        underlying,
        entry_condition: entryCond,
        exit_condition: exitCond,
        stop_loss_points: sl,
        target_points: target,
        trailing_sl_points: trailingSl,
        quantity: qty,
      }),
    });
    const data = await res.json();
    setMsg(res.ok ? `Saved: ${data.name} (${data.id})` : data.detail || "Validation failed");
    if (res.ok) loadStrategies();
  };

  const toggleStrategy = async (sid: string, enabled: boolean) => {
    await fetch(`/api/v1/strategies/${sid}/toggle?enabled=${!enabled}`, { method: "POST", headers });
    loadStrategies();
  };

  const duplicateStrategy = async (sid: string) => {
    await fetch(`/api/v1/strategies/${sid}/duplicate`, { method: "POST", headers });
    loadStrategies();
  };

  const deleteStrategy = async (sid: string) => {
    await fetch(`/api/v1/strategies/${sid}`, { method: "DELETE", headers });
    loadStrategies();
  };

  return (
    <div className="space-y-4">
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-amber-400">Strategy Builder (Paper Mode)</h2>
          <span className="text-xs text-zinc-400">Server-side validated</span>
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
              {CATEGORIES[category].map((t) => <option key={t} value={t}>{t}</option>)}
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
          <div className="md:col-span-2">
            <label className="block text-zinc-400 mb-1">Entry Condition (AND / OR / CROSSES_ABOVE)</label>
            <input value={entryCond} onChange={(e) => setEntryCond(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
          </div>
          <div className="md:col-span-3">
            <label className="block text-zinc-400 mb-1">Exit Condition</label>
            <input value={exitCond} onChange={(e) => setExitCond(e.target.value)} className="w-full px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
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
            <label className="block text-zinc-400 mb-1">Trailing SL (pts)</label>
            <input type="number" value={trailingSl} onChange={(e) => setTrailingSl(Number(e.target.value))} className="w-full px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-zinc-100" />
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

      {/* Strategy List */}
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 overflow-x-auto">
        <h3 className="text-sm font-bold text-amber-400 mb-3">Saved Strategies</h3>
        {strategies.length === 0 ? (
          <p className="text-xs text-zinc-500">No strategies saved yet.</p>
        ) : (
          <table className="w-full text-xs text-left">
            <thead className="text-zinc-400 border-b border-zinc-800">
              <tr>
                <th className="py-2">Name</th>
                <th className="py-2">Category</th>
                <th className="py-2">Underlying</th>
                <th className="py-2">SL / Target</th>
                <th className="py-2">Status</th>
                <th className="py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {strategies.map((s) => (
                <tr key={s.id} className="border-b border-zinc-800/60">
                  <td className="py-2 font-semibold">{s.name}</td>
                  <td className="py-2">{s.category}</td>
                  <td className="py-2">{s.underlying}</td>
                  <td className="py-2">{s.stop_loss_points} / {s.target_points}</td>
                  <td className="py-2">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${s.enabled ? "bg-emerald-500/20 text-emerald-400" : "bg-zinc-800 text-zinc-400"}`}>
                      {s.enabled ? "ENABLED" : "DISABLED"}
                    </span>
                  </td>
                  <td className="py-2 text-right space-x-1.5">
                    <button onClick={() => toggleStrategy(s.id, s.enabled)} className="px-2 py-0.5 rounded bg-zinc-800 text-amber-400">
                      {s.enabled ? "Disable" : "Enable"}
                    </button>
                    <button onClick={() => duplicateStrategy(s.id)} className="px-2 py-0.5 rounded bg-zinc-800 text-zinc-300">Copy</button>
                    <button onClick={() => deleteStrategy(s.id)} className="px-2 py-0.5 rounded bg-zinc-800 text-rose-400">Del</button>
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
