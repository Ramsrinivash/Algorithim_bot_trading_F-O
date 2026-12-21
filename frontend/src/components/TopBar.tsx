import { useState } from "react";
import { NotificationItem } from "./NotificationPanel";

interface TopBarProps {
  pageTitle: string;
  tradingMode: "PAPER" | "LIVE";
  wsConnected: boolean;
  killSwitch: boolean;
  notifications: NotificationItem[];
  onClearNotifications: () => void;
  onOpenMobileMenu: () => void;
  onSelectPaper: () => void;
  onRequestLive: () => void;
  onKillSwitch: () => void;
  onLogout: () => void;
}

export default function TopBar({
  pageTitle,
  tradingMode,
  wsConnected,
  killSwitch,
  notifications,
  onClearNotifications,
  onOpenMobileMenu,
  onSelectPaper,
  onRequestLive,
  onKillSwitch,
  onLogout,
}: TopBarProps) {
  const [bellOpen, setBellOpen] = useState(false);
  const [readCount, setReadCount] = useState(0);
  const unread = Math.max(0, notifications.length - readCount);

  return (
    <header className="sticky top-0 z-20 h-14 flex items-center justify-between gap-3 px-4 bg-[#12151C]/95 backdrop-blur border-b border-zinc-800">
      <div className="flex items-center gap-3">
        <button
          onClick={onOpenMobileMenu}
          aria-label="Open menu"
          className="lg:hidden p-2 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-sm"
        >
          ☰
        </button>
        <h1 className="text-sm sm:text-base font-bold text-zinc-100 truncate">{pageTitle}</h1>

        <div className="inline-flex rounded-lg bg-[#0B0D11] border border-zinc-800 p-0.5 text-[11px] font-bold">
          <button
            onClick={onSelectPaper}
            className={`px-2.5 py-1 rounded-md transition ${
              tradingMode === "PAPER" ? "bg-emerald-500 text-zinc-950" : "text-zinc-400 hover:text-zinc-200"
            }`}
          >
            PAPER
          </button>
          <button
            onClick={onRequestLive}
            className={`px-2.5 py-1 rounded-md transition ${
              tradingMode === "LIVE" ? "bg-rose-600 text-white" : "text-zinc-400 hover:text-zinc-200"
            }`}
          >
            LIVE
          </button>
        </div>

        <span className={`hidden sm:inline text-xs ${wsConnected ? "text-emerald-400" : "text-amber-400"}`}>
          {wsConnected ? "● WS Live" : "● Connecting..."}
        </span>
      </div>

      <div className="relative flex items-center gap-2.5">
        <button
          onClick={() => setBellOpen((o) => !o)}
          aria-label="Notifications"
          className="relative p-2 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs"
        >
          🔔
          {unread > 0 && (
            <span className="absolute -top-1 -right-1 px-1.5 rounded-full bg-amber-400 text-zinc-950 text-[10px] font-bold">
              {unread}
            </span>
          )}
        </button>

        {bellOpen && (
          <div className="absolute right-0 top-12 w-80 bg-[#14161B] border border-zinc-700 rounded-xl shadow-2xl p-3 space-y-2 z-50">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-amber-400">Notifications ({unread} unread)</span>
              <div className="flex gap-2">
                <button
                  onClick={() => {
                    setReadCount(notifications.length);
                    setBellOpen(false);
                  }}
                  className="text-zinc-400 hover:text-zinc-200"
                >
                  Mark all read
                </button>
                <button
                  onClick={() => {
                    onClearNotifications();
                    setReadCount(0);
                    setBellOpen(false);
                  }}
                  className="text-zinc-400 hover:text-zinc-200"
                >
                  Clear
                </button>
              </div>
            </div>
            {notifications.length === 0 ? (
              <p className="text-xs text-zinc-500 py-3 text-center">No notifications yet.</p>
            ) : (
              <div className="space-y-1.5 max-h-60 overflow-y-auto">
                {notifications.map((n) => (
                  <div key={n.id} className="p-2 rounded-lg bg-[#181B24] border border-zinc-800 text-xs">
                    <div className="flex justify-between font-semibold text-zinc-200">
                      <span>{n.title}</span>
                      <span className="text-zinc-500 font-normal">{n.time}</span>
                    </div>
                    <p className="text-zinc-400 mt-0.5">{n.detail}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        <button
          onClick={onKillSwitch}
          disabled={killSwitch}
          className="px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 disabled:opacity-50 text-xs font-bold text-white"
        >
          {killSwitch ? "KILLED" : "KILL SWITCH"}
        </button>
        <button
          onClick={onLogout}
          className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs text-zinc-300"
        >
          Logout
        </button>
      </div>
    </header>
  );
}
