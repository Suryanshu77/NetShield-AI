import { useEffect, useState } from "react";
import DashboardLayout from "../layouts/DashboardLayout";
import api from "../services/api";

const CATEGORY_STYLES = {
  auth: "bg-cyan-500/20 text-cyan-400 border-cyan-500/30",
  user_management: "bg-purple-500/20 text-purple-400 border-purple-500/30",
  team_management: "bg-blue-500/20 text-blue-400 border-blue-500/30",
  investigation: "bg-amber-500/20 text-amber-400 border-amber-500/30",
  general: "bg-slate-500/20 text-slate-400 border-slate-500/30",
};

function AuditLogs() {
  const [logs, setLogs] = useState([]);
  const [total, setTotal] = useState(0);
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchLogs = async () => {
      setLoading(true);
      try {
        const params = { limit: 200 };
        if (category) params.category = category;
        const [logsRes, countRes] = await Promise.all([
          api.get("/audit-logs", { params }),
          api.get("/audit-logs/count", {
            params: category ? { category } : {},
          }),
        ]);
        setLogs(logsRes.data);
        setTotal(countRes.data.count);
        setError("");
      } catch (err) {
        setError(err.response?.data?.detail || "Failed to load audit logs");
      } finally {
        setLoading(false);
      }
    };
    fetchLogs();
  }, [category]);

  return (
    <DashboardLayout>
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-4xl font-bold">Audit Logs</h1>
          <p className="text-slate-400 mt-2">
            {total} recorded security events
          </p>
        </div>

        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="p-3 rounded-xl bg-slate-900 border border-slate-700 text-white outline-none"
        >
          <option value="">All categories</option>
          <option value="auth">Authentication</option>
          <option value="user_management">User Management</option>
          <option value="team_management">Team Management</option>
          <option value="investigation">Investigation</option>
          <option value="general">General</option>
        </select>
      </div>

      {error && <p className="text-red-400 mb-4 text-sm">{error}</p>}

      <div className="space-y-5">
        {loading ? (
          <p className="text-slate-400">Loading audit logs...</p>
        ) : logs.length === 0 ? (
          <p className="text-slate-500">No audit entries match this filter.</p>
        ) : (
          logs.map((log) => (
            <div
              key={log.id}
              className="bg-slate-900 border border-slate-800 rounded-xl p-6 hover:border-slate-700 transition"
            >
              <div className="flex justify-between items-start gap-4">
                <div className="min-w-0">
                  <div className="flex items-center gap-3 flex-wrap">
                    <h2 className="font-bold">{log.user}</h2>
                    <span
                      className={`text-xs px-2.5 py-1 rounded-full border ${
                        CATEGORY_STYLES[log.category] || CATEGORY_STYLES.general
                      }`}
                    >
                      {log.category}
                    </span>
                  </div>
                  <p className="text-slate-400 mt-2">{log.action}</p>
                  {log.details && (
                    <p className="text-slate-500 text-sm mt-1 truncate">{log.details}</p>
                  )}
                </div>
                <div className="text-right shrink-0 text-sm text-slate-500">
                  <p>{new Date(log.created_at).toLocaleDateString()}</p>
                  <p>{new Date(log.created_at).toLocaleTimeString()}</p>
                  {log.ip_address && <p className="text-xs">{log.ip_address}</p>}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </DashboardLayout>
  );
}

export default AuditLogs;
