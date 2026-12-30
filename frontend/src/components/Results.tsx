import { ReactNode, useEffect, useMemo, useRef, useState } from "react";

import { RankedCandidate, RankingOut, Requirement } from "../api/client";

type Sort = "score" | "experience" | "met" | "name";
type View = "list" | "matrix";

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
function metCount(c: RankedCandidate): number {
  return c.requirements_met.filter(Boolean).length;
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
    <span title={label} className={`inline-flex max-w-[16rem] items-center gap-1 rounded-sm px-2 py-0.5 text-xs font-medium ${style}`}>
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

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-0 flex-1 border-l border-line pl-5 first:border-l-0 first:pl-0">
      <p className="text-3xl font-extrabold leading-none tabular-nums">{value}</p>
      <p className="mt-1.5 text-sm text-mute">{label}</p>
    </div>
  );
}

function Row({ c, total, checked, onToggle, onOpen }: {
  c: RankedCandidate; total: number; checked: boolean; onToggle: () => void; onOpen: () => void;
}) {
  const missing = c.missing_required.slice(0, 3);
  const more = c.missing_required.length - missing.length;
  return (
    <li className="flex items-start gap-3 border-b border-line">
      <input type="checkbox" checked={checked} onChange={onToggle}
        aria-label={`Select ${c.display_name} for export`} className="mt-7 size-4 shrink-0" />
      <button type="button" onClick={onOpen}
        className="grid min-w-0 flex-1 grid-cols-[2.5rem_1fr_auto] items-start gap-x-4 gap-y-3 py-5 text-left hover:bg-ink/5">
        <span className={`text-3xl font-extrabold leading-none tabular-nums ${c.rank === 1 ? "text-ink" : "text-mute"}`}>{c.rank}</span>
        <span className="min-w-0">
          <span className="block truncate font-semibold">{c.display_name}</span>
          <span className="block text-sm text-mute">
            {total > 0 ? `${metCount(c)} of ${total} requirements met · ` : ""}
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
        <span className="col-span-2 col-start-2 flex flex-wrap items-center gap-1.5">
          {c.matched_required.map((s) => <Chip key={`h${s}`} label={s} kind="have" />)}
          {c.matched_preferred.map((s) => <Chip key={`p${s}`} label={s} kind="preferred" />)}
          {missing.map((s) => <Chip key={`m${s}`} label={s} kind="miss" />)}
          {more > 0 && <span className="text-xs text-mute">+{more} more missing</span>}
        </span>
      </button>
    </li>
  );
}

