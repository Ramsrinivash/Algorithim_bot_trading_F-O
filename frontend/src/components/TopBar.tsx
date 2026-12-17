interface TopBarProps {
  pageTitle: string;
  tradingMode: "PAPER" | "LIVE";
  wsConnected: boolean;
  killSwitch: boolean;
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
  onOpenMobileMenu,
  onSelectPaper,
  onRequestLive,
  onKillSwitch,
  onLogout,
}: TopBarProps) {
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

        {/* PAPER | LIVE Mode Selector */}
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

        <span className={`hidden sm:inline text-xs ${wsConnected ? "text-emerald-400" : "text-rose-400"}`}>
          {wsConnected ? "● WS Live" : "● Disconnected"}
        </span>
      </div>

      <div className="flex items-center gap-2.5">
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
