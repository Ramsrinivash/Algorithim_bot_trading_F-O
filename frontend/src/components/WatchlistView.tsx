import { useEffect, useState } from "react";

export default function WatchlistView({ token }: { token: string }) {
  const [watchlists, setWatchlists] = useState<any[]>([]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const [rows, setRows] = useState<any[]>([]);
  const [query, setQuery] = useState("NIFTY");
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [newWlName, setNewWlName] = useState("");
  const [connected, setConnected] = useState(false);
  const [orderTicket, setOrderTicket] = useState<{ symbol: string; side: "BUY" | "SELL"; lot: number } | null>(null);
  const [error, setError] = useState("");

  const headers = { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };

  const loadWatchlists = async () => {
    const res = await fetch("/api/v1/watchlists", { headers });
    if (res.ok) {
      const d = await res.json();
      setWatchlists(d.items || []);
      if (!activeId && d.items?.length) setActiveId(d.items[0].id);
    }
  };

  const loadMarketData = async (wlId: number) => {
    const res = await fetch(`/api/v1/watchlists/${wlId}/market-data`, { headers });
    if (res.ok) {
      const d = await res.json();
      setRows(d.items || []);
      setConnected(Boolean(d.connected));
    }
  };

  useEffect(() => {
    loadWatchlists();
  }, [token]);

  useEffect(() => {
    if (!activeId) return;
    loadMarketData(activeId);
    const id = setInterval(() => loadMarketData(activeId), 5000);
    return () => clearInterval(id);
  }, [activeId, token]);

  const createWatchlist = async () => {
    if (!newWlName.trim()) return;
    const res = await fetch("/api/v1/watchlists", {
      method: "POST",
      headers,
      body: JSON.stringify({ name: newWlName.trim() }),
    });
    if (res.ok) {
      setNewWlName("");
      loadWatchlists();
    } else {
      const d = await res.json();
      setError(d.detail || "Failed to create watchlist");
    }
  };

  const searchInstruments = async () => {
    const res = await fetch(`/api/v1/market/search?q=${encodeURIComponent(query)}`, { headers });
    if (res.ok) {
      const d = await res.json();
      setSearchResults(d.results || []);
    }
  };

  const addInstrument = async (inst: any) => {
    if (!activeId) return;
    setError("");
    const res = await fetch(`/api/v1/watchlists/${activeId}/instruments`, {
      method: "POST",
      headers,
      body: JSON.stringify({
        symbol: inst.symbol,
        token: inst.token,
        exchange: inst.exch_seg,
        lot_size: Number(inst.lotsize) || 1,
      }),
    });
    if (!res.ok) {
      const d = await res.json();
      setError(d.detail || "Could not add instrument");
      return;
    }
    loadMarketData(activeId);
  };

  const removeInstrument = async (tok: string) => {
    if (!activeId) return;
    await fetch(`/api/v1/watchlists/${activeId}/instruments/${tok}`, { method: "DELETE", headers });
    loadMarketData(activeId);
  };

  return (
    <div className="space-y-4">
      {/* Watchlist Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#12151C] border border-zinc-800 rounded-xl p-4">
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={activeId ?? ""}
            onChange={(e) => setActiveId(Number(e.target.value))}
            className="px-3 py-1.5 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100"
          >
            {watchlists.map((w) => (
              <option key={w.id} value={w.id}>{w.name}</option>
            ))}
          </select>
          <input
            value={newWlName}
            onChange={(e) => setNewWlName(e.target.value)}
            placeholder="New watchlist name"
            className="px-3 py-1.5 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100"
          />
          <button onClick={createWatchlist} className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold text-amber-400">
            + Create
          </button>
        </div>
        <span className={`text-xs font-semibold ${connected ? "text-emerald-400" : "text-rose-400"}`}>
          {connected ? "● SmartAPI Live" : "● Disconnected"}
        </span>
      </div>

      {/* Search Bar */}
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 flex flex-wrap gap-2">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search NIFTY, BANKNIFTY, RELIANCE..."
          className="flex-1 min-w-[200px] px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100"
        />
        <button onClick={searchInstruments} className="px-4 py-2 rounded-lg bg-amber-400 hover:bg-amber-300 text-zinc-950 text-xs font-bold">
          Search Instruments
        </button>
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-950/50 border border-rose-800 text-xs text-rose-300">{error}</div>}

      {/* Search Results */}
      {searchResults.length > 0 && (
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto max-h-56 overflow-y-auto">
          <table className="w-full text-xs text-left">
            <thead className="text-zinc-400 border-b border-zinc-800">
              <tr>
                <th className="py-1.5">Symbol</th>
                <th className="py-1.5">Exch</th>
                <th className="py-1.5">Lot</th>
                <th className="py-1.5"></th>
              </tr>
            </thead>
            <tbody>
              {searchResults.map((r) => (
                <tr key={r.token} className="border-b border-zinc-800/50">
                  <td className="py-1.5 font-semibold">{r.symbol}</td>
                  <td className="py-1.5">{r.exch_seg}</td>
                  <td className="py-1.5">{r.lotsize}</td>
                  <td className="py-1.5 text-right">
                    <button onClick={() => addInstrument(r)} className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-amber-400">
                      + Add
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Watchlist Table */}
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="text-zinc-400 border-b border-zinc-800">
            <tr>
              <th className="py-2">Symbol</th>
              <th className="py-2">Exch</th>
              <th className="py-2">Lot</th>
              <th className="py-2">LTP</th>
              <th className="py-2">Chg (%)</th>
              <th className="py-2">OHLC</th>
              <th className="py-2">Updated</th>
              <th className="py-2 text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={8} className="py-8 text-center text-zinc-500">
                  Watchlist is empty. Search and add instruments above.
                </td>
              </tr>
            ) : (
              rows.map((r) => (
                <tr key={r.token} className="border-b border-zinc-800/60">
                  <td className="py-2.5 font-semibold text-zinc-100">{r.symbol}</td>
                  <td className="py-2.5">{r.exchange}</td>
                  <td className="py-2.5">{r.lot_size}</td>
                  <td className="py-2.5 font-bold text-amber-400">{r.ltp !== null ? `₹${r.ltp}` : "N/A"}</td>
                  <td className={`py-2.5 font-semibold ${(r.change_pct ?? 0) >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                    {r.change_pct !== null ? `${r.change_pct >= 0 ? "+" : ""}${r.change_pct}%` : "N/A"}
                  </td>
                  <td className="py-2.5 text-zinc-400">{r.open ? `${r.open}/${r.high}/${r.low}` : "N/A"}</td>
                  <td className="py-2.5 text-zinc-500">{r.timestamp}</td>
                  <td className="py-2.5 text-right space-x-1.5">
                    <button onClick={() => setOrderTicket({ symbol: r.symbol, side: "BUY", lot: r.lot_size })} className="px-2 py-0.5 rounded bg-emerald-600 text-white">B</button>
                    <button onClick={() => setOrderTicket({ symbol: r.symbol, side: "SELL", lot: r.lot_size })} className="px-2 py-0.5 rounded bg-rose-600 text-white">S</button>
                    <button onClick={() => removeInstrument(r.token)} className="px-2 py-0.5 rounded bg-zinc-800 text-zinc-400 hover:text-rose-400">✕</button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Order Review Modal (Never submits directly from Watchlist) */}
      {orderTicket && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-sm bg-[#12151C] border border-zinc-700 rounded-2xl p-5 space-y-3">
            <h3 className="text-sm font-bold text-amber-400">Order Review ({orderTicket.side})</h3>
            <p className="text-xs text-zinc-300">
              Contract: <strong>{orderTicket.symbol}</strong> • Qty: <strong>{orderTicket.lot}</strong> (PAPER Mode)
            </p>
            <div className="flex justify-end gap-2">
              <button onClick={() => setOrderTicket(null)} className="px-3 py-1.5 rounded bg-zinc-800 text-xs">Close</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
