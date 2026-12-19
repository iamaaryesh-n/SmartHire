import { FormEvent, useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api, Job } from "../api/client";

export default function Jobs() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setJobs(await api.listJobs());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  const create = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await api.createJob(title, description);
      setTitle("");
      setDescription("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    }
  };

  const remove = async (id: number) => {
    if (!window.confirm("Delete this job and its resumes?")) return;
    await api.deleteJob(id);
    await load();
  };

  return (
    <div className="space-y-8">
      <form onSubmit={create} className="space-y-3 rounded-lg bg-white p-4 shadow">
        <h2 className="font-semibold">New job</h2>
        <input className="w-full rounded border p-2" placeholder="Title" required maxLength={200}
          value={title} onChange={(e) => setTitle(e.target.value)} />
        <textarea className="h-40 w-full rounded border p-2" placeholder="Paste the job description (min 10 chars)"
          required minLength={10} maxLength={20000} value={description}
          onChange={(e) => setDescription(e.target.value)} />
        {error && <p className="text-sm text-red-600">{error}</p>}
        <button className="rounded bg-indigo-600 px-4 py-2 text-white">Create job</button>
      </form>

      <ul className="space-y-2">
        {jobs.length === 0 && <li className="text-slate-500">No jobs yet.</li>}
        {jobs.map((j) => (
          <li key={j.id} className="flex items-center justify-between rounded-lg bg-white p-4 shadow">
            <Link to={`/jobs/${j.id}`} className="font-medium text-indigo-600 hover:underline">{j.title}</Link>
            <button onClick={() => void remove(j.id)} className="text-sm text-red-600 hover:underline">Delete</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
