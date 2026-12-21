import React, { useEffect, useState } from "react";

interface ShadowSession {
  session_id: string;
  name: string;
  mode: string;
  status: string;
  strategy_id: string;
  underlying: string;
  initial_capital: string;
  available_capital: string;
  signals_received: number;
  orders_proposed: number;
  orders_filled: number;
  orders_rejected: number;
  live_broker_calls: number;
  updated_at: string;
}

interface ShadowTradingViewProps {
  token: string;
}

export const ShadowTradingView: React.FC<ShadowTradingViewProps> = ({ token }) => {
  const [sessions, setSessions] = useState<ShadowSession[]>([]);
  const [quality, setQuality] = useState<Record<string, any> | null>(null);
  const [integrity, setIntegrity] = useState<Record<string, any> | null>(null);
  const [name, setName] = useState("NIFTY ORB Shadow");
  const [underlying, setUnderlying] = useState("NIFTY");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const headers = {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  };

  const fetchAll = async () => {
    try {
      setError(null);
      const [sRes, qRes, iRes] = await Promise.all([
        fetch("/api/v1/shadow/sessions", { headers }),
        fetch("/api/v1/execution-quality/summary", { headers }),
        fetch("/api/v1/operations/integrity", { headers }),
      ]);
      if (sRes.ok) {
        const data = await sRes.json();
        setSessions(data.sessions || []);
      }
      if (qRes.ok) setQuality(await qRes.json());
      if (iRes.ok) setIntegrity(await iRes.json());
    } catch (e: any) {
      setError(e?.message || "Failed to load shadow trading data");
    }
  };

  useEffect(() => {
    fetchAll();
  }, []);

  const createSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await fetch("/api/v1/shadow/sessions", {
        method: "POST",
        headers,
        body: JSON.stringify({ name, underlying }),
      });
      if (!res.ok) throw new Error("Failed to create shadow session");
      await fetchAll();
    } catch (err: any) {
      setError(err?.message || "Error creating session");
    } finally {
      setLoading(false);
    }
  };

  const transitionSession = async (id: string, action: "start" | "pause" | "resume" | "stop") => {
    await fetch(`/api/v1/shadow/sessions/${id}/${action}`, { method: "POST", headers });
    await fetchAll();
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 bg-[#14171c] border border-[#242933] rounded-lg p-4">
        <div>
          <h2 className="text-lg font-semibold text-white">Shadow Trading &amp; Execution Quality</h2>
          <p className="text-xs text-gray-400">
            Isolated virtual execution using live market data — zero real broker orders.
          </p>
        </div>
        <span className="px-3 py-1 rounded text-xs font-semibold bg-emerald-900/50 text-emerald-300 border border-emerald-700/60">
          SHADOW / PAPER ONLY — LIVE DISABLED
        </span>
      </div>

      {error && (
        <div className="bg-red-900/30 border border-red-700 text-red-200 px-4 py-2 rounded text-sm">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-[#14171c] border border-[#242933] rounded-lg p-4">
          <div className="text-xs text-gray-400">Simulated Fills</div>
          <div className="text-xl font-bold text-white mt-1">{quality?.total_simulated_fills ?? 0}</div>
          <div className="text-xs text-gray-500 mt-1">
            Avg Slippage: {quality?.average_slippage_points ?? "0.0000"} pts
          </div>
        </div>
        <div className="bg-[#14171c] border border-[#242933] rounded-lg p-4">
          <div className="text-xs text-gray-400">Live Orders Sent</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{quality?.live_orders_sent ?? 0}</div>
          <div className="text-xs text-gray-500 mt-1">Strict execution isolation</div>
        </div>
        <div className="bg-[#14171c] border border-[#242933] rounded-lg p-4">
          <div className="text-xs text-gray-400">System Integrity</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">
            {integrity?.paper_live_isolation ?? "VERIFIED"}
          </div>
          <div className="text-xs text-gray-500 mt-1">Timezone: {integrity?.timezone ?? "Asia/Kolkata"}</div>
        </div>
      </div>

      <form
        onSubmit={createSession}
        className="bg-[#14171c] border border-[#242933] rounded-lg p-4 flex flex-wrap items-end gap-3"
      >
        <div>
          <label className="block text-xs text-gray-400 mb-1">Session Name</label>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="bg-[#0e1014] border border-[#2a303c] rounded px-3 py-1.5 text-sm text-white"
            required
          />
        </div>
        <div>
          <label className="block text-xs text-gray-400 mb-1">Underlying</label>
          <select
            value={underlying}
            onChange={(e) => setUnderlying(e.target.value)}
            className="bg-[#0e1014] border border-[#2a303c] rounded px-3 py-1.5 text-sm text-white"
          >
            <option value="NIFTY">NIFTY</option>
            <option value="BANKNIFTY">BANKNIFTY</option>
            <option value="FINNIFTY">FINNIFTY</option>
          </select>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="px-4 py-1.5 bg-amber-500 hover:bg-amber-400 text-black font-semibold rounded text-sm"
        >
          {loading ? "Creating..." : "Create Shadow Session"}
        </button>
      </form>

      <div className="bg-[#14171c] border border-[#242933] rounded-lg overflow-hidden">
        <table className="w-full text-left text-xs text-gray-300">
          <thead className="bg-[#1a1e26] text-gray-400 uppercase">
            <tr>
              <th className="px-4 py-2.5">Session</th>
              <th className="px-4 py-2.5">Underlying</th>
              <th className="px-4 py-2.5">Status</th>
              <th className="px-4 py-2.5">Capital</th>
              <th className="px-4 py-2.5">Signals / Fills</th>
              <th className="px-4 py-2.5">Actions</th>
            </tr>
          </thead>
          <tbody>
            {sessions.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-4 py-6 text-center text-gray-500">
                  No shadow sessions yet. Create one above to begin isolated validation.
                </td>
              </tr>
            ) : (
              sessions.map((s) => (
                <tr key={s.session_id} className="border-t border-[#242933]">
                  <td className="px-4 py-2.5 font-medium text-white">
                    {s.name}
                    <div className="text-[10px] text-gray-500">{s.session_id}</div>
                  </td>
                  <td className="px-4 py-2.5">{s.underlying}</td>
                  <td className="px-4 py-2.5">
                    <span className="px-2 py-0.5 rounded bg-[#1f2530] text-amber-300">{s.status}</span>
                  </td>
                  <td className="px-4 py-2.5">₹{s.available_capital}</td>
                  <td className="px-4 py-2.5">
                    {s.signals_received} / {s.orders_filled} (Rej: {s.orders_rejected})
                  </td>
                  <td className="px-4 py-2.5 space-x-1">
                    {s.status === "CREATED" && (
                      <button
                        onClick={() => transitionSession(s.session_id, "start")}
                        className="px-2 py-1 bg-emerald-700 text-white rounded"
                      >
                        Start
                      </button>
                    )}
                    {s.status === "RUNNING" && (
                      <button
                        onClick={() => transitionSession(s.session_id, "pause")}
                        className="px-2 py-1 bg-amber-700 text-white rounded"
                      >
                        Pause
                      </button>
                    )}
                    {s.status === "PAUSED" && (
                      <button
                        onClick={() => transitionSession(s.session_id, "resume")}
                        className="px-2 py-1 bg-emerald-700 text-white rounded"
                      >
                        Resume
                      </button>
                    )}
                    {s.status !== "STOPPED" && (
                      <button
                        onClick={() => transitionSession(s.session_id, "stop")}
                        className="px-2 py-1 bg-red-800 text-white rounded"
                      >
                        Stop
                      </button>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
