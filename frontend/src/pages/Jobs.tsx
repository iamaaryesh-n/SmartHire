import { FormEvent, useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api, Job } from "../api/client";

const card = "rounded-xl border border-line bg-surface shadow-card";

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

  const field = "mt-1.5 w-full rounded-lg border border-line bg-surface px-3 py-2.5";

  return (
    <div className="grid gap-10 lg:grid-cols-[22rem_1fr] lg:items-start">
      <form onSubmit={(e) => void create(e)} className={`${card} space-y-4 p-5`}>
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
        <button className="w-full rounded-lg bg-ink px-4 py-2.5 font-semibold text-paper hover:bg-ink/90">Create job</button>
      </form>

      <section>
        <h1 className="text-3xl font-extrabold tracking-tight">Jobs</h1>
        {jobs === null ? (
          <p className="mt-6 text-mute">Loading...</p>
        ) : jobs.length === 0 ? (
          <div className="mt-6 rounded-xl border border-dashed border-line bg-surface/60 px-6 py-14 text-center">
            <p className="font-semibold">No jobs yet</p>
            <p className="mx-auto mt-1 max-w-sm text-sm text-mute">Paste a job description on the left to start ranking resumes.</p>
          </div>
        ) : (
          <ul className="mt-6 grid gap-4 sm:grid-cols-2">
            {jobs.map((j) => (
              <li key={j.id} className={`${card} flex flex-col justify-between p-5 transition-shadow hover:shadow-lift`}>
                <div className="min-w-0">
                  <Link to={`/jobs/${j.id}`} className="block truncate text-lg font-bold hover:text-signal">{j.title}</Link>
                  <p className="mt-1 text-sm text-mute">
                    Created {new Date(j.created_at).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })}
                  </p>
                </div>
                <div className="mt-6 flex items-center justify-between border-t border-line pt-3">
                  <Link to={`/jobs/${j.id}`} className="text-sm font-semibold text-signal hover:underline">Open job</Link>
                  <button onClick={() => void remove(j.id)} className="text-sm text-miss hover:underline">Delete</button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
