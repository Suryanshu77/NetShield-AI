import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Users,
  UserCog,
  FileText,
  Shield,
  LogOut,
  Radio,
  PackageSearch,
  AlertTriangle,
  ShieldAlert,
  BrainCircuit,
  BarChart3,
} from "lucide-react";
import api, { getUser, logoutLocal } from "../services/api";

function DashboardLayout({ children }) {
  const navigate = useNavigate();
  const location = useLocation();
  const user = getUser();

  const logout = async () => {
    try {
      await api.post("/logout");
    } catch {
      // token may already be invalid; clear locally regardless
    }
    logoutLocal();
    window.dispatchEvent(new Event("auth-changed"));
    navigate("/");
  };

  const item =
    "flex items-center gap-3 px-4 py-3 rounded-xl transition-all duration-200";
  const active = "bg-cyan-500 text-slate-950 font-semibold";
  const inactive = "text-slate-300 hover:bg-slate-800";

  const navLinks = [
    { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/monitoring", label: "Live Monitoring", icon: Radio },
    { to: "/packets", label: "Packet Analysis", icon: PackageSearch },
    { to: "/alerts", label: "Alerts", icon: AlertTriangle },
    { to: "/incidents", label: "Incidents", icon: ShieldAlert },
    { to: "/ml", label: "Machine Learning", icon: BrainCircuit },
    { to: "/analytics", label: "Analytics", icon: BarChart3 },
    { to: "/teams", label: "Teams", icon: Users },
    { to: "/audit", label: "Audit Logs", icon: FileText },
    ...(user?.role === "Admin"
      ? [{ to: "/users", label: "User Management", icon: UserCog }]
      : []),
  ];

  return (
    <div className="flex min-h-screen bg-slate-950 text-white">
      <aside className="w-64 bg-slate-900 border-r border-slate-800 p-6 flex flex-col">
        <div className="flex items-center gap-3 mb-12">
          <Shield className="text-cyan-400" size={34} />
          <div>
            <h1 className="text-2xl font-bold">NetShield AI</h1>
            <p className="text-xs text-slate-400">Network Security Platform</p>
          </div>
        </div>

        <nav className="space-y-3 flex-1">
          {navLinks.map(({ to, label, icon: Icon }) => (
            <Link
              key={to}
              to={to}
              className={`${item} ${location.pathname === to ? active : inactive}`}
            >
              <Icon size={20} />
              {label}
            </Link>
          ))}
        </nav>

        <div className="mb-4 px-4 py-3 rounded-xl bg-slate-800/60 border border-slate-700">
          <p className="text-sm font-semibold truncate">{user?.name}</p>
          <p className="text-xs text-cyan-400 truncate">{user?.role}</p>
        </div>

        <button
          onClick={logout}
          className="w-full bg-slate-800 hover:bg-red-600 border border-slate-700 rounded-xl py-3 flex items-center justify-center gap-2 transition"
        >
          <LogOut size={18} />
          Logout
        </button>
      </aside>

      <main className="flex-1 p-10 overflow-auto">{children}</main>
    </div>
  );
}

export default DashboardLayout;
