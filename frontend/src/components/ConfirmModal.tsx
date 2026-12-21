interface ConfirmModalProps {
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  danger?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export default function ConfirmModal({
  open,
  title,
  message,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  danger = true,
  onConfirm,
  onCancel,
}: ConfirmModalProps) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4">
      <div className="w-full max-w-sm bg-[#12151C] border border-zinc-700 rounded-2xl shadow-2xl p-6 text-center space-y-4">
        <div
          className={`mx-auto w-12 h-12 rounded-full flex items-center justify-center text-xl ${
            danger
              ? "bg-rose-500/15 text-rose-400 border border-rose-500/40"
              : "bg-amber-400/15 text-amber-400 border border-amber-400/40"
          }`}
        >
          {danger ? "!" : "?"}
        </div>
        <div className="space-y-1">
          <h3 className="text-base font-bold text-white">{title}</h3>
          <p className="text-xs text-zinc-400">{message}</p>
        </div>
        <div className="flex items-center justify-center gap-3 pt-1">
          <button
            onClick={onCancel}
            className="px-4 py-2 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold text-zinc-200 transition"
          >
            {cancelLabel}
          </button>
          <button
            onClick={onConfirm}
            className={`px-4 py-2 rounded-lg text-xs font-bold transition ${
              danger
                ? "bg-rose-600 hover:bg-rose-500 text-white"
                : "bg-amber-400 hover:bg-amber-300 text-zinc-950"
            }`}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
