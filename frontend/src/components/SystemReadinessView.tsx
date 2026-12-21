import { useEffect, useState } from "react";

export default function SystemReadinessView({ token }: { token: string }) {
  const [readiness, setReadiness] = useState<any>(null);
  const [compliance, setCompliance] = useState<any>(null);

  useEffect(() => {
    const headers = { Authorization: `Bearer ${token}` };
    Promise.all([
      fetch("/api/v1/system/readiness", { headers }).then((r) => (r.ok ? r.json() : null)),
      fetch("/api/v1/system/compliance-checklist", { headers }).then((r) => (r.ok ? r.json() : null)),
    ])
      .then(([r, c]) => {
        setReadiness(r);
        setCompliance(c);
      })
      .catch(() => {});
  }, [token]);

  return (
    <div className="space-y-4">
      <div className="bg-rose-950/40 border border-rose-800 rounded-xl p-4 flex items-center justify-between">
        <span className="text-sm font-bold text-rose-300">LIVE TRADING DISABLED</span>
        <span className="px-2.5 py-0.5 rounded bg-emerald-500/20 text-emerald-400 text-xs font-bold">PAPER MODE ACTIVE</span>
      </div>

      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 space-y-3">
        <h3 className="text-sm font-semibold text-amber-400">System Readiness Checks</h3>
        <div className="space-y-2 text-xs">
          {(readiness?.checks ?? []).map((c: any) => (
            <div key={c.item} className="flex items-center justify-between p-2.5 rounded bg-[#181B24]">
              <div>
                <div className="font-semibold text-zinc-200">{c.item}</div>
                <div className="text-zinc-400">{c.reason}</div>
              </div>
              <span
                className={`px-2 py-0.5 rounded font-bold text-[10px] ${
                  c.status === "PASS"
                    ? "bg-emerald-500/20 text-emerald-400"
                    : c.status === "WARNING"
                    ? "bg-amber-500/20 text-amber-400"
                    : "bg-rose-500/20 text-rose-400"
                }`}
              >
                {c.status}
              </span>
            </div>
          ))}
        </div>
      </div>

      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 space-y-3">
        <h3 className="text-sm font-semibold text-amber-400">Compliance Checklist</h3>
        <div className="space-y-2 text-xs">
          {(compliance?.items ?? []).map((item: any) => (
            <div key={item.requirement} className="flex items-center justify-between p-2.5 rounded bg-[#181B24]">
              <span className="text-zinc-200">{item.requirement}</span>
              <span className="text-amber-400 font-semibold">{item.status}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