function Matrix({ rows, reqs, selected, onToggle, onOpen }: {
  rows: RankedCandidate[]; reqs: Requirement[]; selected: Set<number>;
  onToggle: (id: number) => void; onOpen: (id: number) => void;
}) {
  return (
    <div className="overflow-x-auto border-y border-line">
      <table className="w-full min-w-max border-collapse text-sm">
        <thead>
          <tr className="text-left text-xs text-mute">
            <th className="w-8 py-2"><span className="sr-only">Select</span></th>
            <th className="sticky left-0 bg-paper py-2 pr-4 font-medium">Candidate</th>
            <th className="px-3 py-2 text-right font-medium">Score</th>
            {reqs.map((r, i) => (
              <th key={i} title={r.options.join(", ")} className="px-3 py-2 font-medium">
                <span className="block max-w-[8rem] truncate">{r.label}</span>
              </th>
            ))}
            <th className="px-3 py-2 text-right font-medium">Years</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((c) => (
            <tr key={c.resume_id} className="border-t border-line hover:bg-ink/5">
              <td className="py-2">
                <input type="checkbox" checked={selected.has(c.resume_id)} onChange={() => onToggle(c.resume_id)}
                  aria-label={`Select ${c.display_name} for export`} className="size-4" />
              </td>
              <td className="sticky left-0 bg-paper py-2 pr-4">
                <button type="button" onClick={() => onOpen(c.resume_id)} className="flex items-center gap-2 text-left font-semibold hover:text-signal">
                  <span className="tabular-nums text-mute">{c.rank}</span>
                  <span className="max-w-[12rem] truncate">{c.display_name}</span>
                </button>
              </td>
              <td className="px-3 py-2 text-right font-bold tabular-nums">{c.score.toFixed(1)}</td>
              {reqs.map((r, i) => (
                <td key={i} className="px-3 py-2 text-center">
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
              <td className="px-3 py-2 text-right tabular-nums">{c.years_experience}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Drawer({ c, reqs, hasPrev, hasNext, onPrev, onNext, onClose, closeRef }: {
  c: RankedCandidate; reqs: Requirement[]; hasPrev: boolean; hasNext: boolean;
  onPrev: () => void; onNext: () => void; onClose: () => void; closeRef: React.RefObject<HTMLButtonElement>;
}) {
  const contact = c.candidate_name || c.email || c.phone;
  return (
    <div className="fixed inset-0 z-40 flex justify-end" role="dialog" aria-modal="true" aria-label={`Details for ${c.display_name}`}>
      <div className="absolute inset-0 bg-ink/30" onClick={onClose} />
      <aside className="relative flex h-full w-full max-w-md flex-col gap-6 overflow-y-auto border-l border-line bg-paper p-6">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <p className="text-sm text-mute">Rank {c.rank}</p>
            <h3 className="truncate text-xl font-extrabold tracking-tight">{c.display_name}</h3>
          </div>
          <button ref={closeRef} type="button" onClick={onClose} className="rounded-md border border-line px-3 py-1.5 text-sm hover:bg-ink/5">Close</button>
        </div>

        <div>
          <p className="text-5xl font-extrabold leading-none tabular-nums">{c.score.toFixed(1)}</p>
          <p className="mt-1 text-sm text-mute">
            out of 100 · {c.years_experience} {c.years_experience === 1 ? "year" : "years"} of experience
          </p>
          <div className="mt-4 grid grid-cols-3 gap-4">
            <Meter label="Skills" value={c.breakdown.skills} />
            <Meter label="Profile" value={c.breakdown.semantic} />
            <Meter label="Experience" value={c.breakdown.experience} />
          </div>
        </div>

        <section>
          <h4 className="mb-2 text-sm font-semibold">Contact (read from the resume)</h4>
          {contact ? (
            <dl className="space-y-1 text-sm">
              {c.candidate_name && <div className="flex gap-3"><dt className="w-14 text-mute">Name</dt><dd>{c.candidate_name}</dd></div>}
              {c.email && <div className="flex gap-3"><dt className="w-14 text-mute">Email</dt><dd><a className="text-signal hover:underline" href={`mailto:${c.email}`}>{c.email}</a></dd></div>}
              {c.phone && <div className="flex gap-3"><dt className="w-14 text-mute">Phone</dt><dd>{c.phone}</dd></div>}
            </dl>
          ) : (
            <p className="text-sm text-mute">No contact details found in the resume text.</p>
          )}
        </section>

        {c.summary && <p className="font-medium">{c.summary}</p>}
        <p className="text-sm">{c.explanation}</p>

        {reqs.length > 0 && (
          <section>
            <h4 className="mb-2 text-sm font-semibold">Requirements ({metCount(c)} of {reqs.length} met)</h4>
            <ul className="space-y-1.5 text-sm">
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
          </section>
        )}

        {c.matched_preferred.length > 0 && (
          <section>
            <h4 className="mb-2 text-sm font-semibold">Preferred skills present</h4>
            <div className="flex flex-wrap gap-1.5">{c.matched_preferred.map((s) => <Chip key={s} label={s} kind="preferred" />)}</div>
          </section>
        )}

        <section>
          <h4 className="mb-2 text-sm font-semibold">Evidence from the resume</h4>
          {c.evidence.length > 0 ? (
            <ul className="space-y-2 text-sm">
              {c.evidence.map((ev) => (
                <li key={ev.skill} className="border-l-2 border-signal pl-3 text-mute"><Highlight text={ev.snippet} term={ev.skill} /></li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-mute">No matching lines to quote from this resume.</p>
          )}
        </section>

        <div className="mt-auto flex justify-between border-t border-line pt-4 text-sm">
          <button type="button" disabled={!hasPrev} onClick={onPrev} className="rounded-md border border-line px-3 py-1.5 hover:bg-ink/5 disabled:opacity-40">Previous</button>
          <button type="button" disabled={!hasNext} onClick={onNext} className="rounded-md border border-line px-3 py-1.5 hover:bg-ink/5 disabled:opacity-40">Next</button>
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
  const field = "rounded-md border border-line bg-white px-3 py-2 text-sm";

  return (
    <div className="space-y-5">
      <div className="flex gap-5 border-y border-line py-4">
        <Stat label="Candidates ranked" value={String(result.ranked.length)} />
        <Stat label="Meet every requirement" value={total > 0 ? String(meetAll) : "n/a"} />
        <Stat label="Match at least one" value={total > 0 ? String(meetSome) : "n/a"} />
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Search candidates"
          placeholder="Search name, file or skill" className={`${field} min-w-[12rem] flex-1`} />
        <select value={sort} onChange={(e) => setSort(e.target.value as Sort)} aria-label="Sort candidates" className={field}>
          {(Object.keys(SORT_LABELS) as Sort[]).map((k) => <option key={k} value={k}>{SORT_LABELS[k]}</option>)}
        </select>
        <div className="flex overflow-hidden rounded-md border border-line text-sm" role="group" aria-label="View">
          {(["list", "matrix"] as View[]).map((v) => (
            <button key={v} type="button" aria-pressed={view === v} onClick={() => setView(v)}
              className={`px-3 py-2 capitalize ${view === v ? "bg-ink text-paper" : "bg-white hover:bg-ink/5"}`}>{v}</button>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
        <div className="flex flex-wrap items-center gap-4">
          <label className="flex items-center gap-2 text-mute">
            <input type="checkbox" checked={hideZero} onChange={(e) => setHideZero(e.target.checked)} />
            Hide candidates matching no requirement
          </label>
          <button type="button" className="text-mute hover:text-ink" onClick={() => onSelectMany(shown.map((c) => c.resume_id), true)}>Select shown</button>
          <button type="button" className="text-mute hover:text-ink" onClick={() => onSelectMany(result.ranked.map((c) => c.resume_id), false)}>Clear selection</button>
          <span className="text-mute">Showing {shown.length} of {result.ranked.length}</span>
        </div>
        <button type="button" onClick={onExport} disabled={exporting}
          className="rounded-md border border-ink px-4 py-2 font-semibold hover:bg-ink/5 disabled:opacity-50">
          Export CSV ({selected.size ? `${selected.size} selected` : "all"})
        </button>
      </div>

      {shown.length === 0 ? (
        <p className="border-y border-line py-8 text-center text-mute">
          No candidates match these filters.{" "}
          <button type="button" className="text-signal hover:underline" onClick={() => { setQuery(""); setHideZero(false); }}>Reset filters</button>
        </p>
      ) : view === "list" ? (
        <ol className="border-t border-line">
          {shown.map((c) => (
            <Row key={c.resume_id} c={c} total={total} checked={selected.has(c.resume_id)}
              onToggle={() => onToggle(c.resume_id)} onOpen={() => setOpenId(c.resume_id)} />
          ))}
        </ol>
      ) : (
        <Matrix rows={shown} reqs={reqs} selected={selected} onToggle={onToggle} onOpen={setOpenId} />
      )}

      {result.failed.length > 0 && (
        <p className="text-sm text-miss">
          Could not read: {result.failed.map((f) => f.display_name).join(", ")}. Try ranking again.
        </p>
      )}

      {open && (
        <Drawer c={open} reqs={reqs} closeRef={closeRef} onClose={() => setOpenId(null)}
          hasPrev={idx > 0} hasNext={idx >= 0 && idx < shown.length - 1}
          onPrev={() => setOpenId(shown[idx - 1].resume_id)} onNext={() => setOpenId(shown[idx + 1].resume_id)} />
      )}
    </div>
  );
}
