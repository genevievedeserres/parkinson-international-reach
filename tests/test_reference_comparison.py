"""Regression checks for the reported cross-platform influence-row mismatch.

Run from the repository root: python -m unittest discover -s tests -v
Only the Python standard library is required for these checker tests.
"""
from copy import deepcopy
import csv
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('research_reproduce', ROOT / 'reproduce.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
INFLUENCE = Path('24_logistic_regression/leave_one_sponsor_out.csv')


class ReferenceComparisonTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.reference = ROOT / 'reference_outputs' / INFLUENCE
        self.fields, self.rows = runner.table(self.reference)
        self.rebuilt = Path(self.temp.name) / 'rebuilt.csv'

    def write(self, rows, fields=None):
        with self.rebuilt.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields or self.fields, delimiter=';')
            writer.writeheader()
            writer.writerows(rows)

    def compare(self, relative=INFLUENCE):
        return runner.compare_reference_csv(self.reference, self.rebuilt, relative)

    def test_reversed_order_and_roundoff_pass(self):
        rows = deepcopy(self.rows[::-1])
        for row in rows:
            for field in ['reach_odds_ratio_without_sponsor', 'change_in_reach_log_odds',
                          'absolute_change_in_reach_log_odds']:
                row[field] = repr(float(row[field]) + 1e-15)
        self.write(rows)
        report, cells = self.compare()
        self.assertEqual(report['row_matching'], 'omitted_sponsor_id')
        self.assertEqual(report['rows'], 82)
        self.assertEqual(cells, 82 * len(self.fields))

    def test_changed_estimate_fails(self):
        rows = deepcopy(self.rows[::-1])
        rows[0]['reach_odds_ratio_without_sponsor'] = '9.0'
        self.write(rows)
        with self.assertRaisesRegex(RuntimeError, 'reach_odds_ratio_without_sponsor'):
            self.compare()

    def test_changed_sponsor_name_fails(self):
        rows = deepcopy(self.rows[::-1])
        rows[0]['omitted_sponsor_name'] = 'Incorrect sponsor'
        self.write(rows)
        with self.assertRaisesRegex(RuntimeError, 'omitted_sponsor_name'):
            self.compare()

    def test_duplicate_sponsor_fails(self):
        rows = deepcopy(self.rows)
        rows[1]['omitted_sponsor_id'] = rows[0]['omitted_sponsor_id']
        self.write(rows)
        with self.assertRaisesRegex(RuntimeError, 'duplicate'):
            self.compare()

    def test_missing_and_unexpected_sponsor_fail(self):
        rows = deepcopy(self.rows)
        rows[0]['omitted_sponsor_id'] = 'SP_unexpected'
        self.write(rows)
        with self.assertRaisesRegex(RuntimeError, 'missing.*unexpected'):
            self.compare()

    def test_missing_row_fails(self):
        self.write(self.rows[:-1])
        with self.assertRaisesRegex(RuntimeError, 'structure differs'):
            self.compare()

    def test_empty_id_fails(self):
        rows = deepcopy(self.rows)
        rows[0]['omitted_sponsor_id'] = ''
        self.write(rows)
        with self.assertRaisesRegex(RuntimeError, 'Empty or duplicate'):
            self.compare()

    def test_other_files_keep_positional_checks(self):
        self.write(self.rows[::-1])
        with self.assertRaisesRegex(RuntimeError, 'row 1'):
            self.compare(Path('other/unchanged_policy.csv'))


if __name__ == '__main__':
    unittest.main()
