import { useEffect, useState } from "react";

interface Props {
  token: string;
}

type ExecTab = "overview" | "control" | "signals" | "executions" | "health" | "history";

export default function AlgoExecutionView({ token }: Props) {
  const [tab, setTab] = useState<ExecTab>("overview");
  const [mode, setMode] = useState<"PAPER" | "LIVE">("PAPER");
  const [summary, setSummary] = useState<Record<string, any> | null>(null);
  const [strategies, setStrategies] = useState<any[]>([]);
  const [signals, setSignals] = useState<any[]>([]);
  const [executions, setExecutions] = useState<any[]>([]);
  const [health, setHealth] = useState<any[]>([]);
  const [events, setEvents] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  const headers = { Authorization: `Bearer ${token}` };

  const loadAll = async () => {
    try {
      setError(null);
      const [sumRes, strRes, sigRes, exRes, hRes, evRes] = await Promise.all([
        fetch(`/api/v1/algo-execution/summary?mode=${mode}`, { headers }),
        fetch(`/api/v1/algo-execution/strategies`, { headers }),
        fetch(`/api/v1/algo-execution/signals`, { headers }),
        fetch(`/api/v1/algo-execution/executions?mode=${mode}`, { headers }),
        fetch(`/api/v1/algo-execution/health`, { headers }),
        fetch(`/api/v1/algo-execution/events`, { headers }),
      ]);
      if (sumRes.ok) setSummary(await sumRes.json());
      if (strRes.ok) setStrategies((await strRes.json()).strategies || []);
      if (sigRes.ok) setSignals((await sigRes.json()).signals || []);
      if (exRes.ok) setExecutions((await exRes.json()).executions || []);
      if (hRes.ok) setHealth((await hRes.json()).strategies || []);
      if (evRes.ok) setEvents((await evRes.json()).events || []);
    } catch (e: any) {
      setError(e?.message || "Failed to load Algo Execution data");
    }
  };

  useEffect(() => {
    loadAll();
  }, [mode]);

  const act = async (id: string, action: "enable" | "disable" | "start" | "pause" | "resume" | "stop") => {
    const res = await fetch(`/api/v1/algo-execution/strategies/${id}/${action}`, {
      method: "POST",
      headers,
    });
    if (!res.ok) {
      const d = await res.json().catch(() => ({}));
      setError(d.detail || `Action ${action} failed`);
      return;
    }
    await loadAll();
  };

  const tabs: Array<{ id: ExecTab; label: string }> = [
    { id: "overview", label: "Execution Overview" },
    { id: "control", label: "Strategy Control" },
    { id: "signals", label: "Signal Monitor" },
    { id: "executions", label: "Execution Monitor" },
    { id: "health", label: "Strategy Health" },
    { id: "history", label: "Execution History" },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 bg-[#14171c] border border-zinc-800 rounded-xl p-4">
        <div>
          <h2 className="text-base font-bold text-white">Algo Execution Control Center</h2>
          <p className="text-xs text-zinc-400">
            Automated strategy orchestration ({mode} mode — LIVE disabled).
          </p>
        </div>
        <div className="inline-flex rounded-lg bg-zinc-900 border border-zinc-800 p-0.5 text-xs font-bold">
          {(["PAPER", "LIVE"] as const).map((m) => (
            <button
              key={m}
              onClick={() => m === "PAPER" && setMode(m)}
              disabled={m === "LIVE"}
              title={m === "LIVE" ? "LIVE mode requires Live Pilot authorization" : "PAPER mode"}
              className={`px-3 py-1 rounded-md transition ${
                mode === m ? "bg-emerald-500 text-zinc-950" : "text-zinc-500 cursor-not-allowed"
              }`}
            >
              {m}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="bg-rose-900/30 border border-rose-700 text-rose-200 px-4 py-2 rounded-lg text-xs">
          {error}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2 border-b border-zinc-800 pb-2">
        {tabs.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
              tab === t.id
                ? "bg-amber-400 text-zinc-950"
                : "bg-zinc-900 text-zinc-400 hover:text-white border border-zinc-800"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          {[
            { label: "Total Strategies", value: summary?.total_strategies ?? 0 },
            { label: "Enabled", value: summary?.enabled_strategies ?? 0 },
            { label: "Running", value: summary?.running_strategies ?? 0 },
            { label: "Paused", value: summary?.paused_strategies ?? 0 },
            { label: "Signals Today", value: summary?.signals_today ?? 0 },
            { label: "Risk Approved", value: summary?.approved_signals ?? 0 },
            { label: "Risk Rejected", value: summary?.rejected_signals ?? 0 },
            { label: "Orders Executed", value: summary?.orders_executed ?? 0 },
            { label: "Open Positions", value: summary?.open_positions ?? 0 },
            { label: "Today's P&L", value: `₹${summary?.today_pnl ?? "0.00"}` },
          ].map((c) => (
            <div key={c.label} className="bg-[#14171c] border border-zinc-800 rounded-xl p-3">
              <div className="text-[11px] text-zinc-400">{c.label}</div>
              <div className="text-lg font-bold text-white mt-1">{c.value}</div>
            </div>
          ))}
        </div>
      )}

      {tab === "control" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl overflow-hidden">
          <table className="w-full text-left text-xs text-zinc-300">
            <thead className="bg-zinc-900 text-zinc-400 uppercase">
              <tr>
                <th className="px-4 py-2.5">Strategy</th>
                <th className="px-4 py-2.5">Type</th>
                <th className="px-4 py-2.5">Instruments</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Actions</th>
              </tr>
            </thead>
            <tbody>
              {strategies.map((s) => (
                <tr key={s.strategy_id} className="border-t border-zinc-800">
                  <td className="px-4 py-2.5 font-semibold text-white">{s.name}</td>
                  <td className="px-4 py-2.5">{s.strategy_type}</td>
                  <td className="px-4 py-2.5">{(s.instruments || []).join(", ")}</td>
                  <td className="px-4 py-2.5">
                    <span className="px-2 py-0.5 rounded bg-zinc-800 text-amber-300">{s.status}</span>
                  </td>
                  <td className="px-4 py-2.5 space-x-1">
                    {s.status === "DISABLED" && (
                      <button onClick={() => act(s.strategy_id, "enable")} className="px-2 py-1 rounded bg-zinc-700 text-white">
                        Enable
                      </button>
                    )}
                    {(s.status === "ENABLED" || s.status === "STOPPED") && (
                      <>
                        <button onClick={() => act(s.strategy_id, "start")} className="px-2 py-1 rounded bg-emerald-700 text-white">
                          Start
                        </button>
                        <button onClick={() => act(s.strategy_id, "disable")} className="px-2 py-1 rounded bg-zinc-800 text-zinc-300">
                          Disable
                        </button>
                      </>
                    )}
                    {s.status === "RUNNING" && (
                      <>
                        <button onClick={() => act(s.strategy_id, "pause")} className="px-2 py-1 rounded bg-amber-700 text-white">
                          Pause
                        </button>
                        <button onClick={() => act(s.strategy_id, "stop")} className="px-2 py-1 rounded bg-rose-800 text-white">
                          Stop
                        </button>
                      </>
                    )}
                    {s.status === "PAUSED" && (
                      <>
                        <button onClick={() => act(s.strategy_id, "resume")} className="px-2 py-1 rounded bg-emerald-700 text-white">
                          Resume
                        </button>
                        <button onClick={() => act(s.strategy_id, "stop")} className="px-2 py-1 rounded bg-rose-800 text-white">
                          Stop
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "signals" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-6 text-center text-xs text-zinc-500">
          {signals.length === 0 ? "No live strategy signals recorded yet." : `${signals.length} signals recorded.`}
        </div>
      )}

      {tab === "executions" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-6 text-center text-xs text-zinc-500">
          {executions.length === 0 ? `No ${mode} executions recorded yet.` : `${executions.length} executions recorded.`}
        </div>
      )}

      {tab === "health" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-2">
          {health.map((h) => (
            <div key={h.strategy_id} className="flex justify-between items-center text-xs border-b border-zinc-800 pb-2">
              <span className="text-white font-semibold">{h.name}</span>
              <span className="text-emerald-400">{h.health_status}</span>
            </div>
          ))}
        </div>
      )}

      {tab === "history" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-2">
          {events.length === 0 ? (
            <p className="text-xs text-zinc-500 text-center py-4">No execution history events yet.</p>
          ) : (
            events.map((ev) => (
              <div key={ev.event_id} className="flex justify-between text-xs border-b border-zinc-800/60 pb-1.5">
                <span className="text-amber-300 font-semibold">{ev.event}</span>
                <span className="text-zinc-300">{ev.detail}</span>
                <span className="text-zinc-500">
                  {ev.timestamp
                    ? new Date(ev.timestamp).toLocaleString("en-IN", {
                        timeZone: "Asia/Kolkata",
                        day: "2-digit",
                        month: "short",
                        year: "numeric",
                        hour: "2-digit",
                        minute: "2-digit",
                        second: "2-digit",
                        hour12: true,
                      })
                    : "—"}
                </span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
