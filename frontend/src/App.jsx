import { useEffect, useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";

import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import Teams from "./pages/Teams";
import AuditLogs from "./pages/AuditLogs";
import Users from "./pages/Users";
import LiveMonitoring from "./pages/LiveMonitoring";
import PacketAnalysis from "./pages/PacketAnalysis";
import Alerts from "./pages/Alerts";
import Incidents from "./pages/Incidents";
import ML from "./pages/ML";
import Analytics from "./pages/Analytics";
import { isLoggedIn } from "./services/api";

function App() {
  const [authed, setAuthed] = useState(isLoggedIn());
  useEffect(() => {
    const update = () => setAuthed(isLoggedIn());
    window.addEventListener("auth-changed", update);
    return () => window.removeEventListener("auth-changed", update);
  }, []);

  return (
    <Routes>
      <Route path="/" element={!authed ? <Login /> : <Navigate to="/dashboard" />} />
      <Route path="/dashboard" element={authed ? <Dashboard /> : <Navigate to="/" />} />
      <Route path="/teams" element={authed ? <Teams /> : <Navigate to="/" />} />
      <Route path="/audit" element={authed ? <AuditLogs /> : <Navigate to="/" />} />
      <Route path="/users" element={authed ? <Users /> : <Navigate to="/" />} />
    <Route path="/monitoring" element={authed ? <LiveMonitoring /> : <Navigate to="/" />} />
    <Route path="/packets" element={authed ? <PacketAnalysis /> : <Navigate to="/" />} />
    <Route path="/alerts" element={authed ? <Alerts /> : <Navigate to="/" />} />
    <Route path="/incidents" element={authed ? <Incidents /> : <Navigate to="/" />} />
    <Route path="/ml" element={authed ? <ML /> : <Navigate to="/" />} />
    <Route path="/analytics" element={authed ? <Analytics /> : <Navigate to="/" />} />
      <Route path="*" element={<Navigate to={authed ? "/dashboard" : "/"} />} />
    </Routes>
  );
}

export default App;
