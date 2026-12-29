# Matched-work evaluation: baseline vs torus

> **SYNTHETIC DATA** — every number below comes from a seeded random generator, not from real engineering work. It demonstrates the harness only. Do not quote these figures as measurements of Torus or of any workflow.

Source: `data/tasks.SYNTHETIC.csv (seed=7)`  
Rows loaded: 80  
Matched pairs: 40

## Headline

- Output per engineer-hour (accepted tasks / total hours): baseline 0.0458, torus 0.1409
- **Paired output-per-engineer-hour ratio (torus / baseline): 3.07x**

## By workflow (matched pairs only)

| Metric | Baseline | Torus |
|---|---|---|
| Tasks | 40 | 40 |
| Accepted | 37 | 35 |
| Acceptance rate | 92.5% | 87.5% |
| Total engineer-hours | 807.7 | 248.5 |
| Accepted tasks / engineer-hour | 0.0458 | 0.1409 |
| Comments per task | 18.5 | 12.0 |
| Comments per engineer-hour | 0.92 | 1.93 |

### Hours by phase (mean / median)

| Phase | Baseline mean | Baseline median | Torus mean | Torus median |
|---|---|---|---|---|
| drafting_hours | 14.64 | 15.44 | 2.19 | 1.89 |
| review_hours | 2.95 | 2.99 | 2.52 | 2.58 |
| correction_hours | 2.60 | 2.54 | 1.50 | 1.53 |
| total | 20.19 | 21.46 | 6.21 | 5.98 |

## Paired comparison (total hours per matched pair)

- Pairs: 40 (torus faster 40, baseline faster 0, ties 0)
- Median hours saved per pair (baseline - torus): 14.73
- Mean hours saved per pair: 13.98
- Sign test (exact, two-sided): p = 1.819e-12
- Wilcoxon signed-rank: W+ = 820.0, W- = 0 (n = 40 nonzero pairs; descriptive only)

## By discipline

| Discipline | Pairs | Output/hour ratio | Baseline median total h | Torus median total h | Baseline accept | Torus accept |
|---|---|---|---|---|---|---|
| electrical | 14 | 3.81x | 19.96 | 5.54 | 78.6% | 92.9% |
| mechanical | 13 | 2.72x | 21.58 | 6.29 | 100.0% | 84.6% |
| process | 13 | 2.80x | 22.08 | 6.98 | 100.0% | 84.6% |

## Data-quality warnings

- task SYN-016: acceptance mismatch within pair (baseline accepted=True, torus accepted=False) — output-per-hour comparison for this pair is not apples-to-apples
- task SYN-019: acceptance mismatch within pair (baseline accepted=False, torus accepted=True) — output-per-hour comparison for this pair is not apples-to-apples
- task SYN-028: acceptance mismatch within pair (baseline accepted=False, torus accepted=True) — output-per-hour comparison for this pair is not apples-to-apples
- task SYN-029: acceptance mismatch within pair (baseline accepted=True, torus accepted=False) — output-per-hour comparison for this pair is not apples-to-apples
- task SYN-031: acceptance mismatch within pair (baseline accepted=False, torus accepted=True) — output-per-hour comparison for this pair is not apples-to-apples
- task SYN-033: acceptance mismatch within pair (baseline accepted=True, torus accepted=False) — output-per-hour comparison for this pair is not apples-to-apples
- task SYN-035: acceptance mismatch within pair (baseline accepted=True, torus accepted=False) — output-per-hour comparison for this pair is not apples-to-apples
- task SYN-036: acceptance mismatch within pair (baseline accepted=True, torus accepted=False) — output-per-hour comparison for this pair is not apples-to-apples

## Method note

Matched-work procedure: the same task is done under both workflows and timed by phase (drafting, review, correction), with acceptance and review-comment counts recorded. Output per engineer-hour is accepted tasks divided by total engineer-hours over matched pairs; the headline ratio divides the torus rate by the baseline rate. Unpaired tasks are excluded from paired stats and flagged above. Acceptance mismatches within a pair are flagged because they break the apples-to-apples comparison for that pair.
