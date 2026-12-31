import { ReactNode, RefObject, useEffect, useMemo, useRef, useState } from "react";

import { RankedCandidate, RankingOut, Requirement } from "../api/client";

type Sort = "score" | "experience" | "met" | "name";
type View = "list" | "matrix";

function metCount(c: RankedCandidate): number {
  return c.requirements_met.filter(Boolean).length;
}
const plural = (n: number, word: string): string => `${n} ${word}${n === 1 ? "" : "s"}`;
const years = (n: number): string => plural(n, "year");

const SORTS: Record<Sort, (a: RankedCandidate, b: RankedCandidate) => number> = {
  score: (a, b) => a.rank - b.rank,
  experience: (a, b) => b.years_experience - a.years_experience || a.rank - b.rank,
  met: (a, b) => metCount(b) - metCount(a) || a.rank - b.rank,
  name: (a, b) => a.display_name.localeCompare(b.display_name),
};
const SORT_LABELS: Record<Sort, string> = {
  score: "Best match", experience: "Most experience", met: "Most requirements met", name: "File name",
};

const escapeRe = (s: string): string => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

// A preferred skill that is already shown as a matched required skill is not shown twice.
function preferredOnly(c: RankedCandidate): string[] {
  const have = new Set(c.matched_required.map((s) => s.toLowerCase()));
  return c.matched_preferred.filter((p) => !have.has(p.toLowerCase()));
}

function Highlight({ text, term }: { text: string; term: string }): ReactNode {
  const parts = text.split(new RegExp(`(?<![A-Za-z0-9])(${escapeRe(term)})(?![A-Za-z0-9])`, "i"));
  return parts.map((p, i) =>
    i % 2 === 1 ? <mark key={i} className="rounded-sm bg-signal/15 px-0.5 text-ink">{p}</mark> : p,
  );
}

const Check = () => (
  <svg viewBox="0 0 12 12" className="size-3" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
    <path d="M2 6.5l2.5 2.5L10 3.5" />
  </svg>
);
const Cross = () => (
  <svg viewBox="0 0 12 12" className="size-3" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
    <path d="M3 3l6 6M9 3l-6 6" />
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
    <span title={label} className={`inline-flex max-w-[16rem] items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium ${style}`}>
      {kind === "miss" ? <Cross /> : <Check />}
      <span className="sr-only">{word} </span>
      <span className="truncate">{label}</span>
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

function ScoreRing({ score, size = 64 }: { score: number; size?: number }) {
  const r = 26;
  const circ = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, score));
  return (
    <span className="relative inline-flex shrink-0 items-center justify-center" style={{ width: size, height: size }}
      role="img" aria-label={`Score ${score.toFixed(1)} out of 100`}>
      <svg viewBox="0 0 64 64" width={size} height={size} className="-rotate-90" aria-hidden="true">
        <circle cx="32" cy="32" r={r} fill="none" strokeWidth="6" className="stroke-line" />
        <circle cx="32" cy="32" r={r} fill="none" strokeWidth="6" strokeLinecap="round" className="stroke-signal"
          strokeDasharray={`${(pct / 100) * circ} ${circ}`} />
      </svg>
      <span className="absolute text-sm font-extrabold leading-none tracking-tight">{score.toFixed(1)}</span>
    </span>
  );
}

function ReqBar({ met }: { met: boolean[] }) {
  const n = met.filter(Boolean).length;
  return (
    <span className="flex gap-1" role="img" aria-label={`${n} of ${met.length} requirements met`}>
      {met.map((m, i) => <span key={i} className={`h-2 flex-1 rounded-full ${m ? "bg-ok" : "bg-line"}`} />)}
    </span>
  );
}

function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-xl border border-line bg-surface p-4 shadow-card">
      <p className="text-3xl font-extrabold leading-none">{value}</p>
      <p className="mt-2 text-sm font-medium">{label}</p>
      {hint && <p className="text-xs text-mute">{hint}</p>}
    </div>
  );
}

