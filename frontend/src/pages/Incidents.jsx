import { useCallback, useEffect, useState } from "react";
import DashboardLayout from "../layouts/DashboardLayout";
import api from "../services/api";

function Incidents() {
  const [incidents, setIncidents] = useState([]);
  const [title, setTitle] = useState("");
  const [severity, setSeverity] = useState("medium");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const res = await api.get("/incidents");
      setIncidents(res.data);
      setError("");
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load incidents");
    }
  }, []);

  useEffect(() => {
    void (async () => {
      await load();
    })();
  }, [load]);

  const create = async (e) => {
    e.preventDefault();
    if (!title.trim()) return;
    try {
      await api.post("/incidents", { title, severity });
      setTitle("");
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Create failed");
    }
  };

  const updateStatus = async (id, status) => {
    try {
      await api.patch(`/incidents/${id}`, { status });
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Update failed");
    }
  };

  return (
    <DashboardLayout>
      <h1 className="text-4xl font-bold mb-8">Incidents</h1>
      {error && <p className="text-red-400 mb-4 text-sm">{error}</p>}

      <form onSubmit={create} className="bg-slate-900 border border-slate-800 rounded-2xl p-5 mb-8 flex gap-3">
        <input
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Incident title"
          className="flex-1 p-2.5 rounded-lg bg-slate-800 border border-slate-700 text-white text-sm"
        />
        <select
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="p-2.5 rounded-lg bg-slate-800 border border-slate-700 text-white text-sm"
        >
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="critical">Critical</option>
        </select>
        <button className="bg-cyan-500 text-slate-950 font-bold px-4 py-2 rounded-lg text-sm">
          Create
        </button>
      </form>

      <div className="space-y-3">
        {incidents.length === 0 && <p className="text-slate-500">No incidents.</p>}
        {incidents.map((inc) => (
          <div key={inc.id} className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
            <div className="flex justify-between items-start gap-4">
              <div>
                <p className="font-semibold">{inc.title}</p>
                <p className="text-sm text-slate-400 mt-1">{inc.description}</p>
                <p className="text-xs mt-2 text-slate-400">
                  {inc.severity} · {inc.status}
                </p>
              </div>
              <select
                value={inc.status}
                onChange={(e) => updateStatus(inc.id, e.target.value)}
                className="p-2 rounded-lg bg-slate-800 border border-slate-700 text-white text-xs"
              >
                <option value="open">Open</option>
                <option value="investigating">Investigating</option>
                <option value="resolved">Resolved</option>
                <option value="closed">Closed</option>
              </select>
            </div>
          </div>
        ))}
      </div>
    </DashboardLayout>
  );
}

export default Incidents;
