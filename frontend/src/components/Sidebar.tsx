export interface NavGroup {
  label: string;
  items: string[];
}

export const NAV_GROUPS: NavGroup[] = [
  { label: "MAIN", items: ["Dashboard", "Market Watch", "Watchlist", "Portfolio"] },
  {
    label: "TRADING",
    items: ["Strategy Builder", "Algo Execution", "Options Chain", "Futures Trading", "Orders", "Positions"],
  },
  { label: "STRATEGY LAB", items: ["Backtesting", "Forward Testing", "Strategy Optimizer", "Trading Journal"] },
  { label: "RISK", items: ["Risk Management", "Risk Monitor", "Alerts"] },
  { label: "ADMINISTRATION", items: ["Angel One Connection", "Reports", "Settings", "System Logs"] },
];

interface SidebarProps {
  activePage: string;
  onSelect: (page: string) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export default function Sidebar({
  activePage,
  onSelect,
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
  return (
    <>
      {mobileOpen && (
        <div className="fixed inset-0 z-30 bg-black/60 lg:hidden" onClick={onCloseMobile} />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex flex-col bg-[#12151C] border-r border-zinc-800 transition-all duration-200
        ${mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}
        ${collapsed ? "lg:w-16" : "lg:w-60"} w-64`}
      >
        <div className="flex items-center justify-between h-14 px-4 border-b border-zinc-800">
          {!collapsed && (
            <span className="px-2.5 py-1 rounded bg-amber-400 text-zinc-950 font-extrabold text-xs tracking-tight">
              ALGO F&O
            </span>
          )}
          <button
            onClick={onToggleCollapse}
            className="hidden lg:inline-flex p-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-xs"
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? "»" : "«"}
          </button>
          <button onClick={onCloseMobile} className="lg:hidden text-zinc-400 hover:text-white text-sm">
            ✕
          </button>
        </div>

        <div className="flex-1 overflow-y-auto py-3 px-2 space-y-4">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              {!collapsed && (
                <div className="px-3 mb-1.5 text-[10px] font-bold tracking-wider text-zinc-500 uppercase">
                  {group.label}
                </div>
              )}
              <div className="space-y-0.5">
                {group.items.map((item) => {
                  const active = activePage === item;
                  return (
                    <button
                      key={item}
                      onClick={() => {
                        onSelect(item);
                        onCloseMobile();
                      }}
                      title={item}
                      className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition ${
                        active
                          ? "bg-amber-400 text-zinc-950 font-bold"
                          : "text-zinc-400 hover:text-zinc-100 hover:bg-zinc-800/70"
                      }`}
                    >
                      <span className="w-1.5 h-1.5 rounded-full bg-current shrink-0" />
                      {!collapsed && <span className="truncate">{item}</span>}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </aside>
    </>
  );
}
