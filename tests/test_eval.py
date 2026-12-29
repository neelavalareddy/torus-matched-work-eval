import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from torus_eval.data import (generate_synthetic_rows, parse_bool,
                             parse_csv_text, rows_to_csv_text)
from torus_eval.metrics import evaluate, sign_test, wilcoxon_signed_rank
from torus_eval.report import render_markdown


def row(task, workflow, draft, review, correct, comments=5, accepted=True,
        discipline="electrical"):
    return {
        "task_id": task, "discipline": discipline, "workflow": workflow,
        "drafting_hours": draft, "review_hours": review,
        "correction_hours": correct, "comments": comments,
        "accepted": accepted,
    }


class TestSyntheticGenerator(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(generate_synthetic_rows(10, seed=3),
                         generate_synthetic_rows(10, seed=3))

    def test_shape_and_pairing(self):
        rows = generate_synthetic_rows(40, seed=7)
        self.assertEqual(len(rows), 80)
        result = evaluate(rows, synthetic=True)
        self.assertEqual(result["matched_pairs"], 40)
        disciplines = set(result["by_discipline"])
        self.assertEqual(disciplines, {"electrical", "process", "mechanical"})

    def test_csv_roundtrip(self):
        rows = generate_synthetic_rows(5, seed=1)
        parsed, warnings = parse_csv_text(rows_to_csv_text(rows))
        self.assertEqual(warnings, [])
        self.assertEqual(len(parsed), len(rows))
        for original, loaded in zip(rows, parsed):
            self.assertEqual(original["task_id"], loaded["task_id"])
            self.assertEqual(original["accepted"], loaded["accepted"])
            self.assertAlmostEqual(original["drafting_hours"],
                                   loaded["drafting_hours"], places=2)


class TestMetrics(unittest.TestCase):
    def test_headline_ratio_known_fixture(self):
        # Baseline: 2 accepted in 20h -> 0.1/h. Torus: 2 accepted in 5h -> 0.4/h.
        rows = [
            row("A", "baseline", 8, 1, 1), row("A", "torus", 1, 1, 0.5),
            row("B", "baseline", 8, 1, 1), row("B", "torus", 1, 1, 0.5),
        ]
        result = evaluate(rows)
        self.assertAlmostEqual(
            result["headline"]["output_per_engineer_hour_ratio_torus_vs_baseline"],
            4.0)
        self.assertEqual(result["workflows"]["baseline"]["acceptance_rate"], 1.0)
        self.assertEqual(result["workflows"]["torus"]["hours"]["total"]["median"],
                         2.5)

    def test_unpaired_and_mismatch_warnings(self):
        rows = [
            row("A", "baseline", 8, 1, 1, accepted=True),
            row("A", "torus", 1, 1, 0.5, accepted=False),
            row("B", "baseline", 8, 1, 1),  # unpaired
        ]
        result = evaluate(rows)
        self.assertEqual(result["matched_pairs"], 1)
        text = "\n".join(result["data_quality_warnings"])
        self.assertIn("acceptance mismatch", text)
        self.assertIn("unpaired", text)

    def test_zero_and_negative_hour_warnings(self):
        rows = [
            row("A", "baseline", 0, 1, 1),
            row("A", "torus", 1, -2, 0.5),
        ]
        text = "\n".join(evaluate(rows)["data_quality_warnings"])
        self.assertIn("zero drafting_hours", text)
        self.assertIn("negative review_hours", text)

    def test_duplicate_row_warning(self):
        rows = [row("A", "baseline", 8, 1, 1), row("A", "baseline", 9, 1, 1),
                row("A", "torus", 1, 1, 0.5)]
        result = evaluate(rows)
        self.assertIn("duplicate", "\n".join(result["data_quality_warnings"]))
        # First baseline row is kept.
        self.assertEqual(
            result["workflows"]["baseline"]["hours"]["drafting_hours"]["mean"], 8)


class TestSignTest(unittest.TestCase):
    def test_all_wins_exact_p(self):
        # 10 wins, 0 losses: p = 2 / 2^10.
        result = sign_test([1.0] * 10)
        self.assertEqual(result["torus_faster"], 10)
        self.assertAlmostEqual(result["p_value_two_sided"], 2 / 1024)

    def test_even_split_p_is_one(self):
        result = sign_test([1.0, -1.0, 2.0, -2.0])
        self.assertAlmostEqual(result["p_value_two_sided"], 1.0)

    def test_ties_dropped(self):
        result = sign_test([0.0, 0.0, 5.0])
        self.assertEqual(result["ties"], 2)
        self.assertAlmostEqual(result["p_value_two_sided"], 1.0)

    def test_no_pairs(self):
        self.assertIsNone(sign_test([])["p_value_two_sided"])


class TestWilcoxon(unittest.TestCase):
    def test_known_ranks(self):
        # |d| = 1,2,3 -> ranks 1,2,3; positives are 3 and 1.
        result = wilcoxon_signed_rank([3.0, -2.0, 1.0])
        self.assertEqual(result["w_plus"], 4.0)
        self.assertEqual(result["w_minus"], 2.0)

    def test_tied_magnitudes_average_ranks(self):
        result = wilcoxon_signed_rank([2.0, -2.0])
        self.assertEqual(result["w_plus"], 1.5)
        self.assertEqual(result["w_minus"], 1.5)


class TestParsing(unittest.TestCase):
    def test_parse_bool_variants(self):
        self.assertTrue(parse_bool("true"))
        self.assertTrue(parse_bool("YES"))
        self.assertFalse(parse_bool("0"))
        self.assertIsNone(parse_bool("maybe"))

    def test_bad_rows_warn_not_crash(self):
        text = (
            "task_id,discipline,workflow,drafting_hours,review_hours,"
            "correction_hours,comments,accepted\n"
            "A,electrical,baseline,8,1,1,5,true\n"
            "A,electrical,torus,oops,1,0.5,3,perhaps\n"
            "B,electrical,sideways,8,1,1,5,true\n"
        )
        rows, warnings = parse_csv_text(text)
        self.assertEqual(len(rows), 2)
        joined = "\n".join(warnings)
        self.assertIn("not a number", joined)
        self.assertIn("unknown workflow", joined)


class TestReport(unittest.TestCase):
    def test_synthetic_banner_present(self):
        result = evaluate(generate_synthetic_rows(6, seed=2), synthetic=True)
        self.assertIn("SYNTHETIC DATA", render_markdown(result))

    def test_no_banner_for_real_data(self):
        rows = [row("A", "baseline", 8, 1, 1), row("A", "torus", 1, 1, 0.5)]
        self.assertNotIn("SYNTHETIC DATA", render_markdown(evaluate(rows)))


if __name__ == "__main__":
    unittest.main()
