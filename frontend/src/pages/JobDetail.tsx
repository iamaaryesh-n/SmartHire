import { DragEvent, useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, Job, RankingOut, Resume } from "../api/client";
import Results from "../components/Results";

const msg = (e: unknown): string => (e instanceof Error ? e.message : "Something went wrong.");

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

  return (
    <div className="space-y-10">
      <header>
        <Link to="/" className="text-sm text-mute hover:text-ink">Back to jobs</Link>
        <h1 className="mt-2 text-3xl font-extrabold tracking-tight">{job.title}</h1>
        <details className="mt-3 max-w-3xl text-sm">
          <summary className="cursor-pointer text-mute hover:text-ink">Job description</summary>
          <p className="mt-2 max-h-56 overflow-auto whitespace-pre-wrap">{job.description}</p>
        </details>
      </header>

      <div className="grid gap-10 lg:grid-cols-[20rem_1fr]">
        <aside className="space-y-4">
          <h2 className="text-xl font-extrabold tracking-tight">Resumes ({resumes.length})</h2>
          <label
            onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={onDrop}
            className={`flex cursor-pointer flex-col gap-1 rounded-md border border-dashed px-4 py-7 text-center text-sm focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-signal ${drag ? "border-signal bg-signal/5" : "border-line bg-white"}`}>
            <span className="font-semibold">Drop PDF resumes here</span>
            <span className="text-mute">or click to choose files. PDF only, up to 5 MB and 10 pages each.</span>
            <input type="file" accept="application/pdf,.pdf" multiple className="sr-only" disabled={!!busy}
              onChange={(e) => {
                const files = Array.from(e.target.files ?? []);
                e.target.value = "";
                void addFiles(files);
              }} />
          </label>
          <ul className="divide-y divide-line border-y border-line text-sm">
            {resumes.map((r) => (
              <li key={r.id} className="flex items-center justify-between gap-3 py-2.5">
                <span className="min-w-0 truncate">
                  {r.display_name} <span className="text-mute">{r.page_count} {r.page_count === 1 ? "page" : "pages"}</span>
                </span>
                <button onClick={() => void remove(r.id)} aria-label={`Remove ${r.display_name}`}
                  className="text-miss hover:underline">Remove</button>
              </li>
            ))}
          </ul>
        </aside>

        <section className="min-w-0 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <h2 className="text-xl font-extrabold tracking-tight">Ranked candidates</h2>
            <div className="flex items-center gap-4">
              <label className="flex items-center gap-2 text-sm text-mute">
                <input type="checkbox" checked={summaries} onChange={(e) => setSummaries(e.target.checked)} />
                AI summaries (extra API calls)
              </label>
              <button onClick={() => void rank()} disabled={!!busy || resumes.length === 0}
                className="rounded-md bg-ink px-4 py-2.5 font-semibold text-paper hover:bg-ink/90 disabled:opacity-50">
                {result ? "Rank again" : "Rank candidates"}
              </button>
            </div>
          </div>

          {busy && (
            <div role="status">
              <div className="h-1 animate-pulse rounded-full bg-signal" />
              <p className="mt-2 text-sm text-mute">{busy}</p>
            </div>
          )}
          {errors.length > 0 && (
            <ul role="alert" className="space-y-1 text-sm text-miss">
              {errors.map((e) => <li key={e}>{e}</li>)}
            </ul>
          )}

          {!result && !busy && (
            <p className="max-w-md text-mute">
              {resumes.length === 0
                ? "Add resumes on the left, then rank them against this job."
                : "Rank the resumes to see scores, requirement coverage and the evidence behind each one."}
            </p>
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
