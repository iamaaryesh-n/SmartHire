import { ChangeEvent, useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, Job, RankingOut, Resume } from "../api/client";

const msg = (e: unknown): string => (e instanceof Error ? e.message : "Failed");

export default function JobDetail() {
  const id = Number(useParams().id);
  const [job, setJob] = useState<Job | null>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [result, setResult] = useState<RankingOut | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");

  const load = useCallback(async () => {
    try {
      const [j, r] = await Promise.all([api.getJob(id), api.listResumes(id)]);
      setJob(j);
      setResumes(r);
    } catch (e) {
      setError(msg(e));
    }
  }, [id]);

  useEffect(() => { void load(); }, [load]);

  const upload = async (e: ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files ?? []);
    e.target.value = "";
    if (files.length === 0) return;
    setBusy("Uploading...");
    const errors: string[] = [];
    for (const f of files) {
      try {
        await api.uploadResume(id, f);
      } catch (err) {
        errors.push(`${f.name}: ${msg(err)}`);
      }
    }
    setError(errors.join(" | "));
    setBusy("");
    setResult(null);
    await load();
  };

  const remove = async (rid: number) => {
    await api.deleteResume(id, rid);
    setResult(null);
    await load();
  };

  const rank = async () => {
    setError("");
    setBusy("Ranking (the first run calls the LLM and can take a while)...");
    try {
      setResult(await api.rank(id));
    } catch (err) {
      setError(msg(err));
    } finally {
      setBusy("");
    }
  };

  if (!job) return <p>{error || "Loading..."}</p>;

  return (
    <div className="space-y-6">
      <Link to="/" className="text-sm text-indigo-600 hover:underline">&larr; Jobs</Link>
      <div className="rounded-lg bg-white p-4 shadow">
        <h1 className="text-xl font-bold">{job.title}</h1>
        <p className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap text-sm text-slate-600">
          {job.description}
        </p>
      </div>

      <div className="space-y-3 rounded-lg bg-white p-4 shadow">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold">Resumes ({resumes.length})</h2>
          <input type="file" accept="application/pdf,.pdf" multiple onChange={(e) => void upload(e)}
            disabled={!!busy} className="text-sm" />
        </div>
        <ul className="divide-y text-sm">
          {resumes.map((r) => (
            <li key={r.id} className="flex justify-between py-2">
              <span>{r.display_name} <span className="text-slate-400">({r.page_count} pg)</span></span>
              <button onClick={() => void remove(r.id)} className="text-red-600 hover:underline">Remove</button>
            </li>
          ))}
        </ul>
        <button onClick={() => void rank()} disabled={!!busy || resumes.length === 0}
          className="rounded bg-indigo-600 px-4 py-2 text-white disabled:opacity-50">
          Rank candidates
        </button>
        {busy && <p className="text-sm text-slate-500">{busy}</p>}
        {error && <p className="text-sm text-red-600">{error}</p>}
      </div>

      {result && (
        <div className="space-y-3">
          <h2 className="font-semibold">Ranked candidates</h2>
          {result.ranked.map((c) => (
            <div key={c.resume_id} className="space-y-2 rounded-lg bg-white p-4 shadow">
              <div className="flex items-baseline justify-between">
                <span className="font-medium">#{c.rank} {c.display_name}</span>
                <span className="text-lg font-bold text-indigo-600">{c.score}</span>
              </div>
              <div className="h-2 rounded bg-slate-200">
                <div className="h-2 rounded bg-indigo-600" style={{ width: `${Math.min(c.score, 100)}%` }} />
              </div>
              <p className="text-xs text-slate-500">
                semantic {c.breakdown.semantic} · skills {c.breakdown.skills} · experience {c.breakdown.experience}
              </p>
              <p className="text-sm">{c.explanation}</p>
              {c.evidence.length > 0 && (
                <ul className="space-y-1 text-xs text-slate-600">
                  {c.evidence.map((ev) => (
                    <li key={ev.skill}><b>{ev.skill}:</b> &ldquo;{ev.snippet}&rdquo;</li>
                  ))}
                </ul>
              )}
            </div>
          ))}
          {result.failed.length > 0 && (
            <p className="text-sm text-amber-700">
              Could not process: {result.failed.map((f) => f.display_name).join(", ")}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
