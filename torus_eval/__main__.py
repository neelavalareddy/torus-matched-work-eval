"""CLI: python3 -m torus_eval [input.csv] [--out DIR] [--synthetic]

With no input CSV (or with --synthetic) it evaluates the seeded SYNTHETIC
dataset. With a CSV path it evaluates your own matched-task data.
"""

import argparse
import json
import os
import sys

from .data import generate_synthetic_rows, load_csv
from .metrics import evaluate
from .report import render_markdown


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Matched-work evaluation: baseline vs torus.")
    parser.add_argument("input", nargs="?", default=None,
                        help="CSV of matched tasks (omit for synthetic demo)")
    parser.add_argument("--out", default="reports",
                        help="directory for report.md / report.json")
    parser.add_argument("--seed", type=int, default=7,
                        help="seed for the synthetic generator")
    parser.add_argument("--pairs", type=int, default=40,
                        help="number of synthetic matched pairs")
    args = parser.parse_args(argv)

    if args.input:
        rows, warnings = load_csv(args.input)
        result = evaluate(rows, warnings, synthetic=False, source=args.input)
        stem = "report"
    else:
        rows = generate_synthetic_rows(n_pairs=args.pairs, seed=args.seed)
        result = evaluate(rows, synthetic=True,
                          source=f"synthetic generator (seed={args.seed}, "
                                 f"pairs={args.pairs})")
        stem = "sample-report"

    os.makedirs(args.out, exist_ok=True)
    md_path = os.path.join(args.out, stem + ".md")
    json_path = os.path.join(args.out, stem + ".json")
    with open(md_path, "w", encoding="utf-8") as handle:
        handle.write(render_markdown(result))
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")

    head = result["headline"]
    sign = result["paired_total_hours"]["sign_test"]
    print(f"matched pairs: {result['matched_pairs']}")
    print("output-per-engineer-hour ratio (torus/baseline): "
          f"{head['output_per_engineer_hour_ratio_torus_vs_baseline']}")
    print(f"sign test: torus faster {sign['torus_faster']}/"
          f"{sign['pairs']}, p={sign['p_value_two_sided']}")
    print(f"wrote {md_path} and {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
