import { useCallback, useEffect, useRef, useState } from "react";
import {
  Radio,
  Square,
  Play,
  Wifi,
  WifiOff,
  Activity,
  ArrowUpDown,
  Globe,
  RefreshCw,
} from "lucide-react";
import DashboardLayout from "../layouts/DashboardLayout";
import api from "../services/api";

function LiveMonitoring() {
  const canControl = true; // both roles hold monitoring:control

  const [interfaces, setInterfaces] = useState([]);
  const [scapyAvailable, setScapyAvailable] = useState(false);
  const [selected, setSelected] = useState("");
  const [status, setStatus] = useState({ running: false, stats: {}, recent_packets: [] });
  const [error, setError] = useState("");
  const [connecting, setConnecting] = useState(false);
  const [datasetFiles, setDatasetFiles] = useState([]);
  const [datasetRuns, setDatasetRuns] = useState([]);
  const [ingesting, setIngesting] = useState(false);
  const [datasetMsg, setDatasetMsg] = useState("");
  const [datasetErr, setDatasetErr] = useState("");
  const wsRef = useRef(null);
  const reconnectRef = useRef(null);

  const loadDatasets = async () => {
    try {
      const [filesRes, runsRes] = await Promise.all([
        api.get("/monitoring/datasets/files"),
        api.get("/monitoring/datasets/runs"),
      ]);
      setDatasetFiles(filesRes.data);
      setDatasetRuns(runsRes.data);
    } catch {
      // non-fatal
    }
  };

  const ingestDataset = async (name) => {
    setIngesting(true);
    setDatasetErr("");
    setDatasetMsg("");
    try {
      const res = await api.post("/monitoring/datasets/ingest", {
        file_name: name,
        max_rows: 5000,
      });
      const run = res.data;
      setDatasetMsg(
        `Ingested ${run.imported_packets.toLocaleString()} records from ${run.dataset_name}` +
          (run.skipped_rows ? ` (${run.skipped_rows} skipped)` : "")
      );
      await loadDatasets();
      fetchStatus();
    } catch (err) {
      setDatasetErr(err.response?.data?.detail || "Ingestion failed");
    } finally {
      setIngesting(false);
    }
  };

  const fetchInterfaces = useCallback(async () => {
    try {
      const res = await api.get("/monitoring/interfaces");
      setInterfaces(res.data.interfaces);
      setScapyAvailable(res.data.scapy_available);
      const up = res.data.interfaces.find((i) => i.is_up && i.ipv4.length > 0);
      if (up && !selected) setSelected(up.name);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to list interfaces");
    }
  }, [selected]);

  const fetchStatus = useCallback(async () => {
    try {
      const res = await api.get("/monitoring/capture/status");
      setStatus(res.data);
    } catch {
      // keep last known status
    }
  }, []);

  useEffect(() => {
    void (async () => {
      await fetchInterfaces();
      await fetchStatus();
      await loadDatasets();
    })();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // WebSocket for live packet/stat updates
  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) return;

    const connect = () => {
      setConnecting(true);
      const proto = window.location.protocol === "https:" ? "wss" : "ws";
      const apiBase = import.meta.env.VITE_API_BASE_URL || "";
      const host = apiBase ? apiBase.replace(/^https?:\/\//, "") : window.location.host;
      const ws = new WebSocket(`${proto}://${host}/ws/monitoring?token=${token}`);
      wsRef.current = ws;

      ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        if (msg.type === "stats" || msg.type === "snapshot") {
          setStatus((s) => ({ ...s, stats: msg.data, running: msg.data.running ?? s.running }));
        } else if (msg.type === "packet") {
          setStatus((s) => ({
            ...s,
            recent_packets: [msg.data, ...(s.recent_packets || [])].slice(0, 50),
          }));
        } else if (msg.type === "capture_error") {
          setError(msg.data.message);
        } else if (msg.type === "capture_stopped") {
          fetchStatus();
        }
        setConnecting(false);
      };
      ws.onclose = () => {
        setConnecting(false);
        reconnectRef.current = setTimeout(connect, 3000);
      };
      ws.onerror = () => ws.close();
    };

    connect();
    return () => {
      clearTimeout(reconnectRef.current);
      wsRef.current?.close();
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const start = async () => {
    setError("");
    try {
      await api.post("/monitoring/capture/start", { interface: selected });
      fetchStatus();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to start capture");
    }
  };

  const stop = async () => {
    setError("");
    try {
      await api.post("/monitoring/capture/stop");
      fetchStatus();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to stop capture");
    }
  };

  const stats = status.stats || {};
  const protocols = Object.entries(stats.protocol_counts || {});
  const talkers = Object.entries(stats.top_talkers || {});
  const ports = Object.entries(stats.top_dst_ports || {});

  const fmtBytes = (n) => {
    if (!n) return "0 B";
    const units = ["B", "KB", "MB", "GB"];
    let i = 0;
    let v = n;
    while (v >= 1024 && i < units.length - 1) {
      v /= 1024;
      i++;
    }
    return `${v.toFixed(1)} ${units[i]}`;
  };

  return (
    <DashboardLayout>
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-4xl font-bold">Live Network Monitoring</h1>
          <p className="text-slate-400 mt-2">
            Authorized passive capture on a selected interface
          </p>
        </div>
        <div
          className={`px-5 py-3 rounded-xl border flex items-center gap-2 ${
            status.running
              ? "bg-green-500/20 text-green-400 border-green-500/30"
              : "bg-slate-800 text-slate-400 border-slate-700"
          }`}
        >
          {status.running ? <Radio size={18} className="animate-pulse" /> : <WifiOff size={18} />}
          {status.running ? "Capturing" : "Idle"}
          {connecting && <span className="text-xs opacity-60">(ws…)</span>}
        </div>
      </div>

      {error && (
        <p className="text-red-400 mb-6 text-sm bg-red-500/10 border border-red-500/30 rounded-lg px-4 py-3">
          {error}
        </p>
      )}

      {/* Controls */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 mb-8">
        <div className="flex flex-wrap items-end gap-4">
          <div className="flex-1 min-w-[260px]">
            <label className="text-sm text-slate-400 block mb-2">Network interface</label>
            <select
              value={selected}
              onChange={(e) => setSelected(e.target.value)}
              disabled={status.running}
              className="w-full p-3 rounded-xl bg-slate-800 border border-slate-700 text-white outline-none disabled:opacity-50"
            >
              <option value="">Select an interface…</option>
              {interfaces.map((iface) => (
                <option key={iface.name} value={iface.name} disabled={!iface.is_up}>
                  {iface.name} {iface.is_up ? "" : "(down)"}{" "}
                  {iface.ipv4[0] ? `— ${iface.ipv4[0]}` : ""}
                </option>
              ))}
            </select>
          </div>

          {canControl && (
            status.running ? (
              <button
                onClick={stop}
                className="bg-red-500 hover:bg-red-400 text-white font-bold px-6 py-3 rounded-xl flex items-center gap-2"
              >
                <Square size={18} /> Stop Capture
              </button>
            ) : (
              <button
                onClick={start}
                disabled={!selected || !scapyAvailable}
                className="bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 font-bold px-6 py-3 rounded-xl flex items-center gap-2"
              >
                <Play size={18} /> Start Capture
              </button>
            )
          )}
        </div>

        {!scapyAvailable && (
          <p className="text-amber-400 text-sm mt-4">
            Scapy/Npcap unavailable — live capture disabled. Dataset monitoring still works.
          </p>
        )}
        <p className="text-slate-500 text-xs mt-4">
          Capture is passive and restricted to the interface you select. Requires
          administrative privileges on the host.
        </p>
      </div>

      {/* Stats */}
      <div className="grid md:grid-cols-4 gap-6 mb-8">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <Activity className="text-cyan-400 mb-4" size={26} />
          <p className="text-slate-400 text-sm">Packets captured</p>
          <p className="text-3xl font-bold mt-2">{stats.packet_count ?? 0}</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <ArrowUpDown className="text-cyan-400 mb-4" size={26} />
          <p className="text-slate-400 text-sm">Traffic volume</p>
          <p className="text-3xl font-bold mt-2">{fmtBytes(stats.byte_count)}</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <Globe className="text-cyan-400 mb-4" size={26} />
          <p className="text-slate-400 text-sm">Duration</p>
          <p className="text-3xl font-bold mt-2">{stats.duration_seconds ?? 0}s</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <Wifi className="text-cyan-400 mb-4" size={26} />
          <p className="text-slate-400 text-sm">Rate</p>
          <p className="text-3xl font-bold mt-2">{stats.packets_per_second ?? 0}/s</p>
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-6 mb-8">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <h2 className="font-bold mb-4">Protocol distribution</h2>
          {protocols.length === 0 && <p className="text-slate-500 text-sm">No data yet</p>}
          {protocols.map(([proto, count]) => {
            const total = protocols.reduce((a, [, c]) => a + c, 0) || 1;
            return (
              <div key={proto} className="mb-3">
                <div className="flex justify-between text-sm mb-1">
                  <span>{proto}</span>
                  <span className="text-slate-400">
                    {count} ({Math.round((count / total) * 100)}%)
                  </span>
                </div>
                <div className="h-2 bg-slate-800 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-cyan-500"
                    style={{ width: `${(count / total) * 100}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <h2 className="font-bold mb-4">Top talkers (source IPs)</h2>
          {talkers.length === 0 && <p className="text-slate-500 text-sm">No data yet</p>}
          {talkers.map(([ip, count]) => (
            <div key={ip} className="flex justify-between py-1.5 text-sm border-b border-slate-800/60">
              <span className="font-mono">{ip}</span>
              <span className="text-slate-400">{count}</span>
            </div>
          ))}
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <h2 className="font-bold mb-4">Top destination ports</h2>
          {ports.length === 0 && <p className="text-slate-500 text-sm">No data yet</p>}
          {ports.map(([port, count]) => (
            <div key={port} className="flex justify-between py-1.5 text-sm border-b border-slate-800/60">
              <span className="font-mono">:{port}</span>
              <span className="text-slate-400">{count}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Dataset monitoring mode */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 mb-8">
        <div className="flex justify-between items-center mb-4">
          <div>
            <h2 className="text-xl font-bold">Dataset monitoring mode</h2>
            <p className="text-slate-400 text-sm mt-1">
              Process previously collected traffic (CICIDS2017 / UNSW-NB15 style CSVs)
            </p>
          </div>
          <button
            onClick={loadDatasets}
            className="p-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700"
            title="Refresh"
          >
            <RefreshCw size={16} />
          </button>
        </div>

        {datasetMsg && <p className="text-sm mb-4 text-cyan-400">{datasetMsg}</p>}
        {datasetErr && <p className="text-sm mb-4 text-red-400">{datasetErr}</p>}

        <div className="space-y-3">
          {datasetFiles.length === 0 && (
            <p className="text-slate-500 text-sm">
              No CSV files in storage/datasets. Run{" "}
              <code className="text-cyan-400">python scripts/generate_sample_dataset.py</code>{" "}
              or drop your dataset CSVs there.
            </p>
          )}
          {datasetFiles.map((f) => (
            <div
              key={f.name}
              className="flex items-center justify-between bg-slate-800/50 border border-slate-700 rounded-xl px-4 py-3"
            >
              <div>
                <p className="font-semibold text-sm">{f.name}</p>
                <p className="text-xs text-slate-500">{(f.size_bytes / 1024).toFixed(1)} KB</p>
              </div>
              <button
                onClick={() => ingestDataset(f.name)}
                disabled={ingesting}
                className="bg-cyan-500/20 text-cyan-400 border border-cyan-500/40 hover:bg-cyan-500/30 px-4 py-2 rounded-lg text-sm font-semibold disabled:opacity-50"
              >
                {ingesting ? "Ingesting…" : "Ingest"}
              </button>
            </div>
          ))}
        </div>

        {datasetRuns.length > 0 && (
          <div className="mt-5">
            <h3 className="text-sm text-slate-400 mb-2">Recent runs</h3>
            <div className="space-y-2">
              {datasetRuns.slice(0, 4).map((run) => (
                <div
                  key={run.id}
                  className="flex justify-between text-sm bg-slate-800/40 rounded-lg px-4 py-2"
                >
                  <span>
                    {run.dataset_name}{" "}
                    <span
                      className={`text-xs px-2 py-0.5 rounded ml-2 ${
                        run.status === "completed"
                          ? "bg-green-500/20 text-green-400"
                          : run.status === "error"
                            ? "bg-red-500/20 text-red-400"
                            : "bg-amber-500/20 text-amber-400"
                      }`}
                    >
                      {run.status}
                    </span>
                  </span>
                  <span className="text-slate-400">
                    {run.imported_packets.toLocaleString()} imported / {run.skipped_rows} skipped
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Live packet feed */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-xl font-bold mb-4">Live packet feed</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="text-slate-400 border-b border-slate-800">
                <th className="py-2 pr-4">Time</th>
                <th className="py-2 pr-4">Proto</th>
                <th className="py-2 pr-4">Source</th>
                <th className="py-2 pr-4">Destination</th>
                <th className="py-2 pr-4">Len</th>
                <th className="py-2">Info</th>
              </tr>
            </thead>
            <tbody>
              {(status.recent_packets || []).length === 0 && (
                <tr>
                  <td colSpan={6} className="py-4 text-slate-500">
                    No packets yet — start a capture or ingest a dataset.
                  </td>
                </tr>
              )}
              {(status.recent_packets || []).map((p, i) => (
                <tr key={i} className="border-b border-slate-800/50 hover:bg-slate-800/30">
                  <td className="py-2 pr-4 text-slate-400 font-mono text-xs">
                    {p.timestamp ? new Date(p.timestamp).toLocaleTimeString() : "—"}
                  </td>
                  <td className="py-2 pr-4">
                    <span
                      className={`text-xs px-2 py-0.5 rounded ${
                        p.protocol === "TCP"
                          ? "bg-cyan-500/20 text-cyan-400"
                          : p.protocol === "UDP"
                            ? "bg-blue-500/20 text-blue-400"
                            : p.protocol === "ICMP"
                              ? "bg-amber-500/20 text-amber-400"
                              : "bg-slate-500/20 text-slate-400"
                      }`}
                    >
                      {p.protocol}
                    </span>
                  </td>
                  <td className="py-2 pr-4 font-mono text-xs">
                    {p.src_ip}
                    {p.src_port ? `:${p.src_port}` : ""}
                  </td>
                  <td className="py-2 pr-4 font-mono text-xs">
                    {p.dst_ip}
                    {p.dst_port ? `:${p.dst_port}` : ""}
                  </td>
                  <td className="py-2 pr-4 text-slate-400">{p.length}</td>
                  <td className="py-2 text-slate-500 text-xs">{p.info || ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </DashboardLayout>
  );
}

export default LiveMonitoring;
