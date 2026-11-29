import { useEffect, useState } from "react";
import DashboardLayout from "../layouts/DashboardLayout";
import { ShieldCheck, Users, Activity, UserCog, Clock } from "lucide-react";
import api, { getUser } from "../services/api";

function Dashboard() {
  const user = getUser();
  const isAdmin = user?.role === "Admin";

  const [stats, setStats] = useState({ teams: 0, logs: 0, users: null });
  const [recent, setRecent] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = async () => {
      try {
        const [teamsRes, countRes, logsRes] = await Promise.all([
          api.get("/teams"),
          api.get("/audit-logs/count"),
          api.get("/audit-logs?limit=6"),
        ]);
        let usersCount = null;
        if (isAdmin) {
          const usersRes = await api.get("/users");
          usersCount = usersRes.data.length;
        }
        setStats({
          teams: teamsRes.data.length,
          logs: countRes.data.count,
          users: usersCount,
        });
        setRecent(logsRes.data);
      } catch (err) {
        setError(err.response?.data?.detail || "Failed to load dashboard data");
      }
    };
    load();
  }, [isAdmin]);

  const cards = [
    {
      icon: Users,
      color: "text-cyan-400",
      label: "Teams Monitored",
      value: stats.teams,
    },
    {
      icon: Activity,
      color: "text-cyan-400",
      label: "Audit Events",
      value: stats.logs,
    },
    ...(isAdmin
      ? [
          {
            icon: UserCog,
            color: "text-purple-400",
            label: "Registered Users",
            value: stats.users ?? "—",
          },
        ]
      : []),
    {
      icon: ShieldCheck,
      color: "text-green-400",
      label: "Session",
      value: "Active",
    },
  ];

  return (
    <DashboardLayout>
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-bold">Welcome, {user?.name} 👋</h1>
          <p className="text-slate-400 mt-2">{user?.role}</p>
        </div>

        <div className="bg-green-500/20 text-green-400 px-5 py-3 rounded-xl border border-green-500/30 flex items-center gap-2">
          <ShieldCheck size={20} />
          Authenticated Session
        </div>
      </div>

      {error && (
        <p className="mt-6 text-red-400 text-sm bg-red-500/10 border border-red-500/30 rounded-lg px-4 py-3">
          {error}
        </p>
      )}

      <div className="grid md:grid-cols-4 gap-6 mt-10">
        {cards.map((card) => (
          <div
            key={card.label}
            className="bg-slate-900 border border-slate-800 rounded-2xl p-6 hover:border-cyan-500 transition"
          >
            <card.icon className={`${card.color} mb-5`} size={30} />
            <h2 className="text-lg text-slate-400">{card.label}</h2>
            <p className="text-3xl font-bold mt-3">{card.value}</p>
          </div>
        ))}
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-2xl mt-10 p-8">
        <h2 className="text-2xl font-bold mb-6">Recent Security Activity</h2>

        <div className="space-y-5">
          {recent.length === 0 && (
            <p className="text-slate-500">No recorded activity yet.</p>
          )}
          {recent.map((entry) => (
            <div key={entry.id} className="flex justify-between items-center gap-4">
              <div className="flex items-center gap-4 min-w-0">
                <Clock className="text-cyan-400 shrink-0" size={18} />
                <span className="truncate">
                  <span className="text-slate-400">{entry.user}:</span> {entry.action}
                </span>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                <span className="text-xs px-2.5 py-1 rounded-full bg-slate-800 text-slate-400 border border-slate-700">
                  {entry.category}
                </span>
                <span className="text-slate-500 text-sm">
                  {new Date(entry.created_at).toLocaleTimeString()}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </DashboardLayout>
  );
}

export default Dashboard;
