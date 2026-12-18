"""Reproduce the dashboard's fictional five-file capacity example."""
import csv
import tempfile
import unittest
from pathlib import Path

from report import FIELDS, read_exports, reconcile
from replay_impact import generate


class CapacityTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)

    def test_full_delivery_and_overflow(self):
        files = []
        for i in range(5):
            path = self.folder / f"file-{i}.csv"
            files.append(path)
            with path.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow([*FIELDS, *(f"field_{j}" for j in range(24))])
                for j in range(10000):
                    n = (i * 10000 + j) % 49000
                    last = [f"TX-{n}", "2026-02-01" if n % 2 else "2026-01-01",
                            "North" if n % 3 else "South", "USD", "sale", "10.00"] + ["x"] * 24
                    w.writerow(last)
        out = self.folder / "result"
        generate(files, out)
        def read(name):
            with (out / name).open(encoding="utf-8", newline="") as f:
                return list(csv.DictReader(f))
        audit = read("audit.csv")
        self.assertEqual(len(audit), 50000)
        self.assertEqual(sum(r['status'] == 'accepted' for r in audit), 49000)
        self.assertEqual(sum(r['status'] == 'duplicate' for r in audit), 1000)
        self.assertEqual([r["net"] for r in read("monthly.csv")], ["245000.00"] * 2)
        impact = read("repeat-impact.csv")[0]
        self.assertEqual(impact["net_counted_once"], "490000.00")
        self.assertEqual(impact["net_difference"], "10000.00")
        with files[-1].open("a", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(last)
        with self.assertRaisesRegex(ValueError, "50,000"):
            read_exports(files)
        with self.assertRaisesRegex(ValueError, "1 to 5"):
            read_exports(files + files[:1])

    def test_extra_fields_decide_conflicts(self):
        path = self.folder / "a.csv"
        path.write_text("note," + ",".join(FIELDS) + "\n" +
                        "a,T1,2026-01-01,X,USD,sale,2.00\nb,T1,2026-01-01,X,USD,sale,2.00\n")
        daily, audit = reconcile(read_exports([path]))
        self.assertEqual(daily, [])
        self.assertEqual([r['reason'] for r in audit], ['ID_CONFLICT'] * 2)
        other = self.folder / "b.csv"
        other.write_text(",".join(FIELDS) + "\n")
        with self.assertRaisesRegex(ValueError, "same headers"):
            read_exports([path, other])
        for headers in [(*FIELDS, "date"), (*FIELDS, *range(25))]:
            other.write_text(",".join(map(str, headers)) + "\n")
            with self.assertRaisesRegex(ValueError, "unique headers"):
                read_exports([other])

    def test_one_file_with_large_totals(self):
        path = self.folder / "one.csv"
        with path.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(FIELDS)
            w.writerows((i, "2026-01-01", "X", "USD", "sale", "9999999999.99") for i in range(50000))
        self.assertEqual(reconcile(read_exports([path]))[0][0]["net"], 49999999999950000)
