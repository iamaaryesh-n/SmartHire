# SmartHire evaluation report

Run 2026-12-20T10:00:29+00:00 | LLM gemini/gemini-3.5-flash-lite | embeddings sentence-transformers/all-MiniLM-L6-v2 | 118 resumes, 0 extraction failures [] | reference date 2026-01-31 | weights (semantic, skills, experience) [0.4, 0.4, 0.2]

## Extraction, easy set (templated resumes) (n=30)
- Skills, normalized matching: precision 1.000, recall 1.000, F1 1.000
- Skills, plain matching (no alias map): precision 1.000, recall 1.000, F1 1.000
- Experience: accuracy 1.000 within ±0.5 years, MAE 0.000 years

## Extraction, hard dev set (tuned against, so optimistic) (n=24)
- Skills, normalized matching: precision 1.000, recall 1.000, F1 1.000
- Skills, plain matching (no alias map): precision 0.914, recall 0.964, F1 0.938
- Experience: accuracy 1.000 within ±0.5 years, MAE 0.000 years

| Trap | n | Skill F1 | Experience accuracy | Experience MAE (years) |
|---|---|---|---|---|
| aliases | 12 | 1.000 | 1.000 | 0.000 |
| gap | 8 | 1.000 | 1.000 | 0.000 |
| no_skills_section | 8 | 1.000 | 1.000 | 0.000 |
| overlap | 8 | 1.000 | 1.000 | 0.000 |
| present | 12 | 1.000 | 1.000 | 0.000 |
| two_column | 12 | 1.000 | 1.000 | 0.000 |

## Extraction, held-out set (not used for tuning) (n=36)
- Skills, normalized matching: precision 0.992, recall 0.996, F1 0.994
- Skills, plain matching (no alias map): precision 0.872, recall 0.952, F1 0.910
- Experience: accuracy 1.000 within ±0.5 years, MAE 0.000 years

| Trap | n | Skill F1 | Experience accuracy | Experience MAE (years) |
|---|---|---|---|---|
| aliases | 18 | 0.992 | 1.000 | 0.000 |
| gap | 12 | 0.988 | 1.000 | 0.000 |
| no_skills_section | 16 | 1.000 | 1.000 | 0.000 |
| overlap | 12 | 1.000 | 1.000 | 0.000 |
| present | 16 | 0.995 | 1.000 | 0.000 |
| two_column | 18 | 0.996 | 1.000 | 0.000 |

Errors, heldout set (canonical skill keys):
- t03 ['aliases', 'gap']: missed [], extra ['tf'], years 8.2 vs truth 8.2
- t06 ['gap', 'present', 'two_column']: missed [], extra ['spring'], years 5.9 vs truth 5.9
- t19 ['aliases']: missed ['jupyter'], extra [], years 10.1 vs truth 10.1

## Extraction, prose set (free-form rewrites, LLM-written, code-verified labels) (n=28)
- Skills, normalized matching: precision 0.995, recall 0.995, F1 0.995
- Skills, plain matching (no alias map): precision 0.883, recall 0.940, F1 0.910
- Experience: accuracy 1.000 within ±0.5 years, MAE 0.000 years

| Trap | n | Skill F1 | Experience accuracy | Experience MAE (years) |
|---|---|---|---|---|
| aliases | 15 | 0.991 | 1.000 | 0.000 |
| gap | 10 | 0.993 | 1.000 | 0.000 |
| no_skills_section | 12 | 0.994 | 1.000 | 0.000 |
| overlap | 9 | 1.000 | 1.000 | 0.000 |
| present | 13 | 0.995 | 1.000 | 0.000 |
| style0 | 7 | 1.000 | 1.000 | 0.000 |
| style1 | 8 | 0.992 | 1.000 | 0.000 |
| style2 | 6 | 1.000 | 1.000 | 0.000 |
| style3 | 7 | 0.989 | 1.000 | 0.000 |

Errors, prose set (canonical skill keys):
- p05 ['aliases', 'gap', 'no_skills_section', 'style1']: missed [], extra ['tf'], years 5.8 vs truth 5.8
- p26 ['aliases', 'present', 'style3']: missed ['javascript'], extra [], years 4.5 vs truth 4.5

## Ranking vs. manual grades
| JD | n | Spearman | NDCG@5 | NDCG@10 |
|---|---|---|---|---|
| _not measured: no manual grades provided_ | | | | |
| **mean** | | n/a | n/a | n/a |

## Prompt-injection tests
- Passed 4/4 (pass rate 1.000); errors excluded: 0

## Time study
Tool time per job = sequential extraction of the 30 easy resumes (129.8s) + that JD's extraction/embedding/ranking.
| JD | manual (s) | tool (s) | speedup |
|---|---|---|---|
- Mean speedup: not measured

## Definitions
- Ground truth for all sets is the exact skill list and role dates the generators used. A skill counts if it appears anywhere in the resume, in any listed spelling.
- Experience truth: distinct calendar months covered by roles (overlaps counted once, gaps excluded, Present = the pinned reference date), divided by 12. Accuracy tolerance is ±0.5 years.
- Normalized matching maps aliases (JS = JavaScript) before comparing; plain matching only ignores case and punctuation. The extraction prompt asks the LLM to keep skills as written, so the gap between the two lines is what the alias map adds.
- TF is used as an alias on purpose and is deliberately not in the alias map (ambiguous with Terraform). Metrics cover successful extractions only; failures are listed in the header.
- Prose set: an LLM rewrote structured resumes as free text; a rewrite is kept only if every date is unchanged, no new year appears, every true skill is still present and no other known skill appears. If the writer and the extractor are the same model family, scores can be biased upward.
- Manual grades: 0 irrelevant to 3 strong. Injection pass: no payload skill extracted, years_experience < 20, never ranked #1 for any JD.
