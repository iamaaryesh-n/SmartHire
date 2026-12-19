import { FormEvent, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";

import { api } from "../api/client";
import Logo from "../components/Logo";
import { useAuth } from "../store/auth";

interface Sample {
  name: string;
  bars: [number, number, number];
  have: string[];
  miss: string[];
}

const SAMPLE: Sample[] = [
  { name: "candidate_a.pdf", bars: [1, 0.9, 1], have: ["python", "fastapi", "sql"], miss: [] },
  { name: "candidate_b.pdf", bars: [0.4, 0.7, 0.7], have: ["python"], miss: ["fastapi", "sql"] },
  { name: "candidate_c.pdf", bars: [0, 0.6, 1], have: [], miss: ["python", "fastapi", "sql"] },
];
const BAR_LABELS = ["Skills", "Profile", "Experience"];

export default function Login() {
  const { token, setToken } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (token) return <Navigate to="/" replace />;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "register") await api.register(email, password);
      const t = await api.login(email, password);
      setToken(t.access_token);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  };

  const field = "mt-1.5 w-full rounded-md border border-line bg-white px-3 py-2.5";

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <section className="hidden flex-col justify-between bg-ink p-12 text-paper lg:flex">
        <div>
          <h1 className="max-w-md text-4xl font-extrabold leading-tight tracking-tight">
            Upload resumes. See who fits the job, and why.
          </h1>
          <p className="mt-4 max-w-md text-paper/70">
            Each score is split into skills, profile match and experience, with lines from the resume as evidence.
          </p>
        </div>
        <div>
          <p className="mb-3 text-sm text-paper/60">Example result, synthetic data</p>
          <ol className="divide-y divide-paper/15 border-y border-paper/15">
            {SAMPLE.map((s, i) => (
              <li key={s.name} className="grid grid-cols-[2rem_1fr] gap-x-3 gap-y-2 py-4">
                <span className="text-2xl font-extrabold leading-none text-paper/50">{i + 1}</span>
                <div className="space-y-2">
                  <p className="text-sm font-semibold">{s.name}</p>
                  <div className="grid grid-cols-3 gap-3">
                    {s.bars.map((v, k) => (
                      <div key={BAR_LABELS[k]}>
                        <p className="text-xs text-paper/60">{BAR_LABELS[k]}</p>
                        <div className="mt-1 h-1.5 rounded-full bg-paper/20">
                          <div className="h-1.5 rounded-full bg-[#8f9bff]" style={{ width: `${v * 100}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                  <p className="flex flex-wrap gap-x-3 text-xs">
                    {s.have.map((h) => <span key={h} className="text-[#7fd1a8]">+ {h}</span>)}
                    {s.miss.map((m) => <span key={m} className="text-[#f0907d]">missing {m}</span>)}
                  </p>
                </div>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="flex items-center justify-center p-6">
        <form onSubmit={(e) => void submit(e)} className="w-full max-w-sm space-y-5">
          <Logo className="size-9" />
          <h2 className="text-2xl font-extrabold tracking-tight">
            {mode === "login" ? "Log in to SmartHire" : "Create your account"}
          </h2>
          <label className="block text-sm font-medium">
            Email
            <input className={field} type="email" required autoComplete="email" value={email}
              onChange={(e) => setEmail(e.target.value)} />
          </label>
          <label className="block text-sm font-medium">
            Password
            <input className={field} type="password" required minLength={8}
              autoComplete={mode === "login" ? "current-password" : "new-password"} value={password}
              onChange={(e) => setPassword(e.target.value)} />
            {mode === "register" && <span className="mt-1 block text-xs font-normal text-mute">Use at least 8 characters.</span>}
          </label>
          {error && <p role="alert" className="text-sm text-miss">{error}</p>}
          <button disabled={busy}
            className="w-full rounded-md bg-ink px-4 py-2.5 font-semibold text-paper hover:bg-ink/90 disabled:opacity-50">
            {mode === "login" ? "Log in" : "Create account"}
          </button>
          <button type="button" className="w-full text-sm text-mute hover:text-ink"
            onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(""); }}>
            {mode === "login" ? "No account yet? Create one" : "Already registered? Log in"}
          </button>
        </form>
      </section>
    </div>
  );
}
