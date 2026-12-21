import { useEffect, useState } from "react";
import PriceChart from "./PriceChart";

export default function OptionsChainView({ token }: { token: string }) {
  const [underlying, setUnderlying] = useState("NIFTY");
  const [expiries, setExpiries] = useState<string[]>(() => {
    try { return JSON.parse(localStorage.getItem("opt_expiries_NIFTY") || "[]"); } catch { return []; }
  });
  const [expiry, setExpiry] = useState<string>(() => {
    try {
      const list = JSON.parse(localStorage.getItem("opt_expiries_NIFTY") || "[]");
      return Array.isArray(list) ? (list[0] || "") : "";
    } catch { return ""; }
  });
  const [strikesSide, setStrikesSide] = useState(5);
  const [data, setData] = useState<any>(() => {
    try { return JSON.parse(localStorage.getItem("opt_chain_NIFTY") || "null"); } catch { return null; }
  });
  const [selectedContract, setSelectedContract] = useState<{ symbol: string; token: string } | null>(null);
  const [candles, setCandles] = useState<any[]>([]);

  const headers = { Authorization: `Bearer ${token}` };

  useEffect(() => {
    try {
      const cachedEx = JSON.parse(localStorage.getItem(`opt_expiries_${underlying}`) || "[]");
      if (Array.isArray(cachedEx) && cachedEx.length > 0) {
        setExpiries(cachedEx);
        setExpiry(cachedEx[0] || "");
      }
      const cachedChain = JSON.parse(localStorage.getItem(`opt_chain_${underlying}`) || "null");
      if (cachedChain) setData(cachedChain);
    } catch {}

    fetch(`/api/v1/options/expiries?underlying=${encodeURIComponent(underlying)}`, { headers })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d?.expiries && d.expiries.length > 0) {
          setExpiries(d.expiries);
          setExpiry(d.expiries[0] || "");
          try { localStorage.setItem(`opt_expiries_${underlying}`, JSON.stringify(d.expiries)); } catch {}
        }
      })
      .catch(() => {});
  }, [underlying, token]);

  useEffect(() => {
    fetch(`/api/v1/options/chain?underlying=${encodeURIComponent(underlying)}&expiry=${encodeURIComponent(expiry)}&strikes_each_side=${strikesSide}`, { headers })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d && Array.isArray(d.rows) && d.rows.length > 0) {
          setData(d);
          try { localStorage.setItem(`opt_chain_${underlying}`, JSON.stringify(d)); } catch {}
        }
      })
      .catch(() => {});
  }, [underlying, expiry, strikesSide, token]);

  const openContractChart = async (symbol: string, tok: string) => {
    setSelectedContract({ symbol, token: tok });
    const exch = underlying === "SENSEX" ? "BFO" : "NFO";
    const res = await fetch(`/api/v1/market/candles?exchange=${exch}&token=${tok}&interval=FIVE_MINUTE`, { headers });
    if (res.ok) {
      const d = await res.json();
      setCandles(d.candles || []);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#12151C] border border-zinc-800 rounded-xl p-4">
        <div className="flex flex-wrap items-center gap-2">
          <select value={underlying} onChange={(e) => setUnderlying(e.target.value)} className="px-3 py-1.5 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100">
            <option value="NIFTY">NIFTY</option>
            <option value="BANKNIFTY">BANKNIFTY</option>
            <option value="FINNIFTY">FINNIFTY</option>
            <option value="SENSEX">SENSEX</option>
          </select>
          <select value={expiry} onChange={(e) => setExpiry(e.target.value)} className="px-3 py-1.5 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100">
            {expiries.length === 0 ? <option value="">Nearest Expiry</option> : expiries.map((ex) => <option key={ex} value={ex}>{ex}</option>)}
          </select>
          <select value={strikesSide} onChange={(e) => setStrikesSide(Number(e.target.value))} className="px-3 py-1.5 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100">
            <option value={5}>±5 Strikes</option>
            <option value={10}>±10 Strikes</option>
            <option value={15}>±15 Strikes</option>
          </select>
        </div>
        <div className="flex flex-wrap items-center gap-4 text-xs text-zinc-400">
          <span>Spot: <strong className="text-zinc-100">{data?.spot ?? "--"}</strong></span>
          <span>ATM: <strong className="text-amber-400">{data?.atm_strike ?? "--"}</strong></span>
          <span>PCR: <strong className="text-zinc-200">{data?.pcr ?? "N/A"}</strong></span>
          <span>Max Pain: <strong className="text-zinc-200">{data?.max_pain ?? "N/A"}</strong></span>
        </div>
      </div>

      {(() => {
        const rows: any[] = data?.rows ?? [];
        const hasVal = (k: string) => rows.some((r) => r[k] !== null && r[k] !== undefined && r[k] !== "" && r[k] !== "N/A");
        const showCeOi = hasVal("ce_oi");
        const showCeIv = hasVal("ce_iv");
        const showCeGreeks = hasVal("ce_delta") || hasVal("ce_gamma") || hasVal("ce_theta") || hasVal("ce_vega") || hasVal("ce_rho");
        const showPeOi = hasVal("pe_oi");
        const showPeIv = hasVal("pe_iv");
        const showPeGreeks = hasVal("pe_delta") || hasVal("pe_gamma") || hasVal("pe_theta") || hasVal("pe_vega") || hasVal("pe_rho");
        const colCount = 5 + (showCeOi ? 1 : 0) + (showCeIv ? 1 : 0) + (showCeGreeks ? 5 : 0) + (showPeOi ? 1 : 0) + (showPeIv ? 1 : 0) + (showPeGreeks ? 5 : 0);

        return (
          <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3 text-[11px] text-zinc-400">
              <span>
                {showCeOi || showCeIv || showCeGreeks || showPeOi || showPeIv || showPeGreeks
                  ? "Showing live Greeks (Δ, Γ, Θ, ν, ρ), OI & IV columns."
                  : "Empty Greek/OI/IV columns are auto-hidden until live broker data arrives."}
              </span>
              {data?.pcr != null && data?.pcr !== "N/A" && (
                <span className="px-2 py-0.5 rounded bg-zinc-900 border border-zinc-700 text-zinc-300 font-semibold">
                  Chain PCR: {data.pcr}
                </span>
              )}
            </div>
            <table className="w-full text-xs text-center">
              <thead className="text-zinc-400 border-b border-zinc-800">
                <tr>
                  {showCeOi && <th className="py-2 px-1.5 text-emerald-400/90">CE OI</th>}
                  {showCeIv && <th className="py-2 px-1.5 text-emerald-400/90">CE IV</th>}
                  {showCeGreeks && (
                    <>
                      <th className="py-2 px-1.5 text-emerald-400/90">CE Δ</th>
                      <th className="py-2 px-1.5 text-emerald-400/90">CE Γ</th>
                      <th className="py-2 px-1.5 text-emerald-400/90">CE Θ</th>
                      <th className="py-2 px-1.5 text-emerald-400/90">CE ν</th>
                      <th className="py-2 px-1.5 text-emerald-400/90">CE ρ</th>
                    </>
                  )}
                  <th className="py-2 px-2">CE Contract</th>
                  <th className="py-2 px-1.5">CE LTP</th>
                  <th className="py-2 px-2 text-amber-400">Strike</th>
                  <th className="py-2 px-1.5">PE LTP</th>
                  <th className="py-2 px-2">PE Contract</th>
                  {showPeGreeks && (
                    <>
                      <th className="py-2 px-1.5 text-rose-400/90">PE ρ</th>
                      <th className="py-2 px-1.5 text-rose-400/90">PE ν</th>
                      <th className="py-2 px-1.5 text-rose-400/90">PE Θ</th>
                      <th className="py-2 px-1.5 text-rose-400/90">PE Γ</th>
                      <th className="py-2 px-1.5 text-rose-400/90">PE Δ</th>
                    </>
                  )}
                  {showPeIv && <th className="py-2 px-1.5 text-rose-400/90">PE IV</th>}
                  {showPeOi && <th className="py-2 px-1.5 text-rose-400/90">PE OI</th>}
                </tr>
              </thead>
              <tbody>
                {rows.length === 0 ? (
                  <tr>
                    <td colSpan={colCount} className="py-8 text-center text-zinc-500">Loading {underlying} contracts...</td>
                  </tr>
                ) : (
                  rows.map((r: any) => (
                    <tr key={r.strike} className={`border-b border-zinc-800/60 ${r.strike === data.atm_strike ? "bg-amber-400/10" : ""}`}>
                      {showCeOi && <td className="py-2 px-1.5 text-zinc-400 font-mono">{r.ce_oi ?? "—"}</td>}
                      {showCeIv && <td className="py-2 px-1.5 text-zinc-400 font-mono">{r.ce_iv ?? "—"}</td>}
                      {showCeGreeks && (
                        <>
                          <td className="py-2 px-1.5 text-zinc-300 font-mono">{r.ce_delta ?? "—"}</td>
                          <td className="py-2 px-1.5 text-zinc-400 font-mono">{r.ce_gamma ?? "—"}</td>
                          <td className="py-2 px-1.5 text-zinc-400 font-mono">{r.ce_theta ?? "—"}</td>
                          <td className="py-2 px-1.5 text-zinc-400 font-mono">{r.ce_vega ?? "—"}</td>
                          <td className="py-2 px-1.5 text-zinc-500 font-mono">{r.ce_rho ?? "—"}</td>
                        </>
                      )}
                      <td className={`py-2 px-2 ${r.ce_itm ? "bg-emerald-950/20" : ""}`}>
                        {r.ce_symbol ? (
                          <button onClick={() => openContractChart(r.ce_symbol, r.ce_token)} className="text-emerald-400 hover:underline font-medium">
                            {r.ce_symbol}
                          </button>
                        ) : "--"}
                      </td>
                      <td className="py-2 px-1.5 text-zinc-200 font-semibold">{r.ce_ltp ?? "N/A"}</td>
                      <td className="py-2 px-2 font-bold text-amber-400 whitespace-nowrap">
                        {r.strike} {r.strike === data.atm_strike && <span className="ml-1 text-[10px] px-1 rounded bg-amber-400 text-zinc-950">ATM</span>}
                      </td>
                      <td className="py-2 px-1.5 text-zinc-200 font-semibold">{r.pe_ltp ?? "N/A"}</td>
                      <td className={`py-2 px-2 ${r.pe_itm ? "bg-rose-950/20" : ""}`}>
                        {r.pe_symbol ? (
                          <button onClick={() => openContractChart(r.pe_symbol, r.pe_token)} className="text-rose-400 hover:underline font-medium">
                            {r.pe_symbol}
                          </button>
                        ) : "--"}
                      </td>
                      {showPeGreeks && (
                        <>
                          <td className="py-2 px-1.5 text-zinc-500 font-mono">{r.pe_rho ?? "—"}</td>
                          <td className="py-2 px-1.5 text-zinc-400 font-mono">{r.pe_vega ?? "—"}</td>
                          <td className="py-2 px-1.5 text-zinc-400 font-mono">{r.pe_theta ?? "—"}</td>
                          <td className="py-2 px-1.5 text-zinc-400 font-mono">{r.pe_gamma ?? "—"}</td>
                          <td className="py-2 px-1.5 text-zinc-300 font-mono">{r.pe_delta ?? "—"}</td>
                        </>
                      )}
                      {showPeIv && <td className="py-2 px-1.5 text-zinc-400 font-mono">{r.pe_iv ?? "—"}</td>}
                      {showPeOi && <td className="py-2 px-1.5 text-zinc-400 font-mono">{r.pe_oi ?? "—"}</td>}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        );
      })()}

      {selectedContract && (
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-amber-400">{selectedContract.symbol} — 5m Chart</h3>
            <button onClick={() => setSelectedContract(null)} className="text-xs text-zinc-400 hover:text-white">Close</button>
          </div>
          <PriceChart data={candles} />
        </div>
      )}
    </div>
  );
}
