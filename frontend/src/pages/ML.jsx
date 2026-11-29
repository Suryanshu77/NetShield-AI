import { useEffect, useState } from "react";
import DashboardLayout from "../layouts/DashboardLayout";
import api from "../services/api";

function ML() {
  const [models, setModels] = useState([]);
  const [fileName, setFileName] = useState("sample_flows.csv");
  const [maxRows, setMaxRows] = useState(500);
  const [training, setTraining] = useState(false);
  const [predicting, setPredicting] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [summary, setSummary] = useState(null);
  const [files, setFiles] = useState([]);

  const load = async () => {
    try {
      const [mRes, fRes] = await Promise.all([
        api.get("/ml/models"),
        api.get("/monitoring/datasets/files"),
      ]);
      setModels(mRes.data);
      setFiles(fRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load");
    }
  };

  useEffect(() => {
    void (async () => {
      await load();
    })();
  }, []);

  const train = async () => {
    setTraining(true);
    setError("");
    setMessage("");
    try {
      const res = await api.post("/ml/train", {
        file_name: fileName,
        max_rows: Number(maxRows),
      });
      setMessage(`Trained model #${res.data.model_id} (${res.data.status})`);
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Training failed");
    } finally {
      setTraining(false);
    }
  };

  const predict = async () => {
    setPredicting(true);
    setError("");
    setMessage("");
    try {
      const res = await api.post("/ml/predict", {
        file_name: fileName,
        max_rows: Number(maxRows),
        generate_alerts: true,
      });
      setSummary(res.data);
      setMessage(`Predicted ${res.data.total} records, ${res.data.anomalies} anomalies`);
    } catch (err) {
      setError(err.response?.data?.detail || "Prediction failed");
    } finally {
      setPredicting(false);
    }
  };

  return (
    <DashboardLayout>
      <h1 className="text-4xl font-bold mb-8">Machine Learning</h1>
      {error && <p className="text-red-400 mb-4 text-sm">{error}</p>}
      {message && <p className="text-cyan-400 mb-4 text-sm">{message}</p>}

      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 mb-8">
        <h2 className="text-xl font-bold mb-4">Train / Predict</h2>
        <div className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="text-sm text-slate-400 block mb-2">Dataset file</label>
            <select
              value={fileName}
              onChange={(e) => setFileName(e.target.value)}
              className="p-2.5 rounded-lg bg-slate-800 border border-slate-700 text-white text-sm min-w-[220px]"
            >
              {files.map((f) => (
                <option key={f.name} value={f.name}>
                  {f.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-sm text-slate-400 block mb-2">Max rows</label>
            <input
              type="number"
              value={maxRows}
              onChange={(e) => setMaxRows(e.target.value)}
              className="p-2.5 rounded-lg bg-slate-800 border border-slate-700 text-white text-sm w-28"
            />
          </div>
          <button
            onClick={train}
            disabled={training}
            className="bg-cyan-500 text-slate-950 font-bold px-4 py-2.5 rounded-lg text-sm disabled:opacity-50"
          >
            {training ? "Training…" : "Train Model"}
          </button>
          <button
            onClick={predict}
            disabled={predicting}
            className="bg-purple-500/20 text-purple-400 border border-purple-500/40 px-4 py-2.5 rounded-lg text-sm disabled:opacity-50"
          >
            {predicting ? "Predicting…" : "Run Prediction"}
          </button>
        </div>
      </div>

      {summary && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 mb-8">
          <h2 className="text-xl font-bold mb-4">Last prediction</h2>
          <p className="text-sm text-slate-300">
            Total {summary.total} · Anomalies {summary.anomalies} · Avg risk {summary.avg_risk_score}
          </p>
          <div className="mt-3 space-y-1">
            {Object.entries(summary.by_attack || {}).map(([k, v]) => (
              <div key={k} className="flex justify-between text-sm">
                <span>{k}</span>
                <span className="text-slate-400">{v}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-xl font-bold mb-4">Trained models</h2>
        {models.length === 0 && <p className="text-slate-500 text-sm">No models yet.</p>}
        <div className="space-y-2">
          {models.map((m) => (
            <div key={m.id} className="flex justify-between text-sm bg-slate-800/40 rounded-lg px-4 py-2">
              <span>
                #{m.id} {m.name} <span className="text-slate-500">({m.model_type})</span>
              </span>
              <span className="text-slate-400">
                {m.metrics?.classifier?.accuracy != null
                  ? `acc ${(m.metrics.classifier.accuracy * 100).toFixed(1)}%`
                  : "—"}
              </span>
            </div>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
}

export default ML;
