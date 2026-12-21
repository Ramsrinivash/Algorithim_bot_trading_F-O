import { useEffect, useState } from "react";

interface Props {
  token: string;
}

export default function AdministrationOverviewView({ token }: Props) {
  const [overview, setOverview] = useState<Record<string, any> | null>(null);
  const [readiness, setReadiness] = useState<Record<string, any> | null>(null);
  const [error, setError] = useState<string | null>(null);

  const headers = { Authorization: `Bearer ${token}` };

  useEffect(() => {
    Promise.all([
      fetch("/api/v1/admin/overview", { headers }),
      fetch("/api/v1/admin/readiness-summary", { headers }),
    ])
      .then(async ([oRes, rRes]) => {
        if (oRes.ok) setOverview(await oRes.json());
        if (rRes.ok) setReadiness(await rRes.json());
      })
      .catch((e) => setError(e?.message || "Failed to load administration overview"));
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 bg-[#14171c] border border-zinc-800 rounded-xl p-4">
        <div>
          <h2 className="text-base font-bold text-white">Administration Overview</h2>
          <p className="text-xs text-zinc-400">
            Platform health, broker connectivity &amp; live-authorization status.
          </p>
        </div>
        <span className="px-3 py-1 rounded text-xs font-bold bg-emerald-900/50 text-emerald-300 border border-emerald-700/60">
          {overview?.operating_mode ?? "PAPER"} MODE — LIVE DISABLED
        </span>
      </div>

      {error && (
        <div className="bg-rose-900/30 border border-rose-700 text-rose-200 px-4 py-2 rounded-lg text-xs">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {Object.entries(overview?.components || {}).map(([k, v]) => (
          <div key={k} className="bg-[#14171c] border border-zinc-800 rounded-xl p-3">
            <div className="text-[11px] text-zinc-400 uppercase">{k.replace(/_/g, " ")}</div>
            <div className="text-sm font-bold text-emerald-400 mt-1">{String(v)}</div>
          </div>
        ))}
      </div>

      <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-2 text-xs">
        <div className="font-semibold text-amber-400">External Approval Gates (Live Pilot)</div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
          {Object.entries(readiness?.external_approvals || {}).map(([gate, st]) => (
            <div key={gate} className="p-2.5 rounded-lg bg-zinc-900 border border-zinc-800 flex justify-between">
              <span className="text-zinc-300">{gate}</span>
              <span className="text-amber-300 font-bold">{String(st)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
