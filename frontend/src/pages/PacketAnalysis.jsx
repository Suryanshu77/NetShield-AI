import { useEffect, useState } from "react";
import { Download, Filter, RefreshCw } from "lucide-react";
import DashboardLayout from "../layouts/DashboardLayout";
import api from "../services/api";

const PAGE_SIZE = 50;

function PacketAnalysis() {
  const [packets, setPackets] = useState([]);
  const [total, setTotal] = useState(0);
  const [protocol, setProtocol] = useState("");
  const [source, setSource] = useState("");
  const [page, setPage] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [overview, setOverview] = useState(null);

  const fetchPackets = async () => {
    setLoading(true);
    try {
      const params = { limit: PAGE_SIZE, offset: page * PAGE_SIZE };
      if (protocol) params.protocol = protocol;
      if (source) params.source = source;
      const res = await api.get("/monitoring/packets", { params });
      setPackets(res.data.packets);
      setTotal(res.data.total);
      setError("");
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load packets");
    } finally {
      setLoading(false);
    }
  };

  const fetchOverview = async () => {
    try {
      const res = await api.get("/monitoring/overview?hours=24");
      setOverview(res.data);
    } catch {
      // non-fatal
    }
  };

  useEffect(() => {
    void (async () => {
      await fetchPackets();
    })();
  }, [page, protocol, source]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    void (async () => {
      await fetchOverview();
    })();
  }, []);

  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  const exportUrl = () => {
    const token = localStorage.getItem("token");
    const params = new URLSearchParams({ limit: "5000" });
    if (protocol) params.set("protocol", protocol);
    if (source) params.set("source", source);
    // axios cannot easily stream blobs with interceptors; use fetch
    fetch(`${import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000"}/monitoring/packets/export?${params}`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => r.blob())
      .then((blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "packets.csv";
        a.click();
        URL.revokeObjectURL(url);
      })
      .catch(() => window.alert("Export failed"));
  };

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
          <h1 className="text-4xl font-bold">Packet Analysis</h1>
          <p className="text-slate-400 mt-2">
            Inspect stored traffic — live captures and ingested datasets
          </p>
        </div>
        <button
          onClick={exportUrl}
          className="bg-slate-800 hover:bg-slate-700 border border-slate-700 px-5 py-3 rounded-xl flex items-center gap-2"
        >
          <Download size={18} /> Export CSV
        </button>
      </div>

      {/* Overview strip */}
      {overview && (
        <div className="grid md:grid-cols-4 gap-6 mb-8">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
            <p className="text-slate-400 text-sm">Packets (24h)</p>
            <p className="text-2xl font-bold mt-1">{overview.total_packets.toLocaleString()}</p>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
            <p className="text-slate-400 text-sm">Volume (24h)</p>
            <p className="text-2xl font-bold mt-1">{fmtBytes(overview.total_bytes)}</p>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
            <p className="text-slate-400 text-sm">Protocols seen</p>
            <p className="text-2xl font-bold mt-1">{Object.keys(overview.protocols).length}</p>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
            <p className="text-slate-400 text-sm">Live capture</p>
            <p className={`text-2xl font-bold mt-1 ${overview.live ? "text-green-400" : "text-slate-500"}`}>
              {overview.live ? "Active" : "Inactive"}
            </p>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 mb-6 flex flex-wrap items-center gap-4">
        <Filter size={18} className="text-slate-400" />
        <select
          value={protocol}
          onChange={(e) => {
            setProtocol(e.target.value);
            setPage(0);
          }}
          className="p-2.5 rounded-lg bg-slate-800 border border-slate-700 text-white outline-none text-sm"
        >
          <option value="">All protocols</option>
          <option value="TCP">TCP</option>
          <option value="UDP">UDP</option>
          <option value="ICMP">ICMP</option>
          <option value="IP">IP</option>
          <option value="OTHER">Other</option>
        </select>
        <select
          value={source}
          onChange={(e) => {
            setSource(e.target.value);
            setPage(0);
          }}
          className="p-2.5 rounded-lg bg-slate-800 border border-slate-700 text-white outline-none text-sm"
        >
          <option value="">All sources</option>
          <option value="live">Live capture</option>
          <option value="dataset">Dataset</option>
        </select>
        <button
          onClick={fetchPackets}
          className="p-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700"
          title="Refresh"
        >
          <RefreshCw size={16} />
        </button>
        <span className="text-slate-500 text-sm ml-auto">
          {total.toLocaleString()} records
        </span>
      </div>

      {error && <p className="text-red-400 mb-4 text-sm">{error}</p>}

      {/* Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="p-4">#</th>
                <th className="p-4">Timestamp</th>
                <th className="p-4">Source</th>
                <th className="p-4">Destination</th>
                <th className="p-4">Proto</th>
                <th className="p-4">Port</th>
                <th className="p-4">Len</th>
                <th className="p-4">Origin</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={8} className="p-8 text-center text-slate-400">
                    Loading packets…
                  </td>
                </tr>
              ) : packets.length === 0 ? (
                <tr>
                  <td colSpan={8} className="p-8 text-center text-slate-500">
                    No packets stored yet. Start a live capture or ingest a dataset.
                  </td>
                </tr>
              ) : (
                packets.map((p) => (
                  <tr key={p.id} className="border-b border-slate-800/50 hover:bg-slate-800/30">
                    <td className="p-4 text-slate-500">{p.id}</td>
                    <td className="p-4 font-mono text-xs text-slate-400">
                      {new Date(p.timestamp).toLocaleString()}
                    </td>
                    <td className="p-4 font-mono text-xs">
                      {p.src_ip}
                      {p.src_port ? `:${p.src_port}` : ""}
                    </td>
                    <td className="p-4 font-mono text-xs">
                      {p.dst_ip}
                      {p.dst_port ? `:${p.dst_port}` : ""}
                    </td>
                    <td className="p-4">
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
                    <td className="p-4 font-mono text-xs">{p.dst_port || "—"}</td>
                    <td className="p-4 text-slate-400">{p.length}</td>
                    <td className="p-4">
                      <span
                        className={`text-xs px-2 py-0.5 rounded ${
                          p.source === "live"
                            ? "bg-green-500/20 text-green-400"
                            : "bg-purple-500/20 text-purple-400"
                        }`}
                      >
                        {p.source}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex justify-between items-center p-4 border-t border-slate-800">
          <button
            onClick={() => setPage((p) => Math.max(0, p - 1))}
            disabled={page === 0}
            className="px-4 py-2 rounded-lg bg-slate-800 disabled:opacity-40 hover:bg-slate-700 text-sm"
          >
            Previous
          </button>
          <span className="text-slate-400 text-sm">
            Page {page + 1} of {pages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(pages - 1, p + 1))}
            disabled={page >= pages - 1}
            className="px-4 py-2 rounded-lg bg-slate-800 disabled:opacity-40 hover:bg-slate-700 text-sm"
          >
            Next
          </button>
        </div>
      </div>
    </DashboardLayout>
  );
}

export default PacketAnalysis;
