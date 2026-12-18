import unittest
from pathlib import Path
from report import read_exports, reconcile
from replay_impact import impact


class RepeatImpactTests(unittest.TestCase):
    def setUp(self):
        self.rows = read_exports([Path('examples/export-01.csv'), Path('examples/export-02.csv')])

    def test_separate_currencies_and_exclude_held_rows(self):
        self.assertEqual(list(impact(*reconcile(self.rows))), [
            ('EUR', 0, '0.00', '0.00', '45.00', '45.00', '0.00'),
            ('USD', 1, '25.50', '0.00', '256.00', '230.50', '25.50')])

    def test_refund_reverses_difference(self):
        refund = next(r for r in self.rows if r['kind'] == 'refund' and r['currency'] == 'USD')
        self.assertEqual(list(impact(*reconcile([refund, dict(refund, source=3)]))),
                         [('USD', 1, '0.00', '10.00', '-20.00', '-10.00', '-10.00')])

    def test_multiple_replays(self):
        row = self.rows[0]
        self.assertEqual(list(impact(*reconcile([row] * 3)))[0][-1], '200.00')
