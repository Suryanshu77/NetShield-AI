import { useEffect, useState } from "react";
import { Plus, Trash2, X, Check, Users as UsersIcon } from "lucide-react";
import DashboardLayout from "../layouts/DashboardLayout";
import api, { getUser } from "../services/api";

function Teams() {
  const currentUser = getUser();
  const isAdmin = currentUser?.role === "Admin";

  const [teams, setTeams] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ team_name: "", leader_id: "", member_ids: [] });
  const [formError, setFormError] = useState("");

  const fetchData = async () => {
    try {
      const [teamsRes, usersRes] = await Promise.all([
        api.get("/teams"),
        isAdmin ? api.get("/users") : Promise.resolve({ data: [] }),
      ]);
      setTeams(teamsRes.data);
      setUsers(usersRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load teams");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const [teamsRes, usersRes] = await Promise.all([
          api.get("/teams"),
          isAdmin ? api.get("/users") : Promise.resolve({ data: [] }),
        ]);
        if (cancelled) return;
        setTeams(teamsRes.data);
        setUsers(usersRes.data);
      } catch (err) {
        if (!cancelled) setError(err.response?.data?.detail || "Failed to load teams");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [isAdmin]);

  const submit = async () => {
    setFormError("");
    if (!form.team_name.trim()) {
      setFormError("Team name is required");
      return;
    }
    try {
      const payload = {
        team_name: form.team_name.trim(),
        leader_id: form.leader_id ? Number(form.leader_id) : null,
        member_ids: form.member_ids.map(Number),
      };
      await api.post("/teams", payload);
      setShowForm(false);
      setForm({ team_name: "", leader_id: "", member_ids: [] });
      fetchData();
    } catch (err) {
      const detail = err.response?.data?.detail;
      setFormError(typeof detail === "string" ? detail : "Failed to create team");
    }
  };

  const remove = async (team) => {
    if (!window.confirm(`Delete team ${team.team_name}?`)) return;
    try {
      await api.delete(`/teams/${team.id}`);
      fetchData();
    } catch (err) {
      window.alert(err.response?.data?.detail || "Delete failed");
    }
  };

  const toggleMember = (userId) => {
    setForm((f) => ({
      ...f,
      member_ids: f.member_ids.includes(userId)
        ? f.member_ids.filter((id) => id !== userId)
        : [...f.member_ids, userId],
    }));
  };

  return (
    <DashboardLayout>
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-4xl font-bold">Team Management</h1>
          <p className="text-slate-400 mt-2">{teams.length} active teams</p>
        </div>
        {isAdmin && (
          <button
            onClick={() => {
              setForm({ team_name: "", leader_id: "", member_ids: [] });
              setFormError("");
              setShowForm(true);
            }}
            className="bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold px-5 py-3 rounded-xl flex items-center gap-2 transition"
          >
            <Plus size={18} />
            New Team
          </button>
        )}
      </div>

      {showForm && (
        <div className="bg-slate-900 border border-cyan-500/40 rounded-2xl p-6 mb-8">
          <div className="flex justify-between items-center mb-5">
            <h2 className="text-xl font-bold">Create Team</h2>
            <button onClick={() => setShowForm(false)} className="text-slate-400 hover:text-white">
              <X size={20} />
            </button>
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            <input
              placeholder="Team name"
              value={form.team_name}
              onChange={(e) => setForm({ ...form, team_name: e.target.value })}
              className="p-3 rounded-xl bg-slate-800 border border-slate-700 text-white outline-none"
            />
            <select
              value={form.leader_id}
              onChange={(e) => setForm({ ...form, leader_id: e.target.value })}
              className="p-3 rounded-xl bg-slate-800 border border-slate-700 text-white outline-none"
            >
              <option value="">No leader</option>
              {users.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.name} ({u.email})
                </option>
              ))}
            </select>
          </div>

          <div className="mt-4">
            <p className="text-sm text-slate-400 mb-2">Members</p>
            <div className="flex flex-wrap gap-2">
              {users.map((u) => (
                <button
                  key={u.id}
                  onClick={() => toggleMember(u.id)}
                  className={`text-sm px-3 py-1.5 rounded-lg border transition ${
                    form.member_ids.includes(u.id)
                      ? "bg-cyan-500/20 border-cyan-500/50 text-cyan-300"
                      : "bg-slate-800 border-slate-700 text-slate-400 hover:border-slate-600"
                  }`}
                >
                  {u.name}
                </button>
              ))}
              {users.length === 0 && (
                <span className="text-sm text-slate-500">No users available</span>
              )}
            </div>
          </div>

          {formError && <p className="text-red-400 mt-4 text-sm">{formError}</p>}

          <div className="flex gap-3 mt-5">
            <button
              onClick={submit}
              className="bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold px-5 py-2.5 rounded-xl flex items-center gap-2"
            >
              <Check size={18} /> Create Team
            </button>
            <button
              onClick={() => setShowForm(false)}
              className="bg-slate-800 hover:bg-slate-700 px-5 py-2.5 rounded-xl"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {error && <p className="text-red-400 mb-4 text-sm">{error}</p>}

      <div className="grid md:grid-cols-2 gap-6">
        {loading ? (
          <p className="text-slate-400">Loading teams...</p>
        ) : teams.length === 0 ? (
          <p className="text-slate-400">No teams yet.</p>
        ) : (
          teams.map((team) => (
            <div
              key={team.id}
              className="bg-slate-900 border border-slate-800 rounded-2xl p-6 hover:border-cyan-500/50 transition"
            >
              <div className="flex justify-between items-start">
                <div className="flex items-center gap-3">
                  <div className="bg-cyan-500/15 p-2.5 rounded-xl">
                    <UsersIcon className="text-cyan-400" size={22} />
                  </div>
                  <h2 className="text-2xl font-bold">{team.team_name}</h2>
                </div>
                {isAdmin && (
                  <button
                    onClick={() => remove(team)}
                    className="text-red-400 hover:text-red-300 p-2"
                    title="Delete team"
                  >
                    <Trash2 size={17} />
                  </button>
                )}
              </div>

              <p className="text-slate-400 mt-4">
                Leader:{" "}
                <span className="text-white font-semibold">
                  {team.leader || "Not assigned"}
                </span>
              </p>

              <p className="mt-3 text-sm text-slate-500">
                Members ({team.members.length})
              </p>
              <ul className="mt-2 list-disc ml-5 text-slate-300">
                {team.members.map((member, index) => (
                  <li key={index}>{member}</li>
                ))}
                {team.members.length === 0 && <li className="text-slate-500">None</li>}
              </ul>
            </div>
          ))
        )}
      </div>
    </DashboardLayout>
  );
}

export default Teams;
