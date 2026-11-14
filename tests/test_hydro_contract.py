"""Provider contract regression fixtures, not hydrological observations."""
from datetime import date
import unittest
import hydro


class HydroContractTests(unittest.TestCase):
    def test_wrong_units_and_timezone_do_not_get_relabelled(self):
        raw = {'daily': {'time': ['2026-11-13'], 'precipitation_sum': [5]},
               'daily_units': {'precipitation_sum': 'inch'}}
        result = hydro.forecast_context({'weather': {'available': True, 'data': raw}}, date(2026, 11, 13))
        self.assertIsNone(result['horizons'][0]['rainfall_mm'])
        self.assertFalse(result['quality']['rainfall']['unit_timezone_contract_valid'])
        raw['daily_units']['precipitation_sum'] = 'mm'
        raw['utc_offset_seconds'] = 19800
        self.assertFalse(hydro.forecast_context({'weather': {'available': True, 'data': raw}}, date(2026, 11, 13))['available'])

    def test_malformed_daily_is_unavailable(self):
        self.assertEqual(hydro._daily({'daily': []}), [])
