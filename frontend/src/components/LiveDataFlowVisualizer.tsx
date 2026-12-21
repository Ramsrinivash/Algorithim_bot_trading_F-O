import { useEffect, useState } from "react";

interface StreamInstrument {
  symbol: string;
  exchange: string;
  color: string;
  active: boolean;
}

interface LiveDataFlowVisualizerProps {
  hasLiveCandles: boolean;
  selectedSymbol?: string;
}

const MAJOR_6_INDICES: Array<{ symbol: string; exchange: string; color: string }> = [
  { symbol: "NIFTY", exchange: "NSE", color: "#38bdf8" },
  { symbol: "BANKNIFTY", exchange: "NSE", color: "#f472b6" },
  { symbol: "FINNIFTY", exchange: "NSE", color: "#fbbf24" },
  { symbol: "MIDCPNIFTY", exchange: "NSE", color: "#a78bfa" },
  { symbol: "NIFTYNXT50", exchange: "NSE", color: "#34d399" },
  { symbol: "NIFTYFPI", exchange: "NSE", color: "#fb923c" },
];

function isISTMarketOpen(): boolean {
  const now = new Date();
  const ist = new Date(now.toLocaleString("en-US", { timeZone: "Asia/Kolkata" }));
  const day = ist.getDay();
  if (day === 0 || day === 6) return false;
  const minutes = ist.getHours() * 60 + ist.getMinutes();
  return minutes >= 9 * 60 + 15 && minutes <= 15 * 60 + 30;
}

