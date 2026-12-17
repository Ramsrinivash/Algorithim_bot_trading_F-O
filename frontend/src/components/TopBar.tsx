interface TopBarProps {
  pageTitle: string;
  wsConnected: boolean;
  killSwitch: boolean;
  onOpenMobileMenu: () => void;
  onKillSwitch: () => void;
  onLogout: () => void;
}

export default function TopBar({
  pageTitle,
  wsConnected,
  killSwitch,
  onOpenMobileMenu,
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
        <span className="px-2.5 py-0.5 rounded bg-amber-400 text-zinc-950 text-[11px] font-extrabold">
          PAPER
        </span>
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