function CandidateCard({ c, total, checked, onToggle, onOpen }: {
  c: RankedCandidate; total: number; checked: boolean; onToggle: () => void; onOpen: () => void;
}) {
  const pref = preferredOnly(c);
  const missing = c.missing_required.slice(0, 3);
  const more = c.missing_required.length - missing.length;
  return (
    <li className={`rounded-xl border bg-surface p-5 shadow-card transition-shadow hover:shadow-lift ${checked ? "border-signal ring-1 ring-signal" : "border-line"}`}>
      <div className="flex items-start gap-4">
        <input type="checkbox" checked={checked} onChange={onToggle}
          aria-label={`Select ${c.display_name} for export`} className="mt-3 size-4 shrink-0" />
        <span className={`inline-flex size-10 shrink-0 items-center justify-center rounded-lg text-lg font-extrabold ${c.rank === 1 ? "bg-ink text-paper" : "bg-tint text-ink"}`}>
          {c.rank}
        </span>
        <div className="min-w-0 flex-1 pt-0.5">
          <button type="button" onClick={onOpen} className="block max-w-full truncate text-left text-lg font-bold hover:text-signal">
            {c.display_name}
          </button>
          <p className="text-sm text-mute">{years(c.years_experience)} of experience</p>
        </div>
        <ScoreRing score={c.score} />
      </div>

      <div className="mt-4 space-y-4">
        {total > 0 && (
          <div>
            <div className="mb-1.5 flex justify-between text-xs text-mute">
              <span>Requirements</span>
              <span className="tabular-nums">{metCount(c)} of {total} met</span>
            </div>
            <ReqBar met={c.requirements_met} />
          </div>
        )}
        <div className="grid grid-cols-3 gap-4">
          <Meter label="Skills" value={c.breakdown.skills} />
          <Meter label="Profile" value={c.breakdown.semantic} />
          <Meter label="Experience" value={c.breakdown.experience} />
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {c.matched_required.map((s) => <Chip key={`h${s}`} label={s} kind="have" />)}
          {pref.map((s) => <Chip key={`p${s}`} label={s} kind="preferred" />)}
          {missing.map((s) => <Chip key={`m${s}`} label={s} kind="miss" />)}
          {more > 0 && <span className="text-xs text-mute">+{more} more missing</span>}
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between border-t border-line pt-3">
        <span className="text-xs text-mute">
          {c.evidence.length > 0 ? `${plural(c.evidence.length, "resume line")} quoted as evidence` : "No evidence lines found"}
        </span>
        <button type="button" onClick={onOpen} className="text-sm font-semibold text-signal hover:underline">View details</button>
      </div>
    </li>
  );
}

