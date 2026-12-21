import { useState } from "react";

const NAV_ICONS: Record<string, string> = {
  Dashboard: "📊",
  "Market Watch": "📈",
  Portfolio: "💼",
  "Strategy Builder": "🧩",
  "Algo Execution": "⚡",
  "Options Chain": "🔗",
  Orders: "📝",
  Backtesting: "⏪",
  "Forward Testing": "🧪",
  "Strategy Optimizer": "🎛️",
  "Trading Journal": "📓",
  "Risk Management": "🛡️",
  "Alerts & Notifications": "🚨",
  "Execution Quality": "👻",
  "Performance Reports": "📄",
  "System Readiness": "✅",
  "Administration Overview": "🏛️",
  "Angel One Connection": "🔌",
  "Live Pilot": "🚀",
  Settings: "⚙️",
  "System Logs": "🖥️",
};

export interface NavGroup {
  label: string;
  items: string[];
}

export const NAV_GROUPS: NavGroup[] = [
  { label: "MAIN", items: ["Dashboard", "Market Watch", "Portfolio"] },
  {
    label: "TRADING",
    items: ["Strategy Builder", "Algo Execution", "Options Chain", "Orders"],
  },
  {
    label: "STRATEGY LAB",
    items: ["Backtesting", "Forward Testing", "Strategy Optimizer", "Trading Journal"],
  },
  {
    label: "RISK & MONITORING",
    items: ["Risk Management", "Execution Quality"],
  },
  {
    label: "REPORTS",
    items: ["Performance Reports"],
  },
  {
    label: "ADMINISTRATION",
    items: ["Administration Overview", "System Readiness", "Angel One Connection", "Live Pilot", "Settings", "System Logs"],
  },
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
  const [collapsedGroups, setCollapsedGroups] = useState<Record<string, boolean>>(() => {
    try {
      const saved = localStorage.getItem("algo_sidebar_collapsed_groups");
      return saved ? JSON.parse(saved) : {};
    } catch {
      return {};
    }
  });

  const toggleGroup = (label: string) => {
    setCollapsedGroups((prev) => {
      const next = { ...prev, [label]: !prev[label] };
      try {
        localStorage.setItem("algo_sidebar_collapsed_groups", JSON.stringify(next));
      } catch {}
      return next;
    });
  };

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

        <div className="flex-1 overflow-y-auto py-3 px-2 space-y-3">
          {NAV_GROUPS.map((group) => {
            const isGroupCollapsed = Boolean(collapsedGroups[group.label]);
            return (
              <div key={group.label}>
                {!collapsed && (
                  <button
                    type="button"
                    onClick={() => toggleGroup(group.label)}
                    className="w-full flex items-center justify-between px-3 mb-1.5 text-[10px] font-bold tracking-wider text-zinc-500 hover:text-zinc-300 uppercase"
                  >
                    <span>{group.label}</span>
                    <span>{isGroupCollapsed ? "+" : "−"}</span>
                  </button>
                )}
                {(!isGroupCollapsed || collapsed) && (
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
                          <span className="text-sm shrink-0">{NAV_ICONS[item] || "•"}</span>
                          {!collapsed && <span className="truncate">{item}</span>}
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </aside>
    </>
  );
}
