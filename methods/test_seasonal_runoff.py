import unittest
import numpy as np
from seasonal_runoff import circular_dry_season


class DrySeasonTests(unittest.TestCase):
    def test_december_january_february(self):
        months = np.full(12, 10.0)
        months[[11, 0, 1]] = 1
        self.assertEqual(float(circular_dry_season(months)), 1)

    def test_missing_month_is_not_filled(self):
        months = np.ones(12)
        months[4] = np.nan
        self.assertTrue(np.isnan(circular_dry_season(months)))

    def test_each_cell_has_its_own_season(self):
        months = np.full((12, 2), 10.0)
        months[[11, 0, 1], 0] = 1
        months[[5, 6, 7], 1] = 2
        np.testing.assert_equal(circular_dry_season(months), [1, 2])

    def test_reject_incomplete_calendar(self):
        with self.assertRaises(ValueError):
            circular_dry_season(np.ones(11))


if __name__ == '__main__':
    unittest.main()
