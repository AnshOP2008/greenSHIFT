from datetime import date,timedelta
import unittest
import server


class RainfallContext(unittest.TestCase):
    def test_missing_and_duplicate_days_prevent_seven_day_total(self):
        today=date(2026,11,14)
        days=[(today+timedelta(days=i)).isoformat() for i in range(7)]
        for times,values in [(days[:6],[1]*6),(days+[days[0]],[1]*8)]:
            result=server.rainfall_context({'time':times,'precipitation_sum':values},today)
            self.assertIsNone(result['next_7_days_rainfall_mm'])
            self.assertFalse(result['forecast_rainfall_complete'])

    def test_invalid_values_are_not_rainfall_or_dry_days(self):
        today=date(2026,11,14)
        result=server.rainfall_context({'time':[(today-timedelta(days=i)).isoformat() for i in range(1,6)],'precipitation_sum':[True,-1,float('nan'),None,2]},today)
        self.assertEqual(result['past_rainfall_days'],1)
        self.assertEqual(result['past_rainfall_mm'],2)
        self.assertEqual(result['recent_dry_days'],0)


    def test_malformed_daily_arrays_remain_unavailable(self):
        for daily in (None,{}, {'time':None,'precipitation_sum':None},{'time':'2026-11-14','precipitation_sum':'4'}):
            result=server.rainfall_context(daily,date(2026,11,14))
            self.assertIsNone(result['next_7_days_rainfall_mm'])
            self.assertEqual(result['past_rainfall_days'],0)
