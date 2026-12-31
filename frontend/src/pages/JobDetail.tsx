import { DragEvent, useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, Job, RankingOut, Resume } from "../api/client";
import Results from "../components/Results";

const msg = (e: unknown): string => (e instanceof Error ? e.message : "Something went wrong.");
const card = "rounded-xl border border-line bg-surface shadow-card";

export default function JobDetail() {
  const id = Number(useParams().id);
  const [job, setJob] = useState<Job | null>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [result, setResult] = useState<RankingOut | null>(null);
  const [errors, setErrors] = useState<string[]>([]);
  const [busy, setBusy] = useState("");
  const [drag, setDrag] = useState(false);
  const [summaries, setSummaries] = useState(false);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [exporting, setExporting] = useState(false);

  const load = useCallback(async () => {
    try {
      const [j, r] = await Promise.all([api.getJob(id), api.listResumes(id)]);
      setJob(j);
      setResumes(r);
    } catch (e) {
      setErrors([msg(e)]);
    }
  }, [id]);

  useEffect(() => { void load(); }, [load]);

  const addFiles = async (all: File[]) => {
    const files = all.filter((f) => f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf"));
    if (files.length === 0) {
      setErrors(["Only PDF files are accepted."]);
      return;
    }
    setBusy("Uploading and reading PDFs...");
    const errs: string[] = all.length > files.length ? ["Skipped files that are not PDFs."] : [];
    for (const f of files) {
      try {
        await api.uploadResume(id, f);
      } catch (err) {
        errs.push(`${f.name}: ${msg(err)}`);
      }
    }
    setErrors(errs);
    setBusy("");
    setResult(null);
    await load();
  };

  const onDrop = (e: DragEvent<HTMLLabelElement>) => {
    e.preventDefault();
    setDrag(false);
    void addFiles(Array.from(e.dataTransfer.files));
  };

  const remove = async (rid: number) => {
    await api.deleteResume(id, rid);
    setResult(null);
    setSelected(new Set());
    await load();
  };

  const rank = async () => {
    setErrors([]);
    setBusy("Ranking. New resumes are read by the LLM once, then cached.");
    try {
      setResult(await api.rank(id, summaries));
      setSelected(new Set());
    } catch (err) {
      setErrors([msg(err)]);
    } finally {
      setBusy("");
    }
  };

  const toggle = (rid: number) =>
    setSelected((s) => {
      const n = new Set(s);
      if (n.has(rid)) n.delete(rid);
      else n.add(rid);
      return n;
    });

  const selectMany = (ids: number[], on: boolean) =>
    setSelected((s) => {
      const n = new Set(s);
      ids.forEach((i) => (on ? n.add(i) : n.delete(i)));
      return n;
    });

  const exportCsv = async () => {
    setErrors([]);
    setExporting(true);
    try {
      const blob = await api.exportCsv(id, selected.size ? [...selected] : null);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const slug = (job?.title ?? "job").toLowerCase().replace(/[^a-z0-9]+/g, "-");
      a.download = `smarthire_${slug}_${new Date().toISOString().slice(0, 10)}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setErrors([msg(err)]);
    } finally {
      setExporting(false);
    }
  };

  if (!job) return <p className={errors.length ? "text-miss" : "text-mute"}>{errors[0] ?? "Loading..."}</p>;

  const count = resumes.length;

  return (
    <div className="space-y-8">
      <header className={`${card} p-6`}>
        <Link to="/" className="text-sm text-mute hover:text-ink">Back to jobs</Link>
        <h1 className="mt-2 text-3xl font-extrabold tracking-tight">{job.title}</h1>
        <p className="mt-1 text-sm text-mute">
          Created {new Date(job.created_at).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })}
          {" · "}{count} {count === 1 ? "resume" : "resumes"} uploaded
        </p>
        <details className="mt-4 max-w-3xl text-sm">
          <summary className="cursor-pointer font-medium text-mute hover:text-ink">Job description</summary>
          <p className="mt-2 max-h-56 overflow-auto whitespace-pre-wrap rounded-lg bg-tint/60 p-4">{job.description}</p>
        </details>
      </header>

      <div className="grid gap-8 lg:grid-cols-[22rem_1fr] lg:items-start">
        <aside className="space-y-5">
          <section className={`${card} p-5`}>
            <h2 className="text-lg font-extrabold tracking-tight">Add resumes</h2>
            <label
              onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
              onDragLeave={() => setDrag(false)}
              onDrop={onDrop}
              className={`mt-3 flex cursor-pointer flex-col gap-1 rounded-lg border border-dashed px-4 py-8 text-center text-sm transition-colors focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-signal ${drag ? "border-signal bg-signal/5" : "border-line bg-tint/40 hover:bg-tint/70"}`}>
              <span className="font-semibold">Drop PDF resumes here</span>
              <span className="text-mute">or click to choose files. PDF only, up to 5 MB and 10 pages each.</span>
              <input type="file" accept="application/pdf,.pdf" multiple className="sr-only" disabled={!!busy}
                onChange={(e) => {
                  const files = Array.from(e.target.files ?? []);
                  e.target.value = "";
                  void addFiles(files);
                }} />
            </label>
          </section>

          <section className="space-y-3">
            <h2 className="px-1 text-sm font-semibold text-mute">Uploaded resumes ({count})</h2>
            {count === 0 ? (
              <p className="rounded-xl border border-dashed border-line px-4 py-6 text-center text-sm text-mute">Nothing uploaded yet.</p>
            ) : (
              <ul className="space-y-3">
                {resumes.map((r) => (
                  <li key={r.id} className="flex items-center gap-3 rounded-lg border border-line bg-surface px-3 py-2.5 shadow-card">
                    <span className="inline-flex size-9 shrink-0 items-center justify-center rounded-md bg-miss/10 text-[0.65rem] font-extrabold text-miss">PDF</span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-semibold">{r.display_name}</span>
                      <span className="block text-xs text-mute">{r.page_count} {r.page_count === 1 ? "page" : "pages"}</span>
                    </span>
                    <button onClick={() => void remove(r.id)} aria-label={`Remove ${r.display_name}`}
                      className="rounded-md px-2 py-1 text-sm text-miss hover:bg-miss/10">Remove</button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </aside>

        <section className="min-w-0 space-y-6">
          <div className={`${card} p-5`}>
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-xl font-extrabold tracking-tight">Ranked candidates</h2>
                <p className="text-sm text-mute">Resumes already read are reused, so ranking again is fast.</p>
              </div>
              <div className="flex items-center gap-4">
                <label className="flex items-center gap-2 text-sm text-mute">
                  <input type="checkbox" checked={summaries} onChange={(e) => setSummaries(e.target.checked)} />
                  AI summaries (extra API calls)
                </label>
                <button onClick={() => void rank()} disabled={!!busy || count === 0}
                  className="rounded-lg bg-ink px-5 py-2.5 font-semibold text-paper hover:bg-ink/90 disabled:opacity-50">
                  {result ? "Rank again" : "Rank candidates"}
                </button>
              </div>
            </div>
            {busy && (
              <div className="mt-4" role="status">
                <div className="h-1 animate-pulse rounded-full bg-signal" />
                <p className="mt-2 text-sm text-mute">{busy}</p>
              </div>
            )}
            {errors.length > 0 && (
              <ul role="alert" className="mt-4 space-y-1 rounded-lg border border-miss/30 bg-miss/5 px-4 py-3 text-sm text-miss">
                {errors.map((e) => <li key={e}>{e}</li>)}
              </ul>
            )}
          </div>

          {!result && !busy && (
            <div className="rounded-xl border border-dashed border-line bg-surface/60 px-6 py-14 text-center">
              <p className="font-semibold">{count === 0 ? "No resumes yet" : "Ready to rank"}</p>
              <p className="mx-auto mt-1 max-w-sm text-sm text-mute">
                {count === 0
                  ? "Add PDF resumes on the left, then rank them against this job."
                  : "Rank the resumes to see scores, requirement coverage and the evidence behind each one."}
              </p>
            </div>
          )}
          {result && (
            <Results result={result} selected={selected} onToggle={toggle} onSelectMany={selectMany}
              onExport={() => void exportCsv()} exporting={exporting} />
          )}
        </section>
      </div>
    </div>
  );
}
