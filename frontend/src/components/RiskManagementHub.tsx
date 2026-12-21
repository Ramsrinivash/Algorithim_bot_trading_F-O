import { useState } from "react";
import RiskDashboardView from "./RiskDashboardView";
import ModuleView from "./ModuleView";

interface Props {
  token: string;
}

export default function RiskManagementHub({ token }: Props) {
  const [tab, setTab] = useState<"controls" | "monitor">("controls");

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 border-b border-zinc-800 pb-2">
        {(
          [
            { id: "controls", label: "Risk Controls" },
            { id: "monitor", label: "Risk Monitor" },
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

      {tab === "controls" && <RiskDashboardView token={token} />}
      {tab === "monitor" && <ModuleView moduleName="Risk Monitor" token={token} />}
    </div>
  );
}
