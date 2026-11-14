"""Scientific regression tests use synthetic fixtures, never claimed observations."""
from datetime import date, timedelta
from pathlib import Path
import sys
import unittest
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hydro


def daily(start, end, value):
    rows = []
    cursor = start
    while cursor <= end:
        rows.append({"date": cursor.isoformat(), "rainfall_mm": value(cursor) if callable(value) else value})
        cursor += timedelta(days=1)
    return rows


class HydroTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = daily(date(1991, 1, 1), date(2020, 12, 31), lambda day: day.year-1990)
        cls.end = date(2026, 11, 12)

    def setUp(self):
        hydro._BASELINE_CACHE.clear()

    def recent(self, value=15.5):
        return daily(self.end-timedelta(days=94), self.end, value)

    def test_seasonal_percentile_midpoint_and_complete_windows(self):
        data = hydro.analyze(self.recent(), self.end, self.baseline)
        for item in data["windows"]:
            self.assertTrue(item["available"])
            self.assertEqual(item["percentile"], 50)
            self.assertEqual(item["baseline_years"], 30)
            self.assertEqual(item["current_total_mm"], item["window_days"]*15.5)
            self.assertEqual(item["departure_percent"], 0)

    def test_ties_use_midrank_not_less_equal_rank(self):
        baseline = [{**row, "rainfall_mm": 1} for row in self.baseline]
        data = hydro.analyze(self.recent(1), self.end, baseline)
        self.assertEqual(data["windows"][0]["percentile"], 50)

    def test_missing_recent_day_does_not_become_zero(self):
        data = hydro.analyze(self.recent()[:-1], self.end, self.baseline)
        for item in data["windows"]:
            self.assertFalse(item["available"])
            self.assertEqual(item["missing_days"], 1)
            self.assertIsNone(item["current_total_mm"])
            self.assertIsNone(item["percentile"])

    def test_duplicate_conflict_invalidates_day(self):
        rows = self.recent()
        rows.append({"date": self.end.isoformat(), "rainfall_mm": 1000})
        data = hydro.analyze(rows, self.end, self.baseline)
        self.assertEqual(data["quality"]["recent"]["duplicate_dates"], 1)
        self.assertFalse(data["windows"][0]["available"])

    def test_nonfinite_negative_boolean_or_null_not_valid_rain(self):
        for value in [float("nan"), float("inf"), -1, True, None, "3"]:
            rows = self.recent()
            rows[-1]["rainfall_mm"] = value
            data = hydro.analyze(rows, self.end, self.baseline)
            self.assertFalse(data["windows"][0]["available"], value)
            self.assertEqual(data["quality"]["recent"]["invalid_values"], 1)

    def test_incomplete_baseline_year_excluded(self):
        baseline = [row for row in self.baseline if row["date"] != "2000-11-12"]
        data = hydro.analyze(self.recent(), self.end, baseline)
        self.assertEqual(data["windows"][0]["baseline_years"], 29)
        self.assertIn(2000, data["windows"][0]["omitted_baseline_years"])

    def test_insufficient_baseline_never_fabricates_rank(self):
        baseline = [row for row in self.baseline if row["date"][:4] < "2010"]
        data = hydro.analyze(self.recent(), self.end, baseline)
        self.assertEqual(data["windows"][0]["baseline_years"], 19)
        self.assertFalse(data["windows"][0]["available"])
        self.assertIsNone(data["windows"][0]["percentile"])

    def test_zero_baseline_does_not_divide_by_zero(self):
        baseline = [{**row, "rainfall_mm": 0} for row in self.baseline]
        data = hydro.analyze(self.recent(0), self.end, baseline)
        self.assertTrue(data["windows"][0]["available"])
        self.assertEqual(data["windows"][0]["percentile"], 50)
        self.assertIsNone(data["windows"][0]["departure_percent"])

    def test_analysis_year_and_future_excluded(self):
        data = hydro.analyze(daily(date(2010, 8, 1), date(2010, 11, 12), 10), date(2010, 11, 12), self.baseline)
        item = data["windows"][0]
        self.assertEqual(item["baseline_years"], 19)
        self.assertNotIn(2010, item["included_baseline_years"])

    def test_feb29_nonleap_baseline_policy_is_explicit(self):
        end = date(2024, 2, 29)
        rows = daily(end-timedelta(days=94), end, 10)
        data = hydro.analyze(rows, end, self.baseline)
        self.assertIn("Feb 29 maps to Feb 28", data["calendar_policy"])
        self.assertTrue(data["windows"][0]["available"])
        self.assertIn(1993, data["windows"][0]["included_baseline_years"])

    def test_forecast_uses_calendar_days_and_excludes_past_values(self):
        env = {"weather": {"available": True, "data": {"daily": {"time": ["2026-11-12", "2026-11-13", "2026-11-14", "2026-11-15"], "precipitation_sum": [999, 1, 2, 3]}}},
            "river": {"available": True, "data": {"daily": {"time": ["2026-11-12", "2026-11-13", "2026-11-14", "2026-11-15"], "river_discharge": [9999, 10, 30, 20]}}}}
        data = hydro.forecast_context(env, "2026-11-13")
        self.assertEqual([h["rainfall_mm"] for h in data["horizons"]], [1, 3, 6])
        self.assertEqual([h["river_peak_m3s"] for h in data["horizons"]], [10, 30, 30])
        self.assertIn("not exact next-24", data["basis"])

    def test_forecast_gap_preserves_unavailable_window(self):
        env = {"weather": {"available": True, "data": {"daily": {"time": ["2026-11-13", "2026-11-15"], "precipitation_sum": [1, 3]}}}, "river": {"available": False}}
        data = hydro.forecast_context(env, "2026-11-13")
        self.assertEqual(data["horizons"][0]["rainfall_mm"], 1)
        self.assertIsNone(data["horizons"][1]["rainfall_mm"])
        self.assertFalse(data["horizons"][2]["rainfall_complete"])
        self.assertIsNone(data["horizons"][0]["river_peak_m3s"])

    def test_daily_short_array_does_not_hide_missing_day(self):
        rows = hydro._daily({"daily": {"time": ["2026-11-12", "2026-11-13"], "precipitation_sum": [2]}})
        self.assertEqual(len(rows), 2)
        self.assertIsNone(rows[-1]["rainfall_mm"])

    def test_water_report_caches_baseline_and_uses_consistent_model(self):
        calls = []
        def fetch(url, timeout):
            query = parse_qs(urlparse(url).query)
            calls.append(query)
            self.assertEqual(query["models"], ["era5"])
            rows = self.baseline if query["start_date"] == ["1991-01-01"] else self.recent()
            return {"daily": {"time": [r["date"] for r in rows], "precipitation_sum": [r["rainfall_mm"] for r in rows]}}
        env = {"lat": 25.6, "lon": 85.1, "weather": {"available": False}, "river": {"available": False}}
        first = hydro.water_report(env, fetch, date(2026, 11, 13))
        hydro.water_report(env, fetch, date(2026, 11, 13))
        self.assertEqual(sum(q["start_date"] == ["1991-01-01"] for q in calls), 1)
        self.assertTrue(first["drought"]["windows"][1]["available"])

    def test_water_report_offline_returns_no_invented_statistics(self):
        def fail(url, timeout):
            raise OSError("offline fixture")
        env = {"lat": 25.6, "lon": 85.1, "weather": {"available": False}, "river": {"available": False}}
        result = hydro.water_report(env, fail, date(2026, 11, 13))
        self.assertFalse(result["forecast"]["available"])
        self.assertTrue(all(not item["available"] for item in result["drought"]["windows"]))
        self.assertEqual(len(result["drought"]["provenance"]["errors"]), 2)

    def test_delayed_reanalysis_is_explicitly_dated(self):
        delayed_end = self.end-timedelta(days=5)
        recent = daily(self.end-timedelta(days=104), delayed_end, 10)
        def fetch(url, timeout):
            rows = self.baseline if "start_date=1991-01-01" in url else recent
            return {"daily": {"time": [r["date"] for r in rows], "precipitation_sum": [r["rainfall_mm"] for r in rows]}}
        result = hydro.water_report({"lat": 25, "lon": 85}, fetch, date(2026, 11, 13))["drought"]
        self.assertEqual(result["status"], "delayed")
        self.assertEqual(result["desired_as_of"], "2026-11-12")
        self.assertEqual(result["as_of"], delayed_end.isoformat())
        self.assertEqual(result["reporting_lag_days"], 5)
        self.assertTrue(result["windows"][1]["available"])

    def test_over_ten_day_delay_does_not_issue_percentile(self):
        recent = daily(self.end-timedelta(days=104), self.end-timedelta(days=11), 10)
        def fetch(url, timeout):
            rows = self.baseline if "start_date=1991-01-01" in url else recent
            return {"daily": {"time": [r["date"] for r in rows], "precipitation_sum": [r["rainfall_mm"] for r in rows]}}
        result = hydro.water_report({"lat": 25, "lon": 85}, fetch, date(2026, 11, 13))["drought"]
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["reporting_lag_days"], 11)
        self.assertTrue(all(not row["available"] for row in result["windows"]))

    def test_lagged_window_with_internal_gap_remains_unavailable(self):
        recent = [r for r in daily(self.end-timedelta(days=104), self.end-timedelta(days=5), 10) if r["date"] != "2026-11-01"]
        def fetch(url, timeout):
            rows = self.baseline if "start_date=1991-01-01" in url else recent
            return {"daily": {"time": [r["date"] for r in rows], "precipitation_sum": [r["rainfall_mm"] for r in rows]}}
        result = hydro.water_report({"lat": 25, "lon": 85}, fetch, date(2026, 11, 13))["drought"]
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["as_of"], "2026-11-07")
        self.assertTrue(all(not row["available"] for row in result["windows"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
