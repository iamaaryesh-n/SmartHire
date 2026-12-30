import { DragEvent, ReactNode, useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { api, Job, RankedCandidate, RankingOut, Resume } from "../api/client";

const msg = (e: unknown): string => (e instanceof Error ? e.message : "Something went wrong.");
const escapeRe = (s: string): string => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

function Highlight({ text, term }: { text: string; term: string }): ReactNode {
  const parts = text.split(new RegExp(`(?<![A-Za-z0-9])(${escapeRe(term)})(?![A-Za-z0-9])`, "i"));
  return parts.map((p, i) =>
    i % 2 === 1 ? <mark key={i} className="rounded-sm bg-signal/15 px-0.5 text-ink">{p}</mark> : p,
  );
}

const Icon = ({ d }: { d: string }) => (
  <svg viewBox="0 0 12 12" className="size-3" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
    <path d={d} />
  </svg>
);

function Chip({ label, kind }: { label: string; kind: "have" | "preferred" | "miss" }) {
  const style = {
    have: "bg-ok/10 text-ok",
    preferred: "border border-ok/40 text-ok",
    miss: "border border-miss/40 text-miss",
  }[kind];
  const word = { have: "matched", preferred: "preferred, matched", miss: "missing" }[kind];
  return (
    <span className={`inline-flex items-center gap-1 rounded-sm px-2 py-0.5 text-xs font-medium ${style}`}>
      <Icon d={kind === "miss" ? "M3 3l6 6M9 3l-6 6" : "M2 6.5l2.5 2.5L10 3.5"} />
      <span className="sr-only">{word} </span>
      {label}
    </span>
  );
}

function Meter({ label, value }: { label: string; value: number }) {
  const pct = Math.round(Math.max(0, Math.min(1, value)) * 100);
  return (
    <span className="block min-w-0">
      <span className="flex justify-between text-xs text-mute">
        <span>{label}</span>
        <span className="tabular-nums">{pct}%</span>
      </span>
      <span className="mt-1 block h-1.5 rounded-full bg-line" role="meter" aria-label={label}
        aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct}>
        <span className="block h-1.5 rounded-full bg-signal" style={{ width: `${pct}%` }} />
      </span>
    </span>
  );
}

function CandidateRow({ c, checked, onToggle }: { c: RankedCandidate; checked: boolean; onToggle: () => void }) {
  const [open, setOpen] = useState(c.rank === 1);
  return (
    <li className="flex items-start gap-3 border-b border-line">
      <input type="checkbox" checked={checked} onChange={onToggle}
        aria-label={`Select ${c.display_name} for export`} className="mt-7 size-4 shrink-0" />
      <div className="min-w-0 flex-1">
        <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}
          className="grid w-full grid-cols-[2.5rem_1fr_auto] items-start gap-x-4 gap-y-3 py-5 text-left">
          <span className={`text-3xl font-extrabold leading-none tabular-nums ${c.rank === 1 ? "text-ink" : "text-mute"}`}>
            {c.rank}
          </span>
          <span className="min-w-0">
            <span className="block truncate font-semibold">{c.display_name}</span>
            <span className="block text-sm text-mute">
              {c.years_experience} {c.years_experience === 1 ? "year" : "years"} of experience
            </span>
          </span>
          <span className="text-right">
            <span className="block text-3xl font-extrabold leading-none tabular-nums">{c.score.toFixed(1)}</span>
            <span className="text-xs text-mute">out of 100</span>
          </span>
          <span className="col-span-2 col-start-2 grid grid-cols-3 gap-4">
            <Meter label="Skills" value={c.breakdown.skills} />
            <Meter label="Profile" value={c.breakdown.semantic} />
            <Meter label="Experience" value={c.breakdown.experience} />
          </span>
          <span className="col-span-2 col-start-2 flex flex-wrap gap-1.5">
            {c.matched_required.map((s) => <Chip key={`h${s}`} label={s} kind="have" />)}
            {c.matched_preferred.map((s) => <Chip key={`p${s}`} label={s} kind="preferred" />)}
            {c.missing_required.map((s) => <Chip key={`m${s}`} label={s} kind="miss" />)}
          </span>
        </button>
        {open && (
          <div className="space-y-3 pb-6 pl-14 text-sm">
            {c.summary && <p className="font-medium">{c.summary}</p>}
            <p>{c.explanation}</p>
            {c.evidence.length > 0 ? (
              <ul className="space-y-2">
                {c.evidence.map((ev) => (
                  <li key={ev.skill} className="border-l-2 border-signal pl-3 text-mute">
                    <Highlight text={ev.snippet} term={ev.skill} />
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-mute">No matching lines to quote from this resume.</p>
            )}
          </div>
        )}
      </div>
    </li>
  );
}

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

  const exportCsv = async () => {
    setErrors([]);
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

        <section>
          <div className="flex items-center justify-between gap-4">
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
              {result && (
                <button onClick={() => void exportCsv()} disabled={!!busy}
                  className="rounded-md border border-ink px-4 py-2.5 font-semibold hover:bg-ink/5 disabled:opacity-50">
                  Export CSV ({selected.size ? `${selected.size} selected` : "all"})
                </button>
              )}
            </div>
          </div>

          {busy && (
            <div className="mt-4" role="status">
              <div className="h-1 animate-pulse rounded-full bg-signal" />
              <p className="mt-2 text-sm text-mute">{busy}</p>
            </div>
          )}
          {errors.length > 0 && (
            <ul role="alert" className="mt-4 space-y-1 text-sm text-miss">
              {errors.map((e) => <li key={e}>{e}</li>)}
            </ul>
          )}

          {!result && !busy && (
            <p className="mt-6 max-w-md text-mute">
              {resumes.length === 0
                ? "Add resumes on the left, then rank them against this job."
                : "Rank the resumes to see scores and the evidence behind each one."}
            </p>
          )}
          {result && (
            <>
              <ol className="mt-4 border-t border-line">
                {result.ranked.map((c) => (
                  <CandidateRow key={c.resume_id} c={c} checked={selected.has(c.resume_id)}
                    onToggle={() => toggle(c.resume_id)} />
                ))}
              </ol>
              {result.failed.length > 0 && (
                <p className="mt-4 text-sm text-miss">
                  Could not read: {result.failed.map((f) => f.display_name).join(", ")}. Try ranking again.
                </p>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
