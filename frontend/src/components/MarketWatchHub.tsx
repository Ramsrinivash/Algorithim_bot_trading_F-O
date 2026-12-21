import { useState } from "react";
import MarketWatchView from "./MarketWatchView";
import WatchlistView from "./WatchlistView";
import ModuleView from "./ModuleView";

interface Props {
  token: string;
}

export default function MarketWatchHub({ token }: Props) {
  const [tab, setTab] = useState<"market" | "watchlist" | "futures">("market");

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 border-b border-zinc-800 pb-2">
        {(
          [
            { id: "market", label: "Market Watch" },
            { id: "watchlist", label: "Watchlist" },
            { id: "futures", label: "Futures Trading" },
          ] as const
        ).map((t) => (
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

      {tab === "market" && <MarketWatchView token={token} />}
      {tab === "watchlist" && <WatchlistView token={token} />}
      {tab === "futures" && <ModuleView moduleName="Futures Trading" token={token} />}
    </div>
  );
}
