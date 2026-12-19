import { ReactNode } from "react";
import { Link, Navigate, Route, Routes, useNavigate } from "react-router-dom";

import { api } from "./api/client";
import Logo from "./components/Logo";
import JobDetail from "./pages/JobDetail";
import Jobs from "./pages/Jobs";
import Login from "./pages/Login";
import { useAuth } from "./store/auth";

function Layout({ children }: { children: ReactNode }) {
  const { token, logout } = useAuth();
  const navigate = useNavigate();
  if (!token) return <Navigate to="/login" replace />;

  const deleteAll = async () => {
    if (!window.confirm("Delete your account, jobs, resumes and uploaded files? This cannot be undone.")) return;
    await api.deleteMe();
    logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen">
      <header className="border-b border-line">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-2.5 text-lg font-extrabold tracking-tight">
            <Logo className="size-6" />
            SmartHire
          </Link>
          <nav className="flex items-center gap-5 text-sm">
            <button onClick={logout} className="text-mute hover:text-ink">Log out</button>
            <button onClick={() => void deleteAll()} className="text-miss hover:underline">Delete my data</button>
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-10">{children}</main>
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
