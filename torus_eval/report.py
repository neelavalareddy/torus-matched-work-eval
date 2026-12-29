"""Markdown rendering of an evaluation result dict (see metrics.evaluate)."""


def _fmt(value, digits=3):
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _pct(value):
    return "n/a" if value is None else f"{value * 100:.1f}%"


def render_markdown(result):
    lines = []
    lines.append("# Matched-work evaluation: baseline vs torus")
    lines.append("")
    if result["synthetic"]:
        lines.append("> **SYNTHETIC DATA** — every number below comes from a "
                     "seeded random generator, not from real engineering "
                     "work. It demonstrates the harness only. Do not quote "
                     "these figures as measurements of Torus or of any "
                     "workflow.")
        lines.append("")
    if result["source"]:
        lines.append(f"Source: `{result['source']}`  ")
    lines.append(f"Rows loaded: {result['rows_loaded']}  ")
    lines.append(f"Matched pairs: {result['matched_pairs']}")
    lines.append("")

    head = result["headline"]
    lines.append("## Headline")
    lines.append("")
    lines.append(
        "- Output per engineer-hour (accepted tasks / total hours): "
        f"baseline {_fmt(head['baseline_accepted_per_engineer_hour'], 4)}, "
        f"torus {_fmt(head['torus_accepted_per_engineer_hour'], 4)}")
    lines.append(
        "- **Paired output-per-engineer-hour ratio (torus / baseline): "
        f"{_fmt(head['output_per_engineer_hour_ratio_torus_vs_baseline'], 2)}x**")
    lines.append("")

    lines.append("## By workflow (matched pairs only)")
    lines.append("")
    lines.append("| Metric | Baseline | Torus |")
    lines.append("|---|---|---|")
    base = result["workflows"]["baseline"]
    torus = result["workflows"]["torus"]
    rows = [
        ("Tasks", base["tasks"], torus["tasks"]),
        ("Accepted", base["accepted"], torus["accepted"]),
        ("Acceptance rate", _pct(base["acceptance_rate"]),
         _pct(torus["acceptance_rate"])),
        ("Total engineer-hours", _fmt(base["total_hours"], 1),
         _fmt(torus["total_hours"], 1)),
        ("Accepted tasks / engineer-hour",
         _fmt(base["accepted_per_engineer_hour"], 4),
         _fmt(torus["accepted_per_engineer_hour"], 4)),
        ("Comments per task", _fmt(base["comments_per_task"], 1),
         _fmt(torus["comments_per_task"], 1)),
        ("Comments per engineer-hour", _fmt(base["comments_per_hour"], 2),
         _fmt(torus["comments_per_hour"], 2)),
    ]
    for label, b, t in rows:
        lines.append(f"| {label} | {b} | {t} |")
    lines.append("")

    lines.append("### Hours by phase (mean / median)")
    lines.append("")
    lines.append("| Phase | Baseline mean | Baseline median | "
                 "Torus mean | Torus median |")
    lines.append("|---|---|---|---|---|")
    for phase in ("drafting_hours", "review_hours", "correction_hours", "total"):
        b = base["hours"][phase]
        t = torus["hours"][phase]
        lines.append(
            f"| {phase} | {_fmt(b['mean'], 2)} | {_fmt(b['median'], 2)} | "
            f"{_fmt(t['mean'], 2)} | {_fmt(t['median'], 2)} |")
    lines.append("")

    paired = result["paired_total_hours"]
    sign = paired["sign_test"]
    wil = paired["wilcoxon_signed_rank"]
    lines.append("## Paired comparison (total hours per matched pair)")
    lines.append("")
    lines.append(f"- Pairs: {sign['pairs']} "
                 f"(torus faster {sign['torus_faster']}, "
                 f"baseline faster {sign['baseline_faster']}, "
                 f"ties {sign['ties']})")
    lines.append(f"- Median hours saved per pair (baseline - torus): "
                 f"{_fmt(sign['median_hours_saved'], 2)}")
    lines.append(f"- Mean hours saved per pair: "
                 f"{_fmt(sign['mean_hours_saved'], 2)}")
    p = sign["p_value_two_sided"]
    lines.append(f"- Sign test (exact, two-sided): "
                 f"p = {'n/a' if p is None else format(p, '.4g')}")
    lines.append(f"- Wilcoxon signed-rank: W+ = {_fmt(wil['w_plus'], 1)}, "
                 f"W- = {_fmt(wil['w_minus'], 1)} "
                 f"(n = {wil['n_nonzero']} nonzero pairs; descriptive only)")
    lines.append("")

    lines.append("## By discipline")
    lines.append("")
    lines.append("| Discipline | Pairs | Output/hour ratio | "
                 "Baseline median total h | Torus median total h | "
                 "Baseline accept | Torus accept |")
    lines.append("|---|---|---|---|---|---|---|")
    for discipline, sub in result["by_discipline"].items():
        lines.append(
            f"| {discipline} | {sub['pairs']} | "
            f"{_fmt(sub['output_per_hour_ratio'], 2)}x | "
            f"{_fmt(sub['baseline']['hours']['total']['median'], 2)} | "
            f"{_fmt(sub['torus']['hours']['total']['median'], 2)} | "
            f"{_pct(sub['baseline']['acceptance_rate'])} | "
            f"{_pct(sub['torus']['acceptance_rate'])} |")
    lines.append("")

    lines.append("## Data-quality warnings")
    lines.append("")
    warnings = result["data_quality_warnings"]
    if warnings:
        for warning in warnings:
            lines.append(f"- {warning}")
    else:
        lines.append("- None.")
    lines.append("")
    lines.append("## Method note")
    lines.append("")
    lines.append(
        "Matched-work procedure: the same task is done under both workflows "
        "and timed by phase (drafting, review, correction), with acceptance "
        "and review-comment counts recorded. Output per engineer-hour is "
        "accepted tasks divided by total engineer-hours over matched pairs; "
        "the headline ratio divides the torus rate by the baseline rate. "
        "Unpaired tasks are excluded from paired stats and flagged above. "
        "Acceptance mismatches within a pair are flagged because they break "
        "the apples-to-apples comparison for that pair.")
    lines.append("")
    return "\n".join(lines)