function Matrix({ rows, reqs, selected, onToggle, onOpen }: {
  rows: RankedCandidate[]; reqs: Requirement[]; selected: Set<number>;
  onToggle: (id: number) => void; onOpen: (id: number) => void;
}) {
  return (
    <div className="overflow-hidden rounded-xl border border-line bg-surface shadow-card">
      <div className="overflow-x-auto">
        <table className="w-full min-w-max border-collapse text-sm">
          <thead>
            <tr className="bg-tint/60 text-left text-xs text-mute">
              <th className="w-10 px-3 py-3"><span className="sr-only">Select</span></th>
              <th className="sticky left-0 bg-tint py-3 pr-4 font-medium">Candidate</th>
              <th className="px-3 py-3 text-right font-medium">Score</th>
              {reqs.map((r, i) => (
                <th key={i} title={r.options.join(", ")} className="px-3 py-3 font-medium">
                  <span className="block max-w-[8rem] truncate">{r.label}</span>
                </th>
              ))}
              <th className="px-3 py-3 text-right font-medium">Years</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((c) => (
              <tr key={c.resume_id} className="group border-t border-line hover:bg-tint/40">
                <td className="px-3 py-2.5">
                  <input type="checkbox" checked={selected.has(c.resume_id)} onChange={() => onToggle(c.resume_id)}
                    aria-label={`Select ${c.display_name} for export`} className="size-4" />
                </td>
                <td className="sticky left-0 bg-surface py-2.5 pr-4 group-hover:bg-tint">
                  <button type="button" onClick={() => onOpen(c.resume_id)} className="flex items-center gap-2 text-left font-semibold hover:text-signal">
                    <span className="inline-flex size-6 items-center justify-center rounded-md bg-tint text-xs font-extrabold">{c.rank}</span>
                    <span className="max-w-[12rem] truncate">{c.display_name}</span>
                  </button>
                </td>
                <td className="px-3 py-2.5 text-right font-bold">{c.score.toFixed(1)}</td>
                {reqs.map((r, i) => (
                  <td key={i} className="px-3 py-2.5 text-center">
                    {c.requirements_met[i] ? (
                      <span className="inline-flex size-5 items-center justify-center rounded-full bg-ok/15 text-ok">
                        <Check /><span className="sr-only">met</span>
                      </span>
                    ) : (
                      <span className="inline-flex size-5 items-center justify-center rounded-full border border-line">
                        <span className="sr-only">not met</span>
                      </span>
                    )}
                  </td>
                ))}
                <td className="px-3 py-2.5 text-right tabular-nums">{c.years_experience}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-line bg-surface p-4">
      <h4 className="mb-2 text-sm font-semibold">{title}</h4>
      {children}
    </section>
  );
}

function Drawer({ c, reqs, hasPrev, hasNext, onPrev, onNext, onClose, closeRef }: {
  c: RankedCandidate; reqs: Requirement[]; hasPrev: boolean; hasNext: boolean;
  onPrev: () => void; onNext: () => void; onClose: () => void; closeRef: RefObject<HTMLButtonElement>;
}) {
  const contact = c.candidate_name || c.email || c.phone;
  const pref = preferredOnly(c);
  return (
    <div className="fixed inset-0 z-40 flex justify-end" role="dialog" aria-modal="true" aria-label={`Details for ${c.display_name}`}>
      <div className="absolute inset-0 bg-ink/40" onClick={onClose} />
      <aside className="relative flex h-full w-full max-w-md flex-col gap-4 overflow-y-auto border-l border-line bg-paper p-6 shadow-lift">
        <div className="flex items-start justify-between gap-4">
          <div className="flex min-w-0 items-center gap-4">
            <ScoreRing score={c.score} size={72} />
            <div className="min-w-0">
              <p className="text-sm text-mute">Rank {c.rank}</p>
              <h3 className="truncate text-xl font-extrabold tracking-tight">{c.display_name}</h3>
              <p className="text-sm text-mute">{years(c.years_experience)} of experience</p>
            </div>
          </div>
          <button ref={closeRef} type="button" onClick={onClose} className="rounded-md border border-line bg-surface px-3 py-1.5 text-sm hover:bg-tint">Close</button>
        </div>

        <div className="grid grid-cols-3 gap-4 rounded-lg border border-line bg-surface p-4">
          <Meter label="Skills" value={c.breakdown.skills} />
          <Meter label="Profile" value={c.breakdown.semantic} />
          <Meter label="Experience" value={c.breakdown.experience} />
        </div>

        {(c.summary || c.explanation) && (
          <Panel title="Summary">
            {c.summary && <p className="mb-2 text-sm font-medium">{c.summary}</p>}
            <p className="text-sm">{c.explanation}</p>
          </Panel>
        )}

        <Panel title="Contact (read from the resume)">
          {contact ? (
            <dl className="space-y-1 text-sm">
              {c.candidate_name && <div className="flex gap-3"><dt className="w-14 text-mute">Name</dt><dd>{c.candidate_name}</dd></div>}
              {c.email && <div className="flex gap-3"><dt className="w-14 text-mute">Email</dt><dd><a className="text-signal hover:underline" href={`mailto:${c.email}`}>{c.email}</a></dd></div>}
              {c.phone && <div className="flex gap-3"><dt className="w-14 text-mute">Phone</dt><dd>{c.phone}</dd></div>}
            </dl>
          ) : (
            <p className="text-sm text-mute">No contact details found in the resume text.</p>
          )}
        </Panel>

        {reqs.length > 0 && (
          <Panel title={`Requirements (${metCount(c)} of ${reqs.length} met)`}>
            <ul className="space-y-2 text-sm">
              {reqs.map((r, i) => (
                <li key={i} className="flex items-start gap-2" title={r.options.join(", ")}>
                  <span className={`mt-0.5 inline-flex size-5 shrink-0 items-center justify-center rounded-full ${c.requirements_met[i] ? "bg-ok/15 text-ok" : "bg-miss/10 text-miss"}`}>
                    {c.requirements_met[i] ? <Check /> : <Cross />}
                    <span className="sr-only">{c.requirements_met[i] ? "met" : "not met"}</span>
                  </span>
                  <span>
                    {r.label}
                    {r.options.length > 1 && <span className="block text-xs text-mute">any of: {r.options.join(", ")}</span>}
                  </span>
                </li>
              ))}
            </ul>
          </Panel>
        )}

        {pref.length > 0 && (
          <Panel title="Preferred skills present">
            <div className="flex flex-wrap gap-1.5">{pref.map((s) => <Chip key={s} label={s} kind="preferred" />)}</div>
          </Panel>
        )}

        <Panel title="Evidence from the resume">
          {c.evidence.length > 0 ? (
            <ul className="space-y-2 text-sm">
              {c.evidence.map((ev) => (
                <li key={ev.skill} className="border-l-2 border-signal pl-3 text-mute"><Highlight text={ev.snippet} term={ev.skill} /></li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-mute">No matching lines to quote from this resume.</p>
          )}
        </Panel>

        <div className="mt-auto flex justify-between pt-2 text-sm">
          <button type="button" disabled={!hasPrev} onClick={onPrev} className="rounded-md border border-line bg-surface px-4 py-2 hover:bg-tint disabled:opacity-40">Previous</button>
          <button type="button" disabled={!hasNext} onClick={onNext} className="rounded-md border border-line bg-surface px-4 py-2 hover:bg-tint disabled:opacity-40">Next</button>
        </div>
      </aside>
    </div>
  );
}

export default function Results({ result, selected, onToggle, onSelectMany, onExport, exporting }: {
  result: RankingOut; selected: Set<number>; onToggle: (id: number) => void;
  onSelectMany: (ids: number[], on: boolean) => void; onExport: () => void; exporting: boolean;
}) {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<Sort>("score");
  const [hideZero, setHideZero] = useState(false);
  const [view, setView] = useState<View>("list");
  const [openId, setOpenId] = useState<number | null>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const reqs = result.requirements;
  const total = reqs.length;

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return result.ranked
      .filter((c) => {
        if (hideZero && total > 0 && metCount(c) === 0) return false;
        if (!q) return true;
        const hay = [c.display_name, c.candidate_name ?? "", ...c.matched_required, ...c.missing_required, ...c.matched_preferred]
          .join(" ").toLowerCase();
        return hay.includes(q);
      })
      .sort(SORTS[sort]);
  }, [result.ranked, query, sort, hideZero, total]);

  useEffect(() => {
    if (openId === null) return;
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") setOpenId(null); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [openId]);

  const open = result.ranked.find((c) => c.resume_id === openId) ?? null;
  const idx = shown.findIndex((c) => c.resume_id === openId);
  const meetAll = total > 0 ? result.ranked.filter((c) => metCount(c) === total).length : 0;
  const meetSome = result.ranked.filter((c) => metCount(c) > 0).length;
  const n = result.ranked.length;
  const field = "rounded-lg border border-line bg-surface px-3 py-2 text-sm";

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-3 gap-4">
        <Stat label="Candidates ranked" value={String(n)} hint={total > 0 ? `${plural(total, "requirement")} in this job` : undefined} />
        <Stat label="Meet every requirement" value={total > 0 ? String(meetAll) : "n/a"} hint={total > 0 ? `of ${n}` : undefined} />
        <Stat label="Match at least one" value={total > 0 ? String(meetSome) : "n/a"} hint={total > 0 ? `of ${n}` : undefined} />
      </div>

      <div className="space-y-3 rounded-xl border border-line bg-surface p-4 shadow-card">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-[12rem] flex-1">
            <svg viewBox="0 0 20 20" className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-mute"
              fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <circle cx="9" cy="9" r="5.5" /><path d="M13.5 13.5L17 17" />
            </svg>
            <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Search candidates"
              placeholder="Search name, file or skill" className={`${field} w-full pl-9`} />
          </div>
          <select value={sort} onChange={(e) => setSort(e.target.value as Sort)} aria-label="Sort candidates" className={field}>
            {(Object.keys(SORT_LABELS) as Sort[]).map((k) => <option key={k} value={k}>{SORT_LABELS[k]}</option>)}
          </select>
          <div className="flex overflow-hidden rounded-lg border border-line text-sm" role="group" aria-label="View">
            {(["list", "matrix"] as View[]).map((v) => (
              <button key={v} type="button" aria-pressed={view === v} onClick={() => setView(v)}
                className={`px-3.5 py-2 capitalize ${view === v ? "bg-ink text-paper" : "bg-surface hover:bg-tint"}`}>{v}</button>
            ))}
          </div>
          <button type="button" onClick={onExport} disabled={exporting}
            className="shrink-0 rounded-lg border border-ink px-4 py-2 text-sm font-semibold hover:bg-tint disabled:opacity-50">
            Export CSV ({selected.size ? `${selected.size} selected` : "all"})
          </button>
        </div>
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm">
          <label className="flex items-center gap-2 text-mute">
            <input type="checkbox" checked={hideZero} onChange={(e) => setHideZero(e.target.checked)} />
            Hide candidates matching no requirement
          </label>
          <button type="button" className="text-mute hover:text-ink" onClick={() => onSelectMany(shown.map((c) => c.resume_id), true)}>Select shown</button>
          <button type="button" className="text-mute hover:text-ink" onClick={() => onSelectMany(result.ranked.map((c) => c.resume_id), false)}>Clear selection</button>
          <span className="ml-auto text-mute">Showing {shown.length} of {n}</span>
        </div>
      </div>

      {shown.length === 0 ? (
        <div className="rounded-xl border border-dashed border-line bg-surface/60 px-6 py-12 text-center text-mute">
          No candidates match these filters.{" "}
          <button type="button" className="text-signal hover:underline" onClick={() => { setQuery(""); setHideZero(false); }}>Reset filters</button>
        </div>
      ) : view === "list" ? (
        <ol className="space-y-4">
          {shown.map((c) => (
            <CandidateCard key={c.resume_id} c={c} total={total} checked={selected.has(c.resume_id)}
              onToggle={() => onToggle(c.resume_id)} onOpen={() => setOpenId(c.resume_id)} />
          ))}
        </ol>
      ) : (
        <Matrix rows={shown} reqs={reqs} selected={selected} onToggle={onToggle} onOpen={setOpenId} />
      )}

      {result.failed.length > 0 && (
        <p className="rounded-lg border border-miss/30 bg-miss/5 px-4 py-3 text-sm text-miss">
          Could not read: {result.failed.map((f) => f.display_name).join(", ")}. Try ranking again.
        </p>
      )}

      {selected.size > 0 && (
        <div className="pointer-events-none fixed inset-x-0 bottom-6 z-30 flex justify-center px-4">
          <div role="region" aria-label="Selection actions"
            className="pointer-events-auto flex items-center gap-4 rounded-full bg-ink px-5 py-3 text-paper shadow-lift">
            <span className="text-sm font-medium">{selected.size} selected</span>
            <button type="button" onClick={onExport} disabled={exporting}
              className="rounded-full bg-paper px-4 py-1.5 text-sm font-semibold text-ink disabled:opacity-50">Export CSV</button>
            <button type="button" onClick={() => onSelectMany(result.ranked.map((c) => c.resume_id), false)}
              className="text-sm text-paper/70 hover:text-paper">Clear</button>
          </div>
        </div>
      )}

      {open && (
        <Drawer c={open} reqs={reqs} closeRef={closeRef} onClose={() => setOpenId(null)}
          hasPrev={idx > 0} hasNext={idx >= 0 && idx < shown.length - 1}
          onPrev={() => setOpenId(shown[idx - 1].resume_id)} onNext={() => setOpenId(shown[idx + 1].resume_id)} />
      )}
    </div>
  );
}
