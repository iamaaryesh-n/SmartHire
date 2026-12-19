import { FormEvent, useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api, Job } from "../api/client";

export default function Jobs() {
  const [jobs, setJobs] = useState<Job[] | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setJobs(await api.listJobs());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load jobs.");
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
      setError(err instanceof Error ? err.message : "Could not create the job.");
    }
  };

  const remove = async (id: number) => {
    if (!window.confirm("Delete this job and all its resumes?")) return;
    await api.deleteJob(id);
    await load();
  };

  const field = "mt-1.5 w-full rounded-md border border-line bg-white px-3 py-2.5";

  return (
    <div className="grid gap-12 lg:grid-cols-[22rem_1fr]">
      <form onSubmit={(e) => void create(e)} className="space-y-4">
        <h2 className="text-xl font-extrabold tracking-tight">New job</h2>
        <label className="block text-sm font-medium">
          Job title
          <input className={field} required maxLength={200} value={title}
            onChange={(e) => setTitle(e.target.value)} />
        </label>
        <label className="block text-sm font-medium">
          Job description
          <textarea className={`${field} h-48`} required minLength={10} maxLength={20000}
            placeholder="Paste the full posting: required skills, years of experience, education."
            value={description} onChange={(e) => setDescription(e.target.value)} />
        </label>
        {error && <p role="alert" className="text-sm text-miss">{error}</p>}
        <button className="rounded-md bg-ink px-4 py-2.5 font-semibold text-paper hover:bg-ink/90">Create job</button>
      </form>

      <section>
        <h1 className="text-3xl font-extrabold tracking-tight">Jobs</h1>
        {jobs === null ? (
          <p className="mt-6 text-mute">Loading...</p>
        ) : jobs.length === 0 ? (
          <p className="mt-6 text-mute">No jobs yet. Paste a job description to start ranking resumes.</p>
        ) : (
          <ul className="mt-6 divide-y divide-line border-y border-line">
            {jobs.map((j) => (
              <li key={j.id} className="flex items-center justify-between gap-4 py-4">
                <div className="min-w-0">
                  <Link to={`/jobs/${j.id}`} className="block truncate text-lg font-semibold hover:text-signal">
                    {j.title}
                  </Link>
                  <p className="text-sm text-mute">
                    Created {new Date(j.created_at).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })}
                  </p>
                </div>
                <button onClick={() => void remove(j.id)} className="text-sm text-miss hover:underline">
                  Delete
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
