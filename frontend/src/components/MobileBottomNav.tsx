interface MobileBottomNavProps {
  activePage: string;
  onSelect: (page: string) => void;
  onOpenMore: () => void;
}

export default function MobileBottomNav({ activePage, onSelect, onOpenMore }: MobileBottomNavProps) {
  const items = [
    { id: "Dashboard", label: "Dashboard", icon: "📊" },
    { id: "Market Watch", label: "Market", icon: "📈" },
    { id: "Algo Execution", label: "Algos", icon: "⚡" },
    { id: "Portfolio", label: "Portfolio", icon: "💼" },
  ];

  return (
    <nav
      aria-label="Mobile navigation"
      className="fixed bottom-0 inset-x-0 z-30 lg:hidden bg-[#12151C]/95 backdrop-blur border-t border-zinc-800 flex items-center justify-around h-14 px-1"
    >
      {items.map((item) => {
        const active = activePage === item.id;
        return (
          <button
            key={item.id}
            onClick={() => onSelect(item.id)}
            className={`flex flex-col items-center justify-center flex-1 py-1 text-[10px] font-semibold transition ${
              active ? "text-amber-400" : "text-zinc-400 hover:text-zinc-200"
            }`}
          >
            <span className="text-base leading-none">{item.icon}</span>
            <span className="mt-0.5 truncate">{item.label}</span>
          </button>
        );
      })}
      <button
        onClick={onOpenMore}
        className="flex flex-col items-center justify-center flex-1 py-1 text-[10px] font-semibold text-zinc-400 hover:text-zinc-200"
      >
        <span className="text-base leading-none">☰</span>
        <span className="mt-0.5">More</span>
      </button>
    </nav>
  );
}
