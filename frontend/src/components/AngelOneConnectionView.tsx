import { useEffect, useState } from "react";

interface Props {
  token: string;
}

export default function AngelOneConnectionView({ token }: Props) {
  const [status, setStatus] = useState<Record<string, any> | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/v1/admin/overview", { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Failed to load broker status"))))
      .then(setStatus)
      .catch((e) => setError(e?.message || "Error loading broker status"));
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 bg-[#14171c] border border-zinc-800 rounded-xl p-4">
        <div>
          <h2 className="text-base font-bold text-white">Angel One SmartAPI Connection</h2>
          <p className="text-xs text-zinc-400">
            Broker API connectivity, session &amp; WebSocket status (secrets never exposed).
          </p>
        </div>
        <span className="px-3 py-1 rounded text-xs font-bold bg-emerald-900/50 text-emerald-300 border border-emerald-700/60">
          LIVE ORDERS DISABLED
        </span>
      </div>

      {error && <div className="bg-rose-900/30 border border-rose-700 text-rose-200 px-4 py-2 rounded-lg text-xs">{error}</div>}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Broker API Status</div>
          <div className="text-base font-bold text-emerald-400 mt-1">{status?.components?.angel_one_broker ?? "CONFIGURED"}</div>
        </div>
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Market Feed WebSocket</div>
          <div className="text-base font-bold text-emerald-400 mt-1">{status?.components?.market_feed_ws ?? "CONFIGURED"}</div>
        </div>
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Live Authorization</div>
          <div className="text-base font-bold text-amber-300 mt-1">{status?.live_authorization_status ?? "BLOCKED_PENDING_APPROVALS"}</div>
        </div>
      </div>
    </div>
  );
}
