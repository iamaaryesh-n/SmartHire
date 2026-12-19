import { ReactNode } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router-dom";

import { api } from "./api/client";
import JobDetail from "./pages/JobDetail";
import Jobs from "./pages/Jobs";
import Login from "./pages/Login";
import { useAuth } from "./store/auth";

function Layout({ children }: { children: ReactNode }) {
  const { token, logout } = useAuth();
  const navigate = useNavigate();
  if (!token) return <Navigate to="/login" replace />;

  const deleteAll = async () => {
    if (!window.confirm("Permanently delete your account, jobs and resumes?")) return;
    await api.deleteMe();
    logout();
    navigate("/login");
  };

  return (
    <div className="mx-auto max-w-4xl p-6">
      <header className="mb-6 flex items-center justify-between">
        <a href="/" className="text-xl font-bold">SmartHire</a>
        <div className="flex gap-4 text-sm">
          <button onClick={deleteAll} className="text-red-600 hover:underline">Delete my data</button>
          <button onClick={logout} className="hover:underline">Log out</button>
        </div>
      </header>
      {children}
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<Layout><Jobs /></Layout>} />
      <Route path="/jobs/:id" element={<Layout><JobDetail /></Layout>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
