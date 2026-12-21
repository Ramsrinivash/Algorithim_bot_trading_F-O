import { useEffect, useState } from "react";
import PriceChart from "./PriceChart";

const SEGMENTS = ["Index", "Stock F&O", "Futures", "Options"] as const;

export default function MarketWatchView({ token }: { token: string }) {
  const [segment, setSegment] = useState<(typeof SEGMENTS)[number]>("Index");
  const [exchange, setExchange] = useState("");
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<any[]>(() => {
    try { return JSON.parse(localStorage.getItem("mw_items_Index") || "[]"); } catch { return []; }
  });
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [source, setSource] = useState<string>(() => {
    try { return localStorage.getItem("mw_source_Index") || "Loading..."; } catch { return "Loading..."; }
  });
  const [selected, setSelected] = useState<any>(null);
  const [detailCandles, setDetailCandles] = useState<any[]>([]);

  const headers = { Authorization: `Bearer ${token}` };

  useEffect(() => {
    try {
      const cached = JSON.parse(localStorage.getItem(`mw_items_${segment}`) || "[]");
      if (Array.isArray(cached) && cached.length > 0) setItems(cached);
      const cachedSrc = localStorage.getItem(`mw_source_${segment}`);
      if (cachedSrc) setSource(cachedSrc);
    } catch {}

    const load = () => {
      fetch(`/api/v1/market/watch?segment=${encodeURIComponent(segment)}`, { headers })
        .then((r) => (r.ok ? r.json() : null))
        .then((d) => {
          if (d) {
            if (Array.isArray(d.items) && d.items.length > 0) {
              setItems(d.items);
              try { localStorage.setItem(`mw_items_${segment}`, JSON.stringify(d.items)); } catch {}
            }
            if (d.data_source) {
              setSource(d.data_source);
              try { localStorage.setItem(`mw_source_${segment}`, d.data_source); } catch {}
            }
          }
        })
        .catch(() => {});
    };
    load();
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, [segment, token]);

  const runSearch = async () => {
    if (!query.trim()) {
      setSearchResults([]);
      return;
    }
    const cat = segment === "Futures" ? "FUTURES" : segment === "Options" ? "OPTIONS" : "";
    const res = await fetch(
      `/api/v1/market/search?q=${encodeURIComponent(query)}&exchange=${encodeURIComponent(exchange)}&category=${cat}&limit=15`,
      { headers }
    );
    if (res.ok) {
      const d = await res.json();
      setSearchResults(d.results || []);
    }
  };

  useEffect(() => {
    if (!query.trim()) {
      setSearchResults([]);
      return;
    }
    const timer = setTimeout(() => {
      runSearch();
    }, 300);
    return () => clearTimeout(timer);
  }, [query, exchange, segment]);

  const openChart = async (row: any) => {
    setSelected(row);
    const exch = row.exch_seg || "NSE";
    const tok = row.token || (row.symbol === "Nifty Bank" ? "99926009" : row.symbol === "Nifty Fin Service" ? "99926037" : "99926000");
    const res = await fetch(`/api/v1/market/candles?exchange=${exch}&token=${tok}&interval=FIVE_MINUTE`, { headers });
    if (res.ok) {
      const d = await res.json();
      setDetailCandles(d.candles || []);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#12151C] border border-zinc-800 rounded-xl p-4">
        <div className="flex flex-wrap items-center gap-2">
          {SEGMENTS.map((seg) => (
            <button
              key={seg}
              onClick={() => setSegment(seg)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
                segment === seg ? "bg-amber-400 text-zinc-950" : "bg-zinc-800 text-zinc-300 hover:bg-zinc-700"
              }`}
            >
              {seg}
            </button>
          ))}
          <select
            value={exchange}
            onChange={(e) => setExchange(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100"
          >
            <option value="">All Exchanges</option>
            <option value="NSE">NSE</option>
            <option value="BSE">BSE</option>
            <option value="NFO">NFO</option>
            <option value="BFO">BFO</option>
          </select>
        </div>
        <span className="px-2.5 py-1 rounded bg-zinc-800 text-emerald-400 text-[11px] font-semibold">
          Data Status: {source}
        </span>
      </div>

      {/* Search Bar */}
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 flex flex-wrap gap-2">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search symbol, underlying, expiry, strike..."
          className="flex-1 min-w-[200px] px-3 py-2 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100"
        />
        <button onClick={runSearch} className="px-4 py-2 rounded-lg bg-amber-400 hover:bg-amber-300 text-zinc-950 text-xs font-bold">
          Search
        </button>
      </div>

      {searchResults.length > 0 && (
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto max-h-56 overflow-y-auto">
          <table className="w-full text-xs text-left">
            <thead className="text-zinc-400 border-b border-zinc-800">
              <tr>
                <th className="py-1.5">Symbol</th>
                <th className="py-1.5">Exch</th>
                <th className="py-1.5">Type</th>
                <th className="py-1.5">Expiry</th>
                <th className="py-1.5">Lot</th>
                <th className="py-1.5"></th>
              </tr>
            </thead>
            <tbody>
              {searchResults.map((r) => (
                <tr key={r.token} className="border-b border-zinc-800/50">
                  <td className="py-1.5 font-semibold">{r.symbol}</td>
                  <td className="py-1.5">{r.exch_seg}</td>
                  <td className="py-1.5">{r.instrumenttype}</td>
                  <td className="py-1.5">{r.expiry || "--"}</td>
                  <td className="py-1.5">{r.lotsize}</td>
                  <td className="py-1.5 text-right">
                    <button onClick={() => openChart(r)} className="px-2 py-0.5 rounded bg-zinc-800 text-amber-400">
                      Chart
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Live Watch Table */}
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="text-zinc-400 border-b border-zinc-800">
            <tr>
              <th className="py-2">Symbol</th>
              <th className="py-2">LTP</th>
              <th className="py-2">Change (%)</th>
              <th className="py-2">Open</th>
              <th className="py-2">High</th>
              <th className="py-2">Low</th>
              <th className="py-2">Prev Close</th>
              <th className="py-2 text-right">Chart</th>
            </tr>
          </thead>
          <tbody>
            {items.length === 0 ? (
              <tr>
                <td colSpan={8} className="py-8 text-center text-zinc-500">
                  No live {segment} ticks received yet.
                </td>
              </tr>
            ) : (
              items.map((row) => (
                <tr key={row.symbol} className="border-b border-zinc-800/60">
                  <td className="py-2.5 font-semibold text-zinc-100">{row.symbol}</td>
                  <td className="py-2.5 font-bold text-amber-400">₹{row.ltp}</td>
                  <td className={`py-2.5 font-semibold ${row.change_pct >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                    {row.change_pct >= 0 ? "+" : ""}{row.change_pct}%
                  </td>
                  <td className="py-2.5 text-zinc-300">{row.open}</td>
                  <td className="py-2.5 text-zinc-300">{row.high}</td>
                  <td className="py-2.5 text-zinc-300">{row.low}</td>
                  <td className="py-2.5 text-zinc-400">{row.close}</td>
                  <td className="py-2.5 text-right">
                    <button onClick={() => openChart(row)} className="px-2 py-0.5 rounded bg-zinc-800 text-amber-400">
                      View
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {selected && (
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-amber-400">{selected.symbol} — 5m Chart</h3>
            <button onClick={() => setSelected(null)} className="text-xs text-zinc-400 hover:text-white">Close</button>
          </div>
          <PriceChart data={detailCandles} />
        </div>
      )}
    </div>
  );
}
