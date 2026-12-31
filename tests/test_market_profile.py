import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from core.data.csv_feed import Bar, DataValidationError, load_bars
from core.market_profile.profile import build_profile, profile_summary

class MarketProfileTests(unittest.TestCase):
    def setUp(self):
        tz = ZoneInfo("Asia/Kolkata")
        self.bars = [
            Bar(datetime(2026, 12, 30, 9, 15, tzinfo=tz), 100, 101, 99, 100.5, 1000),
            Bar(datetime(2026, 12, 30, 9, 16, tzinfo=tz), 100.5, 102, 100, 101.5, 2000),
            Bar(datetime(2026, 12, 30, 9, 17, tzinfo=tz), 101.5, 102, 100.5, 101, 1500),
        ]

    def test_profile_has_value_area_and_poc(self):
        result = build_profile(self.bars, tick_size=0.5)
        self.assertLessEqual(result["val"], result["poc"])
        self.assertLessEqual(result["poc"], result["vah"])
        self.assertTrue(result["volume_is_estimated"])

    def test_tpo_without_volume(self):
        bars = [Bar(b.timestamp, b.open, b.high, b.low, b.close, None) for b in self.bars]
        result = build_profile(bars, tick_size=0.5)
        self.assertEqual(result["method"], "tpo_count_only")
        self.assertIsNone(result["total_volume"])

    def test_session_initial_balance(self):
        result = profile_summary(self.bars, tick_size=0.5)
        self.assertEqual(len(result["sessions"]), 1)
        self.assertEqual(result["sessions"][0]["ib_high"], 102)

    def test_invalid_ohlc_rejected(self):
        with self.assertRaises(DataValidationError):
            Bar(self.bars[0].timestamp, 100, 99, 98, 100, 10)

if __name__ == "__main__":
    unittest.main()
