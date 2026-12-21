import { useEffect, useState } from "react";

interface Props {
  token: string;
}

export default function SystemLogsView({ token }: Props) {
  const [events, setEvents] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/v1/admin/operational-events?limit=100&offset=0", {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error("Failed to load operational logs"))))
      .then((d) => setEvents(d.events || []))
      .catch((e) => setError(e?.message || "Error loading logs"));
  }, []);

  const filtered = events.filter(
    (e) =>
      !search.trim() ||
      JSON.stringify(e).toLowerCase().includes(search.trim().toLowerCase())
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 bg-[#14171c] border border-zinc-800 rounded-xl p-4">
        <div>
          <h2 className="text-base font-bold text-white">System Logs &amp; Audit History</h2>
          <p className="text-xs text-zinc-400">
            Immutable operational &amp; audit events (Asia/Kolkata, secrets sanitized).
          </p>
        </div>
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search logs..."
          className="bg-zinc-900 border border-zinc-800 rounded-lg px-3 py-1.5 text-xs text-white"
        />
      </div>

      {error && <div className="bg-rose-900/30 border border-rose-700 text-rose-200 px-4 py-2 rounded-lg text-xs">{error}</div>}

      <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-2 text-xs">
        {filtered.length === 0 ? (
          <p className="text-zinc-500 text-center py-6">No operational log events recorded yet.</p>
        ) : (
          filtered.map((ev, idx) => (
            <div key={ev.event_id || idx} className="flex flex-wrap justify-between gap-2 border-b border-zinc-800/60 pb-1.5">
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
    </div>
  );
}
