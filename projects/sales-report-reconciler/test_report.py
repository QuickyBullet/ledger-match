import csv
import random
import tempfile
import unittest
from pathlib import Path
from collections import Counter
from report import *

BASE = Path(__file__).parent / "examples"

class ReportTests(unittest.TestCase):
    def setUp(self):
        self.rows = read_exports([BASE / "export-01.csv", BASE / "export-02.csv"])
        self.report, self.audit = reconcile(self.rows)

    def test_control_counts(self):
        self.assertEqual(Counter(x["status"] for x in self.audit), {"accepted": 7, "review": 3, "duplicate": 1})

    def test_totals_are_exact(self):
        self.assertEqual(sum(x["net"] for x in self.report if x["currency"] == "USD"), 23050)
        self.assertEqual(sum(x["net"] for x in self.report if x["currency"] == "EUR"), 4500)

    def test_conflict_rows_both_held(self):
        a = [x for x in self.audit if x["transaction_id"] == "T-106"]
        self.assertEqual([x["reason"] for x in a], ["ID_CONFLICT", "ID_CONFLICT"])

    def test_unchanged_by_input_order(self):
        shuffled = self.rows.copy()
        random.Random(4).shuffle(shuffled)
        self.assertEqual(reconcile(shuffled), (self.report, self.audit))

    def test_duplicated_export_does_not_change_money(self):
        base, _ = reconcile(self.rows)
        rerun, _ = reconcile(self.rows + [dict(x, source=5) for x in self.rows])
        self.assertEqual(base, rerun)

    def test_exact_cents_and_bad_values(self):
        self.assertEqual(to_cents("0.01"), 1)
        self.assertEqual(money(-101), "-1.01")
        for value in ("0.00", "1.333", " 1.00", "-1.00", "01.00", "nan"):
            with self.assertRaises(ValueError):
                to_cents(value)

    def test_invalid_event_held(self):
        a = [x for x in self.audit if x["transaction_id"] == "T-109"]
        self.assertEqual(a[0]["reason"], "INVALID_AMOUNT")

    def test_currency_totals_never_combined(self):
        page = render(self.report, self.audit)
        self.assertIn("USD · net", page)
        self.assertIn("EUR · net", page)
        self.assertNotIn("275.50", page)

    def test_timestamp_and_unknown_currency_rejected(self):
        for key, value in [("date", "2026-02-30"), ("currency", "XYZ"), ("kind", "unknown")]:
            r = dict(self.rows[0], **{key:value})
            self.assertEqual(reconcile([r])[1][0]["status"], "review")

    def test_audit_output_and_source_unchanged(self):
        original = (BASE / "export-01.csv").read_bytes()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"result"
            write(out, self.report, self.audit)
            with (out/"audit.csv").open(newline="") as f:
                self.assertEqual(len(list(csv.reader(f))), 12)
            self.assertTrue((out/"daily.csv").exists())
        self.assertEqual(original, (BASE/"export-01.csv").read_bytes())

    def test_formula_lookalikes_protected_and_html_escaped(self):
        self.assertEqual(fmt("=HYPERLINK(1)"), "'=HYPERLINK(1)")
        r = dict(self.rows[0], location="<unsafe>")
        report, audit = reconcile([r])
        self.assertIn("&lt;unsafe&gt;", render(report, audit))
        self.assertNotIn("<unsafe>", render(report,audit))

if __name__ == "__main__":
    unittest.main()
