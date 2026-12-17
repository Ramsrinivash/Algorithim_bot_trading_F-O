export default function RiskDashboardView() {
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Simulation Capital</div>
          <div className="text-xl font-bold text-amber-400 mt-1">₹50,000.00</div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Max Daily Loss</div>
          <div className="text-xl font-bold text-rose-400 mt-1">₹1,000.00</div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Max Open Positions</div>
          <div className="text-xl font-bold text-zinc-100 mt-1">3</div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Max Order Value</div>
          <div className="text-xl font-bold text-zinc-100 mt-1">₹10,000.00</div>
        </div>
      </div>

      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 space-y-2">
        <h3 className="text-sm font-semibold text-amber-400">Risk Controls Active</h3>
        <ul className="text-xs text-zinc-300 space-y-1 list-disc list-inside">
          <li>Duplicate order prevention & trading time window (09:15–14:30 IST)</li>
          <li>Max consecutive losses lock & trailing stop-loss support</li>
          <li>Emergency stop blocks new entries while preserving safe exit of open positions</li>
        </ul>
      </div>
    </div>
  );
}
