import tempfile
import unittest
from pathlib import Path
from core.data.csv_feed import DataValidationError, load_bars, quality_for, DataQuality


class CsvFeedTests(unittest.TestCase):
    def write_csv(self, body):
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
        handle.write(body)
        handle.close()
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        return handle.name

    def test_loads_common_columns_and_sorts_rows(self):
        path = self.write_csv(
            "Timestamp,Open,High,Low,Close,Volume\n"
            "2026-12-30T09:16:00,10,12,9,11,200\n"
            "2026-12-30T09:15:00,9,11,8,10,100\n"
        )
        bars = load_bars(path)
        self.assertEqual(len(bars), 2)
        self.assertEqual(bars[0].open, 9)
        self.assertEqual(bars[0].volume, 100)
        self.assertEqual(str(bars[0].timestamp.tzinfo), "Asia/Kolkata")

    def test_epoch_seconds_are_supported(self):
        path = self.write_csv("Epoch,Open,High,Low,Close\n1798602300,10,11,9,10\n")
        bars = load_bars(path)
        self.assertEqual(bars[0].timestamp.tzinfo.key, "UTC")
        self.assertIsNone(bars[0].volume)

    def test_duplicate_timestamps_keep_last_row(self):
        path = self.write_csv(
            "timestamp,open,high,low,close\n"
            "2026-12-30T09:15:00,10,11,9,10\n"
            "2026-12-30T09:15:00,10,12,9,11\n"
        )
        bars = load_bars(path)
        self.assertEqual(len(bars), 1)
        self.assertEqual(bars[0].close, 11)

    def test_missing_required_column_fails(self):
        path = self.write_csv("timestamp,open,high,low\n2026-12-30T09:15:00,10,11,9\n")
        with self.assertRaises(DataValidationError):
            load_bars(path)

    def test_quality_is_not_guessed_from_csv(self):
        self.assertEqual(quality_for([], source_label="unverified file"), DataQuality.UNKNOWN)
        self.assertEqual(quality_for([], source_label="simulated demo"), DataQuality.SIMULATED)


if __name__ == "__main__":
    unittest.main()