export default function LiveDataFlowVisualizer({
  hasLiveCandles,
}: LiveDataFlowVisualizerProps) {
  const [runningCount, setRunningCount] = useState<number>(0);
  const [totalCount, setTotalCount] = useState<number>(20);

  useEffect(() => {
    const fetchCounts = () => {
      const tok = sessionStorage.getItem("algo_token") || "";
      if (!tok) return;
      fetch("/api/v1/algo-execution/summary?mode=PAPER", {
        headers: { Authorization: `Bearer ${tok}` },
      })
        .then((r) => (r.ok ? r.json() : null))
        .then((d) => {
          if (d) {
            setRunningCount(Number(d.running_strategies ?? 0));
            setTotalCount(Number(d.total_strategies ?? 20));
          }
        })
        .catch(() => {});
    };
    fetchCounts();
    const id = setInterval(fetchCounts, 5000);
    return () => clearInterval(id);
  }, []);

  const marketOpen = isISTMarketOpen();
  const flowActive = marketOpen && hasLiveCandles;
  const streams: StreamInstrument[] = MAJOR_6_INDICES.map((item) => ({
    ...item,
    active: flowActive,
  }));

  return (
    <div className="bg-[#0B1020] border border-zinc-800 rounded-xl p-4 overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div>
          <h3 className="text-sm font-semibold text-amber-400">Live API Data Flow — Major NSE Indices</h3>
          <p className="text-[11px] text-zinc-400">
            All Instruments → Strategy Scanner ({runningCount}/{totalCount} Running) → Risk &amp; SL/Target Check → PAPER Order → Portfolio &amp; P&amp;L
          </p>
        </div>
        <span
          className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
            flowActive
              ? "bg-emerald-900/40 text-emerald-300 border-emerald-700/60"
              : !marketOpen
              ? "bg-amber-950/40 text-amber-300 border-amber-700/60"
              : "bg-zinc-900 text-zinc-400 border-zinc-700"
          }`}
        >
          {flowActive
            ? "● RECEIVING LIVE TICKS"
            : !marketOpen
            ? "● MARKET CLOSED — FLOW PAUSED"
            : "● WAITING FOR MARKET DATA"}
        </span>
      </div>

      <div className="w-full overflow-x-auto">
        <svg viewBox="0 0 820 220" className="w-full min-w-[580px] h-44 sm:h-52">
          <defs>
            <linearGradient id="hubGlow" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.25" />
              <stop offset="50%" stopColor="#a78bfa" stopOpacity="0.35" />
              <stop offset="100%" stopColor="#f472b6" stopOpacity="0.25" />
            </linearGradient>
          </defs>

          {/* Curved fiber streams from 6 instruments to Strategy Scanner */}
          {streams.map((s, idx) => {
            const y = 26 + idx * 32;
            const pathD = `M 160 ${y} C 245 ${y}, 265 110, 335 110`;
            return (
              <g key={s.symbol}>
                <rect
                  x="8"
                  y={y - 11}
                  width="150"
                  height="22"
                  rx="11"
                  fill="#121829"
                  stroke={s.active ? s.color : "#272e3f"}
                  strokeWidth={s.active ? 1.5 : 1}
                />
                <circle cx="22" cy={y} r="4" fill={s.active ? s.color : "#52525b"} />
                <text x="33" y={y + 4} fill="#e4e4e7" fontSize="10" fontWeight="600">
                  {s.symbol}
                </text>
                <text x="122" y={y + 4} fill="#71717a" fontSize="9">
                  {s.exchange}
                </text>

                <path
                  d={pathD}
                  fill="none"
                  stroke={s.color}
                  strokeWidth={s.active ? 2.2 : 1.1}
                  strokeOpacity={s.active ? 0.9 : 0.25}
                />

                {s.active && (
                  <circle r="3.5" fill={s.color}>
                    <animateMotion dur="2s" repeatCount="indefinite" path={pathD} />
                  </circle>
                )}
              </g>
            );
          })}

          {/* Step 2: Strategy Scanner */}
          <rect
            x="335"
            y="62"
            width="135"
            height="96"
            rx="12"
            fill="url(#hubGlow)"
            stroke={flowActive ? "#38bdf8" : "#3f3f46"}
            strokeWidth="1.2"
          />
          <text x="402" y="94" textAnchor="middle" fill="#ffffff" fontSize="11" fontWeight="700">
            STRATEGY SCANNER
          </text>
          <text x="402" y="112" textAnchor="middle" fill="#93c5fd" fontSize="9">
            {runningCount} / {totalCount} Running
          </text>
          <text x="402" y="128" textAnchor="middle" fill="#6ee7b7" fontSize="9" fontWeight="600">
            {flowActive ? "Scanning Signals..." : "Paused"}
          </text>

          {/* Sequential arrow: Scanner -> Risk -> Order -> Portfolio */}
          <line x1="470" y1="110" x2="505" y2="110" stroke="#fbbf24" strokeWidth="1.8" strokeOpacity={flowActive ? 0.9 : 0.3} />
          <rect x="505" y="76" width="102" height="68" rx="10" fill="#121829" stroke="#fbbf24" strokeOpacity={flowActive ? 0.8 : 0.35} />
          <text x="556" y="102" textAnchor="middle" fill="#fde68a" fontSize="10" fontWeight="700">
            RISK CHECK
          </text>
          <text x="556" y="118" textAnchor="middle" fill="#a1a1aa" fontSize="8.5">
            SL • Target • Lots
          </text>
          <text x="556" y="131" textAnchor="middle" fill="#a1a1aa" fontSize="8.5">
            OI &amp; Daily Limit
          </text>

          <line x1="607" y1="110" x2="640" y2="110" stroke="#34d399" strokeWidth="1.8" strokeOpacity={flowActive ? 0.9 : 0.3} />
          <rect x="640" y="76" width="84" height="68" rx="10" fill="#121829" stroke="#34d399" strokeOpacity={flowActive ? 0.8 : 0.35} />
          <text x="682" y="104" textAnchor="middle" fill="#6ee7b7" fontSize="10" fontWeight="700">
            ORDER
          </text>
          <text x="682" y="120" textAnchor="middle" fill="#a1a1aa" fontSize="8.5">
            PAPER Only
          </text>
          <text x="682" y="132" textAnchor="middle" fill="#a1a1aa" fontSize="8.5">
            ₹50,000
          </text>

          <line x1="724" y1="110" x2="746" y2="110" stroke="#f472b6" strokeWidth="1.8" strokeOpacity={flowActive ? 0.9 : 0.3} />
          <rect x="746" y="76" width="66" height="68" rx="10" fill="#121829" stroke="#f472b6" strokeOpacity={flowActive ? 0.8 : 0.35} />
          <text x="779" y="106" textAnchor="middle" fill="#f9a8d4" fontSize="10" fontWeight="700">
            P&amp;L
          </text>
          <text x="779" y="122" textAnchor="middle" fill="#a1a1aa" fontSize="8.5">
            Portfolio
          </text>

          {flowActive && (
            <circle r="3.5" fill="#34d399">
              <animateMotion dur="2.2s" repeatCount="indefinite" path="M 470 110 L 746 110" />
            </circle>
          )}
        </svg>
      </div>
    </div>
  );
}
