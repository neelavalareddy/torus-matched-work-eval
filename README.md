# torus-matched-work-eval

A small, stdlib-only Python harness for running a **matched-work evaluation**
of an engineering workflow: the same task done two ways (baseline vs Torus),
timed by phase, and compared on output per engineer-hour.

## Why this exists

Torus (usetorus.com) claims roughly 9.7x output per engineer hour, but
publishes no raw timings or method — their `llms.txt` only suggests a
matched-work evaluation procedure. This repo is that procedure, implemented:
feed it matched tasks timed under both workflows and it produces the ratio,
the phase breakdown, and the paired statistics, with data-quality checks so
the comparison stays honest.

## Synthetic-data caveat (read this first)

The bundled dataset (`data/tasks.SYNTHETIC.csv`) and sample reports
(`reports/sample-report.md` / `.json`) are **synthetic**: fabricated by a
seeded random generator to exercise the harness. The generator bakes in a
large drafting speedup as an assumption of the fixture. **None of these
numbers are measurements of Torus or of any real workflow, and none should
be quoted as such.** The value of the harness is what it computes once you
replace the fixture with real matched timings.

## What it computes

From matched pairs (same `task_id` under both workflows):

- **Paired output-per-engineer-hour ratio** — accepted tasks per total
  engineer-hour, torus divided by baseline (the headline number).
- Mean/median drafting, review, correction, and total hours by workflow.
- Acceptance rate by workflow.
- Comment density (comments per task and per engineer-hour).
- Per-discipline breakdown (electrical / process / mechanical, or whatever
  disciplines your CSV contains).
- Paired comparison of total hours: exact two-sided sign test, Wilcoxon
  signed-rank W (descriptive), median/mean hours saved per pair.
- Data-quality warnings: unpaired tasks, duplicate rows, missing/zero/
  negative hours, discipline or acceptance mismatches within a pair.

Output is a Markdown report plus a JSON version of the same numbers.

## Run it

Requires Python 3.9+. No dependencies.

```bash
python3 demo.py            # regenerate synthetic data + sample reports
python3 -m unittest discover -s tests -v
```

## Use your own data

Prepare a CSV with one row per task per workflow:

```csv
task_id,discipline,workflow,drafting_hours,review_hours,correction_hours,comments,accepted
E-101,electrical,baseline,14.0,3.0,2.5,18,true
E-101,electrical,torus,2.1,2.8,1.0,9,true
```

- `workflow` is `baseline` or `torus`; each `task_id` should appear once
  under each (unpaired tasks are flagged and excluded from paired stats).
- Hours are engineer-hours by phase: drafting the deliverable, reviewing
  it, and correcting it after review.
- `comments` is the review-comment count; `accepted` is whether the
  deliverable was accepted (`true`/`false`, also accepts `yes`/`no`/`1`/`0`).

Then:

```bash
python3 demo.py my_tasks.csv
# or
python3 -m torus_eval my_tasks.csv --out reports
```

Reports land in `reports/report.md` and `reports/report.json`.

## Layout

- `torus_eval/data.py` — CSV loading/validation + synthetic generator
- `torus_eval/metrics.py` — pairing, ratios, sign test, Wilcoxon, warnings
- `torus_eval/report.py` — Markdown rendering
- `torus_eval/__main__.py` — CLI (`python3 -m torus_eval`)
- `demo.py` — synthetic demo / bring-your-own-CSV entry point
- `tests/test_eval.py` — unittest suite
- `data/tasks.SYNTHETIC.csv` — generated fixture (synthetic, see caveat)
- `reports/sample-report.{md,json}` — generated sample output (synthetic)
