"""Metrics: paired output-per-engineer-hour, phase hours, acceptance,
comment density, per-discipline breakdown, paired sign test, data quality.
"""

import math
import statistics
from collections import defaultdict

from .data import HOUR_FIELDS, WORKFLOWS, total_hours


def pair_rows(rows):
    """Group rows into matched pairs keyed by task_id.

    Returns (pairs, warnings) where pairs maps task_id ->
    {"baseline": row, "torus": row} for complete pairs only.
    """
    by_task = defaultdict(dict)
    warnings = []
    for row in rows:
        slot = by_task[row["task_id"]]
        if row["workflow"] in slot:
            warnings.append(
                f"task {row['task_id']}: duplicate {row['workflow']} row, "
                "keeping the first")
            continue
        slot[row["workflow"]] = row
    pairs = {}
    for task_id, slot in sorted(by_task.items()):
        if set(slot) == set(WORKFLOWS):
            pairs[task_id] = slot
            base, torus = slot["baseline"], slot["torus"]
            if base["discipline"] != torus["discipline"]:
                warnings.append(
                    f"task {task_id}: discipline mismatch within pair "
                    f"({base['discipline']} vs {torus['discipline']})")
            if base["accepted"] != torus["accepted"]:
                warnings.append(
                    f"task {task_id}: acceptance mismatch within pair "
                    f"(baseline accepted={base['accepted']}, "
                    f"torus accepted={torus['accepted']}) — output-per-hour "
                    "comparison for this pair is not apples-to-apples")
        else:
            present = ", ".join(sorted(slot))
            warnings.append(
                f"task {task_id}: unpaired (only {present}), "
                "excluded from paired stats")
    return pairs, warnings


def quality_warnings(rows):
    warnings = []
    for row in rows:
        label = f"task {row['task_id']} ({row['workflow']})"
        for field in HOUR_FIELDS:
            if row[field] < 0:
                warnings.append(f"{label}: negative {field} ({row[field]})")
            elif row[field] == 0 and field != "correction_hours":
                warnings.append(f"{label}: zero {field} — missing timing?")
        if total_hours(row) == 0:
            warnings.append(f"{label}: zero total hours — row carries no signal")
        if row["comments"] < 0:
            warnings.append(f"{label}: negative comment count ({row['comments']})")
    return warnings


def _workflow_summary(rows):
    """Summary stats for one workflow's rows (paired rows only upstream)."""
    n = len(rows)
    total = sum(total_hours(r) for r in rows)
    accepted = sum(1 for r in rows if r["accepted"])
    comments = sum(r["comments"] for r in rows)
    summary = {
        "tasks": n,
        "accepted": accepted,
        "acceptance_rate": accepted / n if n else None,
        "total_hours": total,
        "accepted_per_engineer_hour": accepted / total if total > 0 else None,
        "comments_total": comments,
        "comments_per_task": comments / n if n else None,
        "comments_per_hour": comments / total if total > 0 else None,
        "hours": {},
    }
    for field in list(HOUR_FIELDS) + ["total"]:
        values = [total_hours(r) if field == "total" else r[field] for r in rows]
        summary["hours"][field] = {
            "mean": statistics.fmean(values) if values else None,
            "median": statistics.median(values) if values else None,
        }
    return summary


def sign_test(differences):
    """Exact two-sided paired sign test on (baseline - torus) total hours.

    Positive difference = torus faster. Ties are dropped, per the classic
    sign test. Returns counts and the exact binomial p-value.
    """
    wins = sum(1 for d in differences if d > 0)
    losses = sum(1 for d in differences if d < 0)
    ties = sum(1 for d in differences if d == 0)
    n = wins + losses
    if n == 0:
        p_value = None
    else:
        k = min(wins, losses)
        tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
        p_value = min(1.0, 2 * tail)
    return {
        "pairs": len(differences),
        "torus_faster": wins,
        "baseline_faster": losses,
        "ties": ties,
        "p_value_two_sided": p_value,
        "median_hours_saved": statistics.median(differences) if differences else None,
        "mean_hours_saved": statistics.fmean(differences) if differences else None,
    }


def wilcoxon_signed_rank(differences):
    """Wilcoxon signed-rank W (sum of ranks for positive differences).

    Ties in |difference| get average ranks; zero differences are dropped.
    Reported as a descriptive statistic alongside the exact sign test —
    no p-value is claimed for it here.
    """
    nonzero = [d for d in differences if d != 0]
    order = sorted(range(len(nonzero)), key=lambda idx: abs(nonzero[idx]))
    rank_of = [0.0] * len(nonzero)
    i = 0
    while i < len(order):
        j = i
        while (j + 1 < len(order)
               and abs(nonzero[order[j + 1]]) == abs(nonzero[order[i]])):
            j += 1
        average_rank = (i + 1 + j + 1) / 2
        for k in range(i, j + 1):
            rank_of[order[k]] = average_rank
        i = j + 1
    w_plus = sum(rank_of[idx] for idx, d in enumerate(nonzero) if d > 0)
    w_minus = sum(rank_of[idx] for idx, d in enumerate(nonzero) if d < 0)
    return {"n_nonzero": len(nonzero), "w_plus": w_plus, "w_minus": w_minus}


def evaluate(rows, parse_warnings=None, synthetic=False, source=""):
    """Run the full evaluation over loaded rows. Returns a JSON-ready dict."""
    pairs, pair_warnings = pair_rows(rows)
    warnings = list(parse_warnings or []) + pair_warnings + quality_warnings(rows)

    paired_rows = {wf: [slot[wf] for slot in pairs.values()] for wf in WORKFLOWS}
    summaries = {wf: _workflow_summary(paired_rows[wf]) for wf in WORKFLOWS}

    base_rate = summaries["baseline"]["accepted_per_engineer_hour"]
    torus_rate = summaries["torus"]["accepted_per_engineer_hour"]
    ratio = (torus_rate / base_rate
             if base_rate and torus_rate is not None else None)

    differences = [
        total_hours(slot["baseline"]) - total_hours(slot["torus"])
        for slot in pairs.values()
    ]

    disciplines = {}
    by_discipline = defaultdict(list)
    for slot in pairs.values():
        by_discipline[slot["baseline"]["discipline"]].append(slot)
    for discipline, slots in sorted(by_discipline.items()):
        sub = {wf: _workflow_summary([s[wf] for s in slots]) for wf in WORKFLOWS}
        b = sub["baseline"]["accepted_per_engineer_hour"]
        t = sub["torus"]["accepted_per_engineer_hour"]
        disciplines[discipline] = {
            "pairs": len(slots),
            "output_per_hour_ratio": t / b if b and t is not None else None,
            "baseline": sub["baseline"],
            "torus": sub["torus"],
        }

    return {
        "synthetic": synthetic,
        "source": source,
        "rows_loaded": len(rows),
        "matched_pairs": len(pairs),
        "headline": {
            "output_per_engineer_hour_ratio_torus_vs_baseline": ratio,
            "baseline_accepted_per_engineer_hour": base_rate,
            "torus_accepted_per_engineer_hour": torus_rate,
        },
        "workflows": summaries,
        "paired_total_hours": {
            "sign_test": sign_test(differences),
            "wilcoxon_signed_rank": wilcoxon_signed_rank(differences),
        },
        "by_discipline": disciplines,
        "data_quality_warnings": warnings,
    }
