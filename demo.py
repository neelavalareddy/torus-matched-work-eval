#!/usr/bin/env python3
"""Demo: generate the SYNTHETIC matched-task dataset and write sample reports.

    python3 demo.py              # synthetic demo -> data/ + reports/
    python3 demo.py my_tasks.csv # evaluate your own CSV instead

The synthetic numbers are fabricated by a seeded RNG to exercise the
harness. They are not measurements of Torus or of any real workflow.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from torus_eval.data import generate_synthetic_rows, load_csv, rows_to_csv_text
from torus_eval.metrics import evaluate
from torus_eval.report import render_markdown

ROOT = os.path.dirname(os.path.abspath(__file__))


def write_reports(result, stem):
    reports_dir = os.path.join(ROOT, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    md_path = os.path.join(reports_dir, stem + ".md")
    json_path = os.path.join(reports_dir, stem + ".json")
    with open(md_path, "w", encoding="utf-8") as handle:
        handle.write(render_markdown(result))
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    return md_path, json_path


def main(argv):
    if len(argv) > 1:
        rows, warnings = load_csv(argv[1])
        result = evaluate(rows, warnings, synthetic=False, source=argv[1])
        md_path, json_path = write_reports(result, "report")
    else:
        rows = generate_synthetic_rows(n_pairs=40, seed=7)
        data_dir = os.path.join(ROOT, "data")
        os.makedirs(data_dir, exist_ok=True)
        csv_path = os.path.join(data_dir, "tasks.SYNTHETIC.csv")
        with open(csv_path, "w", encoding="utf-8") as handle:
            handle.write(rows_to_csv_text(rows))
        result = evaluate(rows, synthetic=True,
                          source="data/tasks.SYNTHETIC.csv (seed=7)")
        md_path, json_path = write_reports(result, "sample-report")
        print(f"wrote synthetic dataset: {csv_path}")

    head = result["headline"]
    base = result["workflows"]["baseline"]
    torus = result["workflows"]["torus"]
    sign = result["paired_total_hours"]["sign_test"]
    print(f"matched pairs: {result['matched_pairs']}")
    print("output-per-engineer-hour ratio (torus/baseline): "
          f"{head['output_per_engineer_hour_ratio_torus_vs_baseline']:.3f}x")
    print(f"acceptance rate: baseline {base['acceptance_rate']:.3f}, "
          f"torus {torus['acceptance_rate']:.3f}")
    print(f"sign test: torus faster in {sign['torus_faster']}/{sign['pairs']} "
          f"pairs, exact two-sided p = {sign['p_value_two_sided']:.4g}")
    print(f"data-quality warnings: {len(result['data_quality_warnings'])}")
    print(f"wrote {md_path}")
    print(f"wrote {json_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
