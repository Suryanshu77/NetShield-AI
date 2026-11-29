import { useEffect, useState } from "react";
import DashboardLayout from "../layouts/DashboardLayout";
import api from "../services/api";

function Analytics() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.get("/analytics/summary");
        setData(res.data);
      } catch (err) {
        setError(err.response?.data?.detail || "Failed to load analytics");
      }
    };
    void load();
  }, []);

  return (
    <DashboardLayout>
      <h1 className="text-4xl font-bold mb-8">Analytics</h1>
      {error && <p className="text-red-400 mb-4 text-sm">{error}</p>}
      {data && (
        <>
          <div className="grid md:grid-cols-4 gap-6 mb-8">
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
              <p className="text-slate-400 text-sm">Packets (24h)</p>
              <p className="text-3xl font-bold mt-2">{data.traffic.total_packets}</p>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
              <p className="text-slate-400 text-sm">Volume (24h)</p>
              <p className="text-3xl font-bold mt-2">
                {(data.traffic.total_bytes / 1024).toFixed(1)} KB
              </p>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
              <p className="text-slate-400 text-sm">ML models</p>
              <p className="text-3xl font-bold mt-2">{data.ml.models}</p>
            </div>
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
              <p className="text-slate-400 text-sm">Anomalies</p>
              <p className="text-3xl font-bold mt-2">{data.ml.anomalies}</p>
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
            <h2 className="text-xl font-bold mb-4">Protocol distribution (24h)</h2>
            {Object.keys(data.traffic.protocols || {}).length === 0 && (
              <p className="text-slate-500 text-sm">No data yet.</p>
            )}
            {Object.entries(data.traffic.protocols || {}).map(([proto, count]) => (
              <div key={proto} className="flex justify-between py-1.5 text-sm border-b border-slate-800/60">
                <span>{proto}</span>
                <span className="text-slate-400">{count}</span>
              </div>
            ))}
          </div>
        </>
      )}
    </DashboardLayout>
  );
}

export default Analytics;
