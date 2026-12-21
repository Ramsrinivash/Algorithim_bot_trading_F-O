import { useEffect, useState } from "react";
import ConfirmModal from "./ConfirmModal";

export default function RiskDashboardView({ token }: { token: string }) {
  const [overview, setOverview] = useState<any>(null);
  const [maxLoss, setMaxLoss] = useState("1000.00");
  const [maxOrder, setMaxOrder] = useState("10000.00");
  const [maxPos, setMaxPos] = useState(3);
  const [stress, setStress] = useState<any>(null);

  const headers = { "Content-Type": "application/json", Authorization: `Bearer ${token}` };

  const loadOverview = async () => {
    const res = await fetch("/api/v1/risk/overview", { headers });
    if (res.ok) {
      const d = await res.json();
      setOverview(d);
      setMaxLoss(d.max_daily_loss);
      setMaxOrder(d.max_order_value);
      setMaxPos(d.max_open_positions);
    }
  };

  useEffect(() => {
    loadOverview();
  }, [token]);

  const saveLimits = async () => {
    await fetch("/api/v1/risk/limits", {
      method: "PUT",
      headers,
      body: JSON.stringify({ max_daily_loss: maxLoss, max_order_value: maxOrder, max_open_positions: maxPos }),
    });
    loadOverview();
  };

  const [killModalOpen, setKillModalOpen] = useState(false);

  const toggleKillSwitch = () => {
    setKillModalOpen(true);
  };

  const confirmKillSwitch = async () => {
    const ep = overview?.emergency_stop_active ? "reset" : "activate";
    setKillModalOpen(false);
    await fetch(`/api/v1/risk/kill-switch/${ep}`, { method: "POST", headers });
    loadOverview();
  };

  const runStressTest = async () => {
    const res = await fetch("/api/v1/risk/stress-test", {
      method: "POST",
      headers,
      body: JSON.stringify({ price_shock_pct: -5 }),
    });
    if (res.ok) setStress(await res.json());
  };

  return (
    <div className="space-y-4">
      <ConfirmModal
        open={killModalOpen}
        title={overview?.emergency_stop_active ? "Reset Emergency Kill Switch?" : "Activate Emergency Kill Switch?"}
        message={
          overview?.emergency_stop_active
            ? "This will allow strategies to resume PAPER entries after validation."
            : "This will immediately block all new entries while preserving open positions."
        }
        confirmLabel={overview?.emergency_stop_active ? "Yes, Reset" : "Yes, Activate"}
        danger={!overview?.emergency_stop_active}
        onConfirm={confirmKillSwitch}
        onCancel={() => setKillModalOpen(false)}
      />
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Simulation Capital</div>
          <div className="text-xl font-bold text-amber-400 mt-1">₹{overview?.simulation_capital ?? "50000.00"}</div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Max Daily Loss</div>
          <div className="text-xl font-bold text-rose-400 mt-1">₹{overview?.max_daily_loss ?? "1000.00"}</div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Open / Max Positions</div>
          <div className="text-xl font-bold text-zinc-100 mt-1">
            {overview?.open_positions ?? 0} / {overview?.max_open_positions ?? 3}
          </div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Emergency Stop</div>
          <div className={`text-xl font-bold mt-1 ${overview?.emergency_stop_active ? "text-rose-400" : "text-emerald-400"}`}>
            {overview?.emergency_stop_active ? "ACTIVE" : "INACTIVE"}
          </div>
        </div>
      </div>

      {/* Configurable Limits & Kill Switch */}
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 space-y-3 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-amber-400">Global Risk Limits (PAPER)</h3>
          <div className="flex gap-2">
            <button onClick={runStressTest} className="px-3 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-200 font-semibold">
              Run -5% Stress Test
            </button>
            <button onClick={toggleKillSwitch} className="px-3 py-1.5 rounded bg-rose-600 hover:bg-rose-500 text-white font-bold">
              {overview?.emergency_stop_active ? "Reset Kill Switch" : "Activate Kill Switch"}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
          <div>
            <label className="block text-zinc-400 mb-1">Max Daily Loss (₹)</label>
            <input value={maxLoss} onChange={(e) => setMaxLoss(e.target.value)} className="w-full px-3 py-1.5 rounded bg-[#181B24] border border-zinc-700 text-zinc-100" />
          </div>
          <div>
            <label className="block text-zinc-400 mb-1">Max Order Value (₹)</label>
            <input value={maxOrder} onChange={(e) => setMaxOrder(e.target.value)} className="w-full px-3 py-1.5 rounded bg-[#181B24] border border-zinc-700 text-zinc-100" />
          </div>
          <div>
            <label className="block text-zinc-400 mb-1">Max Open Positions</label>
            <input type="number" value={maxPos} onChange={(e) => setMaxPos(Number(e.target.value))} className="w-full px-3 py-1.5 rounded bg-[#181B24] border border-zinc-700 text-zinc-100" />
          </div>
          <div className="flex items-end">
            <button onClick={saveLimits} className="w-full py-1.5 rounded bg-amber-400 hover:bg-amber-300 text-zinc-950 font-bold">
              Update Limits
            </button>
          </div>
        </div>

        {stress && (
          <div className="p-3 rounded bg-[#181B24] text-zinc-300">
            <strong>Scenario Estimate ({stress.price_shock_pct}%):</strong> Estimated Impact ₹{stress.estimated_portfolio_impact} ({stress.label})
          </div>
        )}
      </div>

      {/* Risk Event History */}
      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5">
        <h3 className="text-sm font-semibold text-amber-400 mb-2">Risk Event History</h3>
        {(overview?.risk_events ?? []).length === 0 ? (
          <p className="text-xs text-zinc-500">No risk events recorded.</p>
        ) : (
          <ul className="text-xs text-zinc-300 space-y-1">
            {overview.risk_events.map((ev: string, i: number) => (
              <li key={i} className="p-2 rounded bg-[#181B24]">{ev}</li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
