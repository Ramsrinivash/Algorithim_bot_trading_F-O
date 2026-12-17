interface StatCardProps {
  label: string;
  value: string;
  sub?: string;
  tone?: "default" | "profit" | "loss" | "amber";
}

export default function StatCard({ label, value, sub, tone = "default" }: StatCardProps) {
  const colorMap = {
    default: "text-zinc-100",
    profit: "text-emerald-400",
    loss: "text-rose-400",
    amber: "text-amber-400",
  };

  return (
    <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
      <div className="text-xs text-zinc-400 font-medium">{label}</div>
      <div className={`text-xl font-bold mt-1 ${colorMap[tone]}`}>{value}</div>
      {sub && <div className="text-[11px] text-zinc-500 mt-1">{sub}</div>}
    </div>
  );
}
