import { useEffect, useState } from "react";

export default function LivePilotView({ token }: { token: string }) {
  const [status, setStatus] = useState<any>(null);
  const [msg, setMsg] = useState("");

  const headers = { Authorization: `Bearer ${token}` };

  const loadStatus = () => {
    fetch("/api/v1/live-pilot/status", { headers })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => setStatus(d))
      .catch(() => {});
  };

  useEffect(() => {
    loadStatus();
  }, [token]);

  const tryAuthorize = async () => {
    const res = await fetch("/api/v1/live-pilot/authorize", { method: "POST", headers });
    const d = await res.json();
    setMsg(res.ok ? `Authorized: ${d.state}` : d.detail || "Authorization blocked");
    loadStatus();
  };

  return (
    <div className="space-y-4">
      <div className="bg-rose-950/40 border border-rose-800 rounded-xl p-4 flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-bold text-rose-300">LIVE EXECUTION REQUIRES EXPLICIT AUTHORIZATION</span>
        <span className="px-2.5 py-0.5 rounded bg-zinc-800 text-amber-400 text-xs font-bold">
          State: {status?.state ?? "PAPER_ONLY"}
        </span>
      </div>

      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-amber-400">External Approval Gate</h3>
          <button onClick={tryAuthorize} className="px-3 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold text-zinc-200">
            Request Pilot Authorization
          </button>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
          {Object.entries(status?.external_approvals ?? {}).map(([k, v]) => (
            <div key={k} className="flex justify-between p-2.5 rounded bg-[#181B24]">
              <span className="text-zinc-300">{k}</span>
              <span className="text-amber-400 font-bold">{String(v)}</span>
            </div>
          ))}
        </div>
        {msg && <p className="text-xs text-rose-400">{msg}</p>}
      </div>
    </div>
  );
}
