export default function BacktestView({ title }: { title: string }) {
  return (
    <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-bold text-amber-400">{title}</h2>
        <span className="text-xs text-zinc-400">In-Sample / Out-of-Sample • No Look-Ahead</span>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
        <div className="p-3 rounded-lg bg-[#181B24]">
          <div className="text-zinc-500">Net P&L</div>
          <div className="font-bold text-zinc-200 mt-1">₹0.00</div>
        </div>
        <div className="p-3 rounded-lg bg-[#181B24]">
          <div className="text-zinc-500">Win Rate</div>
          <div className="font-bold text-zinc-200 mt-1">--%</div>
        </div>
        <div className="p-3 rounded-lg bg-[#181B24]">
          <div className="text-zinc-500">Profit Factor</div>
          <div className="font-bold text-zinc-200 mt-1">--</div>
        </div>
        <div className="p-3 rounded-lg bg-[#181B24]">
          <div className="text-zinc-500">Max Drawdown</div>
          <div className="font-bold text-zinc-200 mt-1">₹0.00</div>
        </div>
      </div>
      <p className="text-xs text-zinc-500">
        Select historical candles, date range, and strategy to run chronological backtesting with charges and slippage.
      </p>
    </div>
  );
}
