import { useState } from "react";

const SEGMENTS = ["Index", "Stock F&O", "Futures", "Options"] as const;

export default function MarketWatchView() {
  const [segment, setSegment] = useState<(typeof SEGMENTS)[number]>("Index");

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#12151C] border border-zinc-800 rounded-xl p-4">
        <div className="flex flex-wrap gap-2">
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
        </div>
        <span className="px-2.5 py-1 rounded bg-zinc-800 text-zinc-400 text-[11px]">
          Data Status: Waiting for Live SmartAPI Feed
        </span>
      </div>

      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="text-zinc-400 border-b border-zinc-800">
            <tr>
              <th className="py-2">Symbol</th>
              <th className="py-2">LTP</th>
              <th className="py-2">Change (%)</th>
              <th className="py-2">OHLC</th>
              <th className="py-2">Volume</th>
              <th className="py-2">OI</th>
              <th className="py-2">Bid / Ask</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td colSpan={7} className="py-8 text-center text-zinc-500">
                No live {segment} ticks received yet. Connect Angel One SmartAPI to stream real-time market data.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
