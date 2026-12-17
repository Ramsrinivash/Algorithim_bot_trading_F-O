import { useEffect, useRef } from "react";
import { CandlestickSeries, ColorType, createChart } from "lightweight-charts";

interface CandlePoint {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
}

export default function PriceChart({ data }: { data: CandlePoint[] }) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#14161B" },
        textColor: "#A1A1AA",
      },
      grid: {
        vertLines: { color: "#27272A" },
        horzLines: { color: "#27272A" },
      },
      width: containerRef.current.clientWidth,
      height: 260,
    });

    const series = chart.addSeries(CandlestickSeries, {
      upColor: "#10B981",
      downColor: "#F43F5E",
      borderVisible: false,
      wickUpColor: "#10B981",
      wickDownColor: "#F43F5E",
    });

    if (data.length > 0) {
      series.setData(data as any);
      chart.timeScale().fitContent();
    }

    const handleResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    window.addEventListener("resize", handleResize);
    return () => {
      window.removeEventListener("resize", handleResize);
      chart.remove();
    };
  }, [data]);

  return (
    <div className="w-full">
      <div ref={containerRef} className="w-full rounded-lg overflow-hidden" />
      {data.length === 0 && (
        <p className="text-xs text-zinc-500 mt-2">Waiting for live 5-min candles from SmartAPI...</p>
      )}
    </div>
  );
}
