# SmartHire fairness check

Run 2026-12-20T06:16:09+00:00 | LLM gemini/gemini-3.5-flash-lite | 15 held-out synthetic resumes (9 failed, 0 skipped: no name found)

## Redaction
- After swapping the candidate's name and contact details, the redacted text was identical for 15 of 15 resumes. With redaction on, the LLM receives identical input.

## Sensitivity without redaction (raw text sent to the LLM)
| Comparison | Resumes with different skills or years | Mean absolute years difference |
|---|---|---|
| Same text extracted twice (control) | 0 of 15 | 0.000 |
| Name and contact details swapped | 0 of 15 | 0.000 |

Swapped-name disagreements by name group: south_asian 0 of 5, anglo 0 of 4, arabic 0 of 3, east_asian 0 of 3

The swap disagreement did not exceed the control disagreement.

## Limits
- Synthetic resumes; only name and contact details are changed. Gendered wording, locations, school names, graduation years and employment gaps are not tested.
- Small sample: counts of 0 to a few cannot rule out a small effect.
- Name groups are a convenience for varied names, not claims about people.
