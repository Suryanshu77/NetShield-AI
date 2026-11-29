import { useState } from "react";
import { Shield, Lock } from "lucide-react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";

function Login() {
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const login = async () => {
    setError("");
    if (!email || !password) {
      setError("Enter email and password");
      return;
    }
    setLoading(true);
    try {
      const res = await api.post("/login", { email, password });
      localStorage.setItem("token", res.data.access_token);
      localStorage.setItem("user", JSON.stringify(res.data.user));
      window.dispatchEvent(new Event("auth-changed"));
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.detail || "Invalid Credentials");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center">
      <div className="absolute inset-0 bg-gradient-to-br from-blue-700/10 via-transparent to-cyan-500/10" />

      <div className="relative bg-slate-900/80 backdrop-blur-xl border border-slate-800 rounded-2xl p-10 w-[420px] shadow-2xl">
        <div className="flex justify-center mb-6">
          <Shield size={60} className="text-cyan-400" />
        </div>

        <h1 className="text-4xl font-bold text-center text-white">NetShield AI</h1>
        <p className="text-slate-400 text-center mt-2">AI Powered Network Security</p>

        <div className="mt-8">
          <input
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && login()}
            className="w-full p-4 rounded-xl bg-slate-800 border border-slate-700 text-white outline-none mb-5"
          />

          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && login()}
            className="w-full p-4 rounded-xl bg-slate-800 border border-slate-700 text-white outline-none"
          />

          {error && (
            <p className="mt-4 text-red-400 text-sm bg-red-500/10 border border-red-500/30 rounded-lg px-4 py-3">
              {error}
            </p>
          )}

          <button
            onClick={login}
            disabled={loading}
            className="mt-8 w-full bg-cyan-500 hover:bg-cyan-400 disabled:opacity-60 transition rounded-xl p-4 font-bold text-slate-950 flex items-center justify-center gap-2"
          >
            <Lock size={18} />
            {loading ? "Signing in..." : "Login"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default Login;
