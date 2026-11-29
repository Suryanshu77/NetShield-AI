import { useCallback, useEffect, useState } from "react";
import DashboardLayout from "../layouts/DashboardLayout";
import api from "../services/api";

const SEVERITY_COLOR = {
  low: "text-slate-300",
  medium: "text-amber-400",
  high: "text-orange-400",
  critical: "text-red-400",
};

function Alerts() {
  const [alerts, setAlerts] = useState([]);
  const [filter, setFilter] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const res = await api.get("/alerts", { params: filter ? { status: filter } : {} });
      setAlerts(res.data);
      setError("");
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load alerts");
    }
  }, [filter]);

  useEffect(() => {
    void (async () => {
      await load();
    })();
  }, [load]);

  const update = async (id, status) => {
    try {
      await api.patch(`/alerts/${id}`, { status });
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Update failed");
    }
  };

  return (
    <DashboardLayout>
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-4xl font-bold">Alerts</h1>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="p-2.5 rounded-lg bg-slate-800 border border-slate-700 text-white text-sm"
        >
          <option value="">All</option>
          <option value="open">Open</option>
          <option value="acknowledged">Acknowledged</option>
          <option value="resolved">Resolved</option>
        </select>
      </div>
      {error && <p className="text-red-400 mb-4 text-sm">{error}</p>}
      <div className="space-y-3">
        {alerts.length === 0 && <p className="text-slate-500">No alerts.</p>}
        {alerts.map((a) => (
          <div key={a.id} className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
            <div className="flex justify-between items-start gap-4">
              <div>
                <p className="font-semibold">{a.title}</p>
                <p className="text-sm text-slate-400 mt-1">{a.details}</p>
                <p className={`text-xs mt-2 ${SEVERITY_COLOR[a.severity] || "text-slate-400"}`}>
                  {a.severity} · {a.status} · risk {a.risk_score}
                </p>
              </div>
              <div className="flex gap-2">
                {a.status === "open" && (
                  <button
                    onClick={() => update(a.id, "acknowledged")}
                    className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs"
                  >
                    Acknowledge
                  </button>
                )}
                {a.status !== "resolved" && (
                  <button
                    onClick={() => update(a.id, "resolved")}
                    className="px-3 py-1.5 rounded-lg bg-green-500/20 text-green-400 text-xs"
                  >
                    Resolve
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </DashboardLayout>
  );
}

export default Alerts;
