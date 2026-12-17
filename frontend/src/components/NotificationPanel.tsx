export interface NotificationItem {
  id: string;
  title: string;
  detail: string;
  time: string;
  level: "info" | "warn" | "error";
}

interface NotificationPanelProps {
  items: NotificationItem[];
  onClear: () => void;
}

export default function NotificationPanel({ items, onClear }: NotificationPanelProps) {
  return (
    <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-amber-400">In-App Notifications</h3>
        {items.length > 0 && (
          <button onClick={onClear} className="text-xs text-zinc-400 hover:text-zinc-200">
            Clear
          </button>
        )}
      </div>
      {items.length === 0 ? (
        <p className="text-xs text-zinc-500">No new notifications.</p>
      ) : (
        <div className="space-y-2 max-h-52 overflow-y-auto">
          {items.map((n) => (
            <div key={n.id} className="p-2.5 rounded-lg bg-[#181B24] border border-zinc-800 text-xs">
              <div className="flex justify-between font-semibold text-zinc-200">
                <span>{n.title}</span>
                <span className="text-zinc-500 font-normal">{n.time}</span>
              </div>
              <p className="text-zinc-400 mt-0.5">{n.detail}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
