"""verify_daily: a missed day must not turn into a permanent failure."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import verify_daily as vd


def checks():
    return [vd.check('index_continuity', 'idx', 'error', 'change -45.26'),
            vd.check('price_continuity', 'prices', 'error', '37/340 match'),
            vd.check('breadth', 'breadth', 'error', 'sum off')]


class SoftenAfterGap(unittest.TestCase):
    def test_gap_turns_continuity_errors_into_warnings(self):
        out = {c['id']: c for c in vd.soften_after_gap(checks(), ['2026-12-01', '2026-12-02'], '2026-11-30')}
        self.assertEqual(out['index_continuity']['status'], 'warn')
        self.assertEqual(out['price_continuity']['status'], 'warn')
        self.assertIn('2026-11-30', out['price_continuity']['detail'])
        self.assertIn('2 weekday(s)', out['price_continuity']['detail'])

    def test_other_errors_still_fail_after_a_gap(self):
        out = {c['id']: c for c in vd.soften_after_gap(checks(), ['2026-12-01'], '2026-11-30')}
        self.assertEqual(out['breadth']['status'], 'error')

    def test_consecutive_sessions_keep_errors(self):
        out = vd.soften_after_gap(checks(), [], '2026-12-17')
        self.assertTrue(all(c['status'] == 'error' for c in out))


if __name__ == '__main__':
    unittest.main()
