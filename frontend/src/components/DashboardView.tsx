import NotificationPanel, { NotificationItem } from "./NotificationPanel";
import PriceChart from "./PriceChart";
import StatCard from "./StatCard";

interface DashboardViewProps {
  realizedPnl: number;
  unrealizedPnl: number;
  sl: number;
  target: number;
  lotSize: number;
  maxSl: number;
  onUpdateSlTarget: (sl: number, target: number) => void;
  notifications: NotificationItem[];
  onClearNotifications: () => void;
  trades: Array<{ symbol: string; side: string; entry: number; exit: number; pnl: number }>;
}

export default function DashboardView({
  realizedPnl,
  unrealizedPnl,
  sl,
  target,
  lotSize,
  maxSl,
  onUpdateSlTarget,
  notifications,
  onClearNotifications,
  trades,
}: DashboardViewProps) {
  const initialCapital = 50000;
  const availableBalance = initialCapital + realizedPnl;

  return (
    <div className="space-y-4">
      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard label="Initial Capital (Paper)" value="₹50,000.00" sub="Isolated Paper Account" tone="amber" />
        <StatCard label="Available Balance" value={`₹${availableBalance.toLocaleString("en-IN")}`} sub="Margin Free" />
        <StatCard
          label="Today's Realized P&L"
          value={`₹${realizedPnl.toFixed(2)}`}
          tone={realizedPnl >= 0 ? "profit" : "loss"}
          sub="Daily Limit: -₹1,000 / +₹2,000"
        />
        <StatCard
          label="Unrealized P&L"
          value={`₹${unrealizedPnl.toFixed(2)}`}
          tone={unrealizedPnl >= 0 ? "profit" : "loss"}
          sub="Open Positions: 0"
        />
      </div>

      {/* Market Overview + Risk & Strategy Controls */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 bg-[#12151C] border border-zinc-800 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-amber-400">Market Overview (5-Min Chart)</h2>
            <span className="text-[11px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-400">No Live Feed Connected</span>
          </div>
          <PriceChart data={[]} />
        </div>

        <div className="space-y-4">
          <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 space-y-3">
            <h2 className="text-sm font-semibold text-amber-400">Risk Status & SL/Target</h2>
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
                max={maxSl}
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
                min={5}
                max={60}
                value={target}
                onChange={(e) => onUpdateSlTarget(sl, Number(e.target.value))}
                className="w-full accent-amber-400"
              />
            </div>
          </div>

          <NotificationPanel items={notifications} onClear={onClearNotifications} />
        </div>
      </div>

      {/* Open Positions, Recent Orders & Strategy Performance */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-amber-400 mb-2">Open Positions</h3>
          <p className="text-xs text-zinc-500 py-4 text-center">No open paper positions.</p>
        </div>

        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <h3 className="text-sm font-semibold text-amber-400 mb-2">Strategy Performance (Sample Summary)</h3>
          <div className="grid grid-cols-3 gap-2 text-xs pt-2">
            <div className="p-2.5 rounded bg-[#181B24]">
              <div className="text-zinc-500">Win Rate</div>
              <div className="font-bold text-zinc-200 mt-0.5">--%</div>
            </div>
            <div className="p-2.5 rounded bg-[#181B24]">
              <div className="text-zinc-500">Profit Factor</div>
              <div className="font-bold text-zinc-200 mt-0.5">--</div>
            </div>
            <div className="p-2.5 rounded bg-[#181B24]">
              <div className="text-zinc-500">Max Drawdown</div>
              <div className="font-bold text-zinc-200 mt-0.5">₹0.00</div>
            </div>
          </div>
        </div>
      </div>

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
