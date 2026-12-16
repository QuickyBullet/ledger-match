import csv
import subprocess
import sys
import tempfile
import unittest
from itertools import permutations
from pathlib import Path

from ledger_match import Row, export, money, read_rows, reconcile
from report import render


class MatchingTests(unittest.TestCase):
    def setUp(self):
        self.invoices = [Row("A", "EUR", 901), Row("B", "EUR", 901)]

    def test_reordering_does_not_give_first_claim_priority(self):
        payments = [Row("p1", "EUR", 901, "A"), Row("p2", "EUR", 901, "A"),
                    Row("p3", "EUR", 901), Row("p4", "EUR", 901, "B")]
        expected = reconcile(self.invoices, payments)
        for order in permutations(payments):
            self.assertEqual(expected, reconcile(self.invoices[::-1], order))
        self.assertEqual([d.status for d in expected], ["Review", "Review", "Unmatched", "Matched"])

    def test_ambiguous_and_unique_amounts_both_require_review(self):
        p = [Row("p", "EUR", 901)]
        for n in (1, 2):
            decision, = reconcile(self.invoices[:n], p)
            self.assertEqual((decision.status, len(decision.candidates)), ("Review", n))

    def test_explicit_conflict_never_falls_back_to_amount(self):
        for payment, reason in [
            (Row("p", "EUR", 901, "Z"), "Unknown reference"),
            (Row("p", "EUR", 902, "A"), "Amount conflict"),
            (Row("p", "USD", 901, "A"), "Currency conflict"),
        ]:
            decision, = reconcile(self.invoices, [payment])
            self.assertEqual(decision.reason, reason)
            self.assertNotEqual(decision.status, "Matched")

    def test_reference_reserves_invoice_even_on_conflict(self):
        p = [Row("p1", "EUR", 999, "A"), Row("p2", "EUR", 901)]
        self.assertEqual(reconcile(self.invoices, p)[1].candidates, ("B",))

    def test_separate_currency_totals(self):
        page = render(reconcile([], [Row("X", "USD", 120), Row("Y", "EUR", 230)]), 0)
        self.assertIn("USD 1.20", page)
        self.assertIn("EUR 2.30", page)
        self.assertNotIn("3.50", page)

    def test_output_escapes_text(self):
        page = render(reconcile([], [Row("<br>", "EUR", 11)]), 0)
        self.assertIn("&lt;br&gt;", page)

    def test_exact_cents(self):
        self.assertEqual(money(1), "0.01")
        self.assertEqual(money(99999999999999), "999999999999.99")


class FileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "in.csv"

    def test_bad_rows_fail_closed(self):
        for invalid in ["A,EUR,-4.00", "A,EUR,0.00", "A,EUR,1.015", "A,EUR,NaN",
                        "A,JPY,5.00", "A,EUR,1.01,extra", "=SUM(A),EUR,1.00",
                        "A,EUR,1.00\nA,USD,2.00", ",EUR,1.00"]:
            with self.subTest(row=invalid), self.assertRaises(ValueError):
                self.source.write_text("invoice_id,currency,amount\n" + invalid, encoding="utf-8")
                read_rows(self.source, "invoice")

    def test_utf8_bom_and_crlf(self):
        self.source.write_bytes(b"\xef\xbb\xbfinvoice_id,currency,amount\r\nA,BRL,0.10\r\n")
        self.assertEqual(read_rows(self.source, "invoice"), [Row("A", "BRL", 10)])

    def test_inputs_are_never_overwritten(self):
        p = self.root / "decisions.csv"
        p.write_text("keep")
        run = subprocess.run([sys.executable, "ledger_match.py", "--payments", str(p),
                              "--out", str(self.root)], capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(p.read_text(), "keep")

    def test_sample_control_totals_and_open_invoices(self):
        invoices = read_rows("examples/invoices.csv", "invoice")
        payments = read_rows("examples/payments.csv", "payment")
        results = reconcile(invoices, payments)
        self.assertEqual(len(results), len(payments))
        self.assertEqual(sum(p.cents for p in payments), 326549)
        matched = [d for d in results if d.status == "Matched"]
        self.assertEqual(sum(d.payment.cents for d in matched), 157999)
        self.assertEqual(len({d.candidates for d in matched}), 3)
        export(invoices, results, self.root)
        with (self.root / "open_invoices.csv").open() as f:
            self.assertEqual({r["invoice_id"] for r in csv.DictReader(f)},
                             {"INV-102", "INV-103", "INV-104", "INV-106", "INV-108"})
        for name in ["decisions.csv", "open_invoices.csv"]:
            self.assertEqual((self.root / name).read_text(), (Path("examples") / name).read_text())


if __name__ == "__main__":
    unittest.main()
