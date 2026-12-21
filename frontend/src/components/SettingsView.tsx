import { useEffect, useState } from "react";

interface Props {
  token: string;
}

type SettingsTab = "general" | "trading" | "market" | "notifications" | "display" | "security" | "history";

export default function SettingsView({ token }: Props) {
  const [tab, setTab] = useState<SettingsTab>("general");
  const [settings, setSettings] = useState<Record<string, any> | null>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const headers = { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };

  const loadAll = async () => {
    try {
      setError(null);
      const [sRes, hRes] = await Promise.all([
        fetch("/api/v1/settings/", { headers }),
        fetch("/api/v1/settings/history", { headers }),
      ]);
      if (sRes.ok) setSettings(await sRes.json());
      if (hRes.ok) setHistory((await hRes.json()).history || []);
    } catch (e: any) {
      setError(e?.message || "Failed to load settings");
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const saveSection = async (section: string, body: Record<string, any>) => {
    setMsg(null);
    setError(null);
    const res = await fetch(`/api/v1/settings/${section}`, {
      method: "PUT",
      headers,
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      const d = await res.json().catch(() => ({}));
      setError(d.detail || "Failed to save settings");
      return;
    }
    setMsg("Settings saved.");
    await loadAll();
  };

  const resetDefaults = async () => {
    if (!window.confirm("Reset all configurable settings to safe PAPER defaults?")) return;
    await fetch("/api/v1/settings/reset-defaults", {
      method: "POST",
      headers,
      body: JSON.stringify({ confirm: true }),
    });
    setMsg("Settings reset to defaults.");
    await loadAll();
  };

  const tabs: Array<{ id: SettingsTab; label: string }> = [
    { id: "general", label: "General" },
    { id: "trading", label: "Trading Preferences" },
    { id: "market", label: "Market Data" },
    { id: "notifications", label: "Notifications" },
    { id: "display", label: "Display" },
    { id: "security", label: "Security" },
    { id: "history", label: "Change History" },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 bg-[#14171c] border border-zinc-800 rounded-xl p-4">
        <div>
          <h2 className="text-base font-bold text-white">Application Settings</h2>
          <p className="text-xs text-zinc-400">
            Single-user configuration — PAPER default, LIVE disabled.
          </p>
        </div>
        <button
          onClick={resetDefaults}
          className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs text-zinc-200 font-semibold"
        >
          Reset to Defaults
        </button>
      </div>

      {msg && <div className="bg-emerald-900/30 border border-emerald-700 text-emerald-200 px-4 py-2 rounded-lg text-xs">{msg}</div>}
      {error && <div className="bg-rose-900/30 border border-rose-700 text-rose-200 px-4 py-2 rounded-lg text-xs">{error}</div>}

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

      {tab === "general" && settings?.general && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-3 text-xs">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <label className="block text-zinc-400 mb-1">Timezone</label>
              <input value={settings.general.timezone} disabled className="w-full bg-zinc-900 border border-zinc-800 rounded px-3 py-1.5 text-zinc-400" />
            </div>
            <div>
              <label className="block text-zinc-400 mb-1">Dashboard Refresh (sec)</label>
              <input
                type="number"
                value={settings.general.dashboard_refresh_seconds}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    general: { ...settings.general, dashboard_refresh_seconds: Number(e.target.value) },
                  })
                }
                className="w-full bg-zinc-900 border border-zinc-800 rounded px-3 py-1.5 text-white"
              />
            </div>
          </div>
          <button
            onClick={() => saveSection("general", settings.general)}
            className="px-4 py-1.5 rounded-lg bg-amber-400 text-zinc-950 font-bold"
          >
            Save General
          </button>
        </div>
      )}

      {tab === "trading" && settings?.trading && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-3 text-xs">
          <div className="p-2.5 rounded bg-amber-900/20 border border-amber-700/50 text-amber-200">
            LIVE trading authorization is managed separately and cannot be enabled from Settings.
          </div>
          <div className="text-zinc-300">Default Execution Mode: <span className="text-emerald-400 font-bold">PAPER</span></div>
          <div className="text-zinc-300">Default Product Type: <span className="text-white font-semibold">{settings.trading.default_product_type}</span></div>
          <button
            onClick={() => saveSection("trading", settings.trading)}
            className="px-4 py-1.5 rounded-lg bg-amber-400 text-zinc-950 font-bold"
          >
            Save Trading Preferences
          </button>
        </div>
      )}

      {tab === "market" && settings?.market_data && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-3 text-xs text-zinc-300">
          <div>Default Exchange: <span className="text-white font-semibold">{settings.market_data.default_exchange}</span></div>
          <div>Default Market Watch: <span className="text-white font-semibold">{settings.market_data.default_market_watch}</span></div>
          <button
            onClick={() => saveSection("market-data", settings.market_data)}
            className="px-4 py-1.5 rounded-lg bg-amber-400 text-zinc-950 font-bold"
          >
            Save Market Data
          </button>
        </div>
      )}

      {tab === "notifications" && settings?.notifications && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-3 text-xs text-zinc-300">
          <p className="text-zinc-400">Critical safety alerts remain visible even if optional sounds are disabled.</p>
          <button
            onClick={() => saveSection("notifications", settings.notifications)}
            className="px-4 py-1.5 rounded-lg bg-amber-400 text-zinc-950 font-bold"
          >
            Save Notifications
          </button>
        </div>
      )}

      {tab === "display" && settings?.display && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-3 text-xs text-zinc-300">
          <div>Theme: <span className="text-white font-semibold">{settings.display.theme}</span></div>
          <div>Density: <span className="text-white font-semibold">{settings.display.density}</span></div>
          <button
            onClick={() => saveSection("display", settings.display)}
            className="px-4 py-1.5 rounded-lg bg-amber-400 text-zinc-950 font-bold"
          >
            Save Display
          </button>
        </div>
      )}

      {tab === "security" && settings?.security && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-3 text-xs text-zinc-300">
          <div>Session Timeout: <span className="text-white font-semibold">{settings.security.session_timeout_minutes} minutes</span></div>
          <div className="text-zinc-400">Angel One broker credentials and sessions are managed in Angel One Connection.</div>
          <button
            onClick={() => saveSection("security", settings.security)}
            className="px-4 py-1.5 rounded-lg bg-amber-400 text-zinc-950 font-bold"
          >
            Save Security
          </button>
        </div>
      )}

      {tab === "history" && (
        <div className="bg-[#14171c] border border-zinc-800 rounded-xl p-4 space-y-2 text-xs">
          {history.length === 0 ? (
            <p className="text-zinc-500 text-center py-4">No settings changes recorded yet.</p>
          ) : (
            history.map((h, i) => (
              <div key={i} className="flex justify-between border-b border-zinc-800/60 pb-1.5 text-zinc-300">
                <span className="text-amber-300 font-semibold">{h.category}.{h.setting}</span>
                <span>{h.previous_value} → {h.new_value}</span>
                <span className="text-zinc-500">{h.changed_at}</span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
