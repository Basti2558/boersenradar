import json
import unittest
from datetime import datetime, timezone
from unittest.mock import patch
import pandas as pd
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scan import compute_change, extract_quotes, prepare_alerts, purge_old_state, telegram_message


class MonitorTests(unittest.TestCase):
    def test_change(self):
        self.assertEqual(compute_change(80, 100), -20.0)
        self.assertEqual(compute_change(110, 100), 10.0)
        self.assertIsNone(compute_change(50, 0))
        self.assertIsNone(compute_change("nan", 100))

    def test_missing_and_stale(self):
        dates = pd.to_datetime(["2026-11-26", "2026-11-27"])
        data = pd.concat({"DEZ.DE":pd.DataFrame({"Close": [10, 8], "Open":[10,9]},index=dates)},axis=1)
        entry = [{"symbol":"DEZ.DE","name":"Deutz","market":"DE"}]
        rows, errors = extract_quotes(data, entry, datetime(2026,11,30,tzinfo=timezone.utc), 4)
        self.assertEqual(errors, [])
        self.assertEqual(rows[0]["change_percent"], -20.0)
        self.assertFalse(rows[0]["stale"])
        self.assertEqual(len(prepare_alerts(rows, {"sent":{}}, -15, 1)), 1)
        rows[0]["stale"] = True
        self.assertEqual(prepare_alerts(rows, {"sent":{}}, -15, 1), [])

    def test_once_per_session(self):
        row = {"symbol":"NVDA","name":"Nvidia","market":"US","currency":"USD","price":100,
               "change_percent":-18,"session_date":"2026-11-30","stale":False,
               "url":"https://finance.yahoo.com/quote/NVDA"}
        self.assertEqual(len(prepare_alerts([row], {"sent":{}}, -15, 1)), 1)
        self.assertEqual(len(prepare_alerts([row], {"sent":{"NVDA|2026-11-30":"test"}}, -15, 1)), 0)
        self.assertIn("Kein", "Keine bestätigte Kaufchance")
        self.assertIn("NVDA", telegram_message(row,-15))

    def test_cleanup(self):
        state = {"sent":{"AAA|2026-10-01":"old", "AAA|2026-11-30":"new"}, "recent_alerts":[]}
        data = purge_old_state(state, datetime(2026,11,30,tzinfo=timezone.utc))
        self.assertEqual(len(data["sent"]), 1)

if __name__ == '__main__':
    unittest.main()
