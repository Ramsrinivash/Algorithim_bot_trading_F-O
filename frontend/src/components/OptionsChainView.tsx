import { useState } from "react";

export default function OptionsChainView() {
  const [underlying, setUnderlying] = useState("NIFTY");
  const [expiry, setExpiry] = useState("Nearest Weekly");

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#12151C] border border-zinc-800 rounded-xl p-4">
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={underlying}
            onChange={(e) => setUnderlying(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100"
          >
            <option value="NIFTY">NIFTY</option>
            <option value="BANKNIFTY">BANKNIFTY</option>
            <option value="FINNIFTY">FINNIFTY</option>
            <option value="SENSEX">SENSEX</option>
          </select>
          <select
            value={expiry}
            onChange={(e) => setExpiry(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100"
          >
            <option value="Nearest Weekly">Nearest Weekly (No Same-Day)</option>
            <option value="Monthly">Monthly</option>
          </select>
        </div>
        <div className="flex items-center gap-3 text-xs text-zinc-400">
          <span>ATM: <strong className="text-amber-400">--</strong></span>
          <span>PCR (Put OI / Call OI): <strong className="text-zinc-200">--</strong></span>
        </div>
      </div>

      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto">
        <table className="w-full text-xs text-center">
          <thead className="text-zinc-400 border-b border-zinc-800">
            <tr>
              <th className="py-2">Call OI</th>
              <th className="py-2">Call Vol</th>
              <th className="py-2">Call LTP</th>
              <th className="py-2 text-amber-400">Strike</th>
              <th className="py-2">Put LTP</th>
              <th className="py-2">Put Vol</th>
              <th className="py-2">Put OI</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td colSpan={7} className="py-8 text-center text-zinc-500">
                Options chain for {underlying} ({expiry}) requires live SmartAPI feed. No fabricated values shown.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
