import { useEffect, useState } from "react";
import { UserPlus, Pencil, Trash2, X, Check } from "lucide-react";
import DashboardLayout from "../layouts/DashboardLayout";
import api, { getUser } from "../services/api";

const EMPTY_FORM = { name: "", email: "", password: "", role: "Security Analyst" };

function Users() {
  const currentUser = getUser();
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const fetchUsers = async () => {
    try {
      const res = await api.get("/users");
      setUsers(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load users");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await api.get("/users");
        if (!cancelled) setUsers(res.data);
      } catch (err) {
        if (!cancelled) setError(err.response?.data?.detail || "Failed to load users");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const openCreate = () => {
    setForm(EMPTY_FORM);
    setEditingId(null);
    setError("");
    setShowForm(true);
  };

  const openEdit = (user) => {
    setForm({ name: user.name, email: user.email, password: "", role: user.role });
    setEditingId(user.id);
    setError("");
    setShowForm(true);
  };

  const submit = async () => {
    setError("");
    try {
      if (editingId) {
        const payload = { name: form.name, email: form.email, role: form.role };
        if (form.password) payload.password = form.password;
        await api.put(`/users/${editingId}`, payload);
      } else {
        await api.post("/users", form);
      }
      setShowForm(false);
      setForm(EMPTY_FORM);
      setEditingId(null);
      fetchUsers();
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Validation failed");
    }
  };

  const remove = async (user) => {
    if (!window.confirm(`Delete user ${user.email}?`)) return;
    try {
      await api.delete(`/users/${user.id}`);
      fetchUsers();
    } catch (err) {
      window.alert(err.response?.data?.detail || "Delete failed");
    }
  };

  const toggleActive = async (user) => {
    try {
      await api.put(`/users/${user.id}`, { is_active: !user.is_active });
      fetchUsers();
    } catch (err) {
      window.alert(err.response?.data?.detail || "Update failed");
    }
  };

  return (
    <DashboardLayout>
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-4xl font-bold">User Management</h1>
          <p className="text-slate-400 mt-2">{users.length} registered analysts</p>
        </div>
        <button
          onClick={openCreate}
          className="bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold px-5 py-3 rounded-xl flex items-center gap-2 transition"
        >
          <UserPlus size={18} />
          Add User
        </button>
      </div>

      {showForm && (
        <div className="bg-slate-900 border border-cyan-500/40 rounded-2xl p-6 mb-8">
          <div className="flex justify-between items-center mb-5">
            <h2 className="text-xl font-bold">
              {editingId ? "Edit User" : "Create User"}
            </h2>
            <button onClick={() => setShowForm(false)} className="text-slate-400 hover:text-white">
              <X size={20} />
            </button>
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            <input
              placeholder="Full name"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="p-3 rounded-xl bg-slate-800 border border-slate-700 text-white outline-none"
            />
            <input
              placeholder="Email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="p-3 rounded-xl bg-slate-800 border border-slate-700 text-white outline-none"
            />
            <input
              type="password"
              placeholder={editingId ? "New password (optional)" : "Password (min 6 chars)"}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="p-3 rounded-xl bg-slate-800 border border-slate-700 text-white outline-none"
            />
            <select
              value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value })}
              className="p-3 rounded-xl bg-slate-800 border border-slate-700 text-white outline-none"
            >
              <option value="Security Analyst">Security Analyst</option>
              <option value="Admin">Admin</option>
            </select>
          </div>

          {error && <p className="text-red-400 mt-4 text-sm">{error}</p>}

          <div className="flex gap-3 mt-5">
            <button
              onClick={submit}
              className="bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold px-5 py-2.5 rounded-xl flex items-center gap-2"
            >
              <Check size={18} />
              {editingId ? "Save Changes" : "Create User"}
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

      {error && !showForm && (
        <p className="text-red-400 mb-4 text-sm">{error}</p>
      )}

      <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-slate-800 text-slate-400 text-sm">
              <th className="p-4">Name</th>
              <th className="p-4">Email</th>
              <th className="p-4">Role</th>
              <th className="p-4">Status</th>
              <th className="p-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={5} className="p-8 text-center text-slate-400">
                  Loading users...
                </td>
              </tr>
            ) : users.length === 0 ? (
              <tr>
                <td colSpan={5} className="p-8 text-center text-slate-400">
                  No users found
                </td>
              </tr>
            ) : (
              users.map((user) => (
                <tr key={user.id} className="border-b border-slate-800/60 hover:bg-slate-800/30">
                  <td className="p-4 font-semibold">
                    {user.name}
                    {user.id === currentUser?.id && (
                      <span className="ml-2 text-xs text-cyan-400">(you)</span>
                    )}
                  </td>
                  <td className="p-4 text-slate-400">{user.email}</td>
                  <td className="p-4">
                    <span
                      className={`text-xs px-3 py-1 rounded-full ${
                        user.role === "Admin"
                          ? "bg-purple-500/20 text-purple-400 border border-purple-500/30"
                          : "bg-cyan-500/20 text-cyan-400 border border-cyan-500/30"
                      }`}
                    >
                      {user.role}
                    </span>
                  </td>
                  <td className="p-4">
                    <span
                      className={`text-xs px-3 py-1 rounded-full ${
                        user.is_active
                          ? "bg-green-500/20 text-green-400 border border-green-500/30"
                          : "bg-red-500/20 text-red-400 border border-red-500/30"
                      }`}
                    >
                      {user.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  <td className="p-4 text-right space-x-2">
                    <button
                      onClick={() => toggleActive(user)}
                      disabled={user.id === currentUser?.id}
                      className="text-xs px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 disabled:opacity-40"
                    >
                      {user.is_active ? "Deactivate" : "Activate"}
                    </button>
                    <button
                      onClick={() => openEdit(user)}
                      className="text-xs px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 inline-flex items-center gap-1"
                    >
                      <Pencil size={13} /> Edit
                    </button>
                    <button
                      onClick={() => remove(user)}
                      disabled={user.id === currentUser?.id}
                      className="text-xs px-3 py-1.5 rounded-lg bg-red-500/15 text-red-400 hover:bg-red-500/30 disabled:opacity-40 inline-flex items-center gap-1"
                    >
                      <Trash2 size={13} /> Delete
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </DashboardLayout>
  );
}

export default Users;
