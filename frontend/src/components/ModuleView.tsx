import { useEffect, useState } from "react";

interface ModuleViewProps {
  moduleName: string;
  token: string;
}

const ENDPOINT_MAP: Record<string, string> = {
  Portfolio: "/api/v1/account",
  Orders: "/api/v1/orders?limit=20&offset=0",
  Positions: "/api/v1/positions?limit=20&offset=0",
  "Algo Execution": "/api/v1/strategies",
  Notifications: "/api/v1/notifications?limit=20&offset=0",
  Alerts: "/api/v1/notifications?limit=20&offset=0",
  "System Logs": "/api/v1/audit-logs?limit=20&offset=0",
  Reports: "/api/v1/reports/analytics",
  "Angel One Connection": "/health",
};

export default function ModuleView({ moduleName, token }: ModuleViewProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [data, setData] = useState<any>(null);

  const endpoint = ENDPOINT_MAP[moduleName];

  useEffect(() => {
    if (!endpoint) {
      setData(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError("");
    fetch(endpoint, {
      headers: endpoint === "/health" ? {} : { Authorization: `Bearer ${token}` },
    })
      .then(async (r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((json) => {
        if (!cancelled) setData(json);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || "Failed to load data");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [moduleName, endpoint, token]);

  const downloadCsv = async () => {
    const res = await fetch("/api/v1/reports/export.csv", {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "trades_report.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-bold text-amber-400">{moduleName}</h2>
        <div className="flex items-center gap-2">
          {moduleName === "Reports" && (
            <button
              onClick={downloadCsv}
              className="px-3 py-1 rounded bg-amber-400 hover:bg-amber-300 text-zinc-950 text-xs font-bold"
            >
              Export CSV
            </button>
          )}
          <span className="px-2.5 py-0.5 rounded bg-zinc-800 text-zinc-400 text-xs">
            PAPER MODE
          </span>
        </div>
      </div>

      {loading && <div className="animate-pulse h-24 rounded-lg bg-zinc-800/60" />}
      {error && <div className="p-3 rounded-lg bg-rose-950/50 border border-rose-800 text-xs text-rose-300">{error}</div>}

      {!loading && !error && data && (
        <pre className="p-4 rounded-lg bg-[#0B0D11] border border-zinc-800 text-xs text-zinc-300 overflow-x-auto">
          {JSON.stringify(data, null, 2)}
        </pre>
      )}

      {!loading && !error && !data && (
        <div className="border border-dashed border-zinc-700 rounded-xl p-8 text-center text-xs text-zinc-500">
          {moduleName} — waiting for live SmartAPI feed or user action. No fabricated prices shown.
        </div>
      )}
    </div>
  );
}
