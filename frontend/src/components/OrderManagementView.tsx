import { useEffect, useState } from "react";

export default function OrderManagementView({ token }: { token: string }) {
  const [summary, setSummary] = useState<any>(null);
  const [orders, setOrders] = useState<any[]>([]);
  const [statusFilter, setStatusFilter] = useState("");

  const headers = { Authorization: `Bearer ${token}` };

  const loadOrders = async () => {
    const [sRes, oRes] = await Promise.all([
      fetch("/api/v1/orders/summary", { headers }),
      fetch(`/api/v1/orders?status=${encodeURIComponent(statusFilter)}&limit=50`, { headers }),
    ]);
    if (sRes.ok) setSummary(await sRes.json());
    if (oRes.ok) setOrders((await oRes.json()).items || []);
  };

  useEffect(() => {
    loadOrders();
  }, [statusFilter, token]);

  const cancelOrder = async (oid: string) => {
    await fetch(`/api/v1/orders/${oid}/cancel`, { method: "POST", headers });
    loadOrders();
  };

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Total Paper Orders</div>
          <div className="text-xl font-bold text-amber-400 mt-1">{summary?.total ?? 0}</div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Filled</div>
          <div className="text-xl font-bold text-emerald-400 mt-1">{summary?.filled ?? 0}</div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Cancelled</div>
          <div className="text-xl font-bold text-zinc-300 mt-1">{summary?.cancelled ?? 0}</div>
        </div>
        <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4">
          <div className="text-xs text-zinc-400">Rejected</div>
          <div className="text-xl font-bold text-rose-400 mt-1">{summary?.rejected ?? 0}</div>
        </div>
      </div>

      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 flex items-center justify-between">
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="px-3 py-1.5 rounded-lg bg-[#181B24] border border-zinc-700 text-xs text-zinc-100">
          <option value="">All Statuses</option>
          <option value="FILLED">FILLED</option>
          <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
          <option value="CANCELLED">CANCELLED</option>
          <option value="REJECTED">REJECTED</option>
        </select>
        <span className="px-2.5 py-0.5 rounded bg-emerald-500/20 text-emerald-400 text-xs font-bold">PAPER MODE ONLY</span>
      </div>

      <div className="bg-[#12151C] border border-zinc-800 rounded-xl p-4 overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead className="text-zinc-400 border-b border-zinc-800">
            <tr>
              <th className="py-2">Order ID</th>
              <th className="py-2">Symbol</th>
              <th className="py-2">Side</th>
              <th className="py-2">Type</th>
              <th className="py-2">Qty</th>
              <th className="py-2">Fill Price</th>
              <th className="py-2">Status</th>
              <th className="py-2 text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {orders.length === 0 ? (
              <tr>
                <td colSpan={8} className="py-8 text-center text-zinc-500">No paper orders found.</td>
              </tr>
            ) : (
              orders.map((o) => (
                <tr key={o.order_id} className="border-b border-zinc-800/60">
                  <td className="py-2 font-mono">{o.order_id}</td>
                  <td className="py-2 font-semibold">{o.symbol}</td>
                  <td className="py-2">{o.side}</td>
                  <td className="py-2">{o.order_type}</td>
                  <td className="py-2">{o.quantity}</td>
                  <td className="py-2">₹{o.avg_fill_price}</td>
                  <td className="py-2 font-bold text-amber-400">{o.status}</td>
                  <td className="py-2 text-right">
                    {o.status === "ACKNOWLEDGED" && (
                      <button onClick={() => cancelOrder(o.order_id)} className="px-2 py-0.5 rounded bg-rose-600 text-white">Cancel</button>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
