"""Data loading, validation, and the synthetic dataset generator.

SYNTHETIC DATA WARNING: ``generate_synthetic_rows`` fabricates illustrative
numbers with a seeded RNG. They are NOT measurements of Torus or of any real
workflow, and must never be quoted as such. The point of the harness is that
you replace them with your own matched-task CSV (see README.md).
"""

import csv
import io
import random

COLUMNS = [
    "task_id",
    "discipline",
    "workflow",
    "drafting_hours",
    "review_hours",
    "correction_hours",
    "comments",
    "accepted",
]
WORKFLOWS = ("baseline", "torus")
DISCIPLINES = ("electrical", "process", "mechanical")
HOUR_FIELDS = ("drafting_hours", "review_hours", "correction_hours")

_TRUE = {"true", "1", "yes", "y", "t"}
_FALSE = {"false", "0", "no", "n", "f"}


def parse_bool(value):
    """Parse a CSV boolean. Returns True/False, or None if unrecognizable."""
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in _TRUE:
        return True
    if text in _FALSE:
        return False
    return None


def total_hours(row):
    return sum(row[field] for field in HOUR_FIELDS)


def load_csv(path):
    """Load matched-task rows from a CSV file. Returns (rows, warnings).

    Rows with unparseable numbers are skipped and reported as warnings
    rather than crashing the whole evaluation.
    """
    with open(path, newline="", encoding="utf-8") as handle:
        return parse_csv_text(handle.read())


def parse_csv_text(text):
    rows = []
    warnings = []
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return rows, ["CSV has no header row"]
    missing = [c for c in COLUMNS if c not in reader.fieldnames]
    if missing:
        warnings.append("CSV is missing columns: " + ", ".join(missing))
    for line_no, raw in enumerate(reader, start=2):
        row, problems = _parse_row(raw)
        for problem in problems:
            warnings.append(f"line {line_no}: {problem}")
        if row is not None:
            rows.append(row)
    return rows, warnings


def _parse_row(raw):
    problems = []
    task_id = (raw.get("task_id") or "").strip()
    discipline = (raw.get("discipline") or "").strip().lower()
    workflow = (raw.get("workflow") or "").strip().lower()
    if not task_id:
        return None, ["missing task_id, row skipped"]
    if workflow not in WORKFLOWS:
        return None, [f"task {task_id}: unknown workflow {workflow!r}, row skipped"]
    row = {"task_id": task_id, "discipline": discipline or "unknown",
           "workflow": workflow}
    for field in HOUR_FIELDS:
        text = (raw.get(field) or "").strip()
        try:
            row[field] = float(text)
        except ValueError:
            problems.append(f"task {task_id} ({workflow}): {field}={text!r} "
                            "is not a number, treated as 0")
            row[field] = 0.0
    text = (raw.get("comments") or "").strip()
    try:
        row["comments"] = int(float(text)) if text else 0
    except ValueError:
        problems.append(f"task {task_id} ({workflow}): comments={text!r} "
                        "is not a number, treated as 0")
        row["comments"] = 0
    accepted = parse_bool(raw.get("accepted") or "")
    if accepted is None:
        problems.append(f"task {task_id} ({workflow}): accepted="
                        f"{raw.get('accepted')!r} not recognized, treated as False")
        accepted = False
    row["accepted"] = accepted
    return row, problems


def rows_to_csv_text(rows):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS)
    writer.writeheader()
    for row in rows:
        out = dict(row)
        out["accepted"] = str(row["accepted"]).lower()
        for field in HOUR_FIELDS:
            out[field] = f"{row[field]:.2f}"
        writer.writerow({c: out[c] for c in COLUMNS})
    return buffer.getvalue()


def _clip(value, low):
    return max(low, value)


def generate_synthetic_rows(n_pairs=40, seed=7):
    """Generate SYNTHETIC matched pairs. Illustrative only — see module docstring.

    The generator bakes in a large drafting speedup and slightly better
    acceptance for the torus workflow so the report math has something to
    chew on. That is an assumption of the fixture, not a finding.
    """
    rng = random.Random(seed)
    rows = []
    for i in range(n_pairs):
        task_id = f"SYN-{i + 1:03d}"
        discipline = DISCIPLINES[i % len(DISCIPLINES)]
        # Baseline: drafting dominates; review/correction are real work.
        base_draft = _clip(rng.gauss(14.0, 5.0), 2.0)
        base_review = _clip(rng.gauss(3.0, 1.2), 0.25)
        base_correct = _clip(rng.gauss(2.5, 1.5), 0.0)
        base_comments = max(0, round(rng.gauss(18, 7)))
        base_accepted = rng.random() < 0.85
        # Torus: drafting mostly automated, review stays human, fewer fixes.
        torus_draft = _clip(base_draft * rng.uniform(0.08, 0.25), 0.1)
        torus_review = _clip(base_review * rng.uniform(0.7, 1.1), 0.25)
        torus_correct = _clip(base_correct * rng.uniform(0.3, 0.8), 0.0)
        torus_comments = max(0, round(base_comments * rng.uniform(0.4, 0.9)))
        torus_accepted = rng.random() < 0.92
        rows.append({
            "task_id": task_id, "discipline": discipline, "workflow": "baseline",
            "drafting_hours": round(base_draft, 2),
            "review_hours": round(base_review, 2),
            "correction_hours": round(base_correct, 2),
            "comments": base_comments, "accepted": base_accepted,
        })
        rows.append({
            "task_id": task_id, "discipline": discipline, "workflow": "torus",
            "drafting_hours": round(torus_draft, 2),
            "review_hours": round(torus_review, 2),
            "correction_hours": round(torus_correct, 2),
            "comments": torus_comments, "accepted": torus_accepted,
        })
    return rows
