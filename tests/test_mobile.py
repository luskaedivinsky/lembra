# SPDX-License-Identifier: GPL-3.0-only
import json
import tempfile
import unittest
from pathlib import Path

from lembra.mobile import MobileAPI
from lembra.store import Store


class MobileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.api = MobileAPI(str(Path(self.temp.name) / "mobile.sqlite3"))

    def tearDown(self):
        self.temp.cleanup()

    def test_local_date_and_february_recurrence(self):
        person_id = self.api.save("", "Bia", 29, 2)
        row = json.loads(self.api.people("2027-02-28"))[0]
        self.assertEqual((row["days"], row["next_date"]), (0, "2027-02-28"))
        event = json.loads(self.api.calendar_records())[0]
        self.assertEqual(event["rrule"], "FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=-1")
        self.assertEqual(event["start_ms"], 951782400000)
        self.assertTrue(self.api.claim(person_id, "2027-02-28"))
        self.assertFalse(self.api.claim(person_id, "2027-02-28"))
        self.api.unclaim(person_id, "2027-02-28")
        self.assertTrue(self.api.claim(person_id, "2027-02-28"))

    def test_desktop_backup_round_trip_and_idempotency(self):
        self.api.save("", "José", 31, 12)
        original = self.api.backup()
        other = MobileAPI(str(Path(self.temp.name) / "other.sqlite3"))
        self.assertEqual(other.restore(original), 1)
        other.restore(original)
        self.assertEqual(len(other.store.all()), 1)
        path = Path(self.temp.name) / "backup.json"
        path.write_text(other.backup(), encoding="utf-8")
        desktop = Store(Path(self.temp.name) / "desktop.sqlite3")
        desktop.restore(path)
        self.assertEqual(desktop.all()[0].name, "José")
        self.assertIn("BEGIN:VEVENT", other.export_ics())

    def test_invalid_backup_does_not_import_valid_prefix(self):
        self.api.save("", "Original", 1, 1)
        backup = json.loads(self.api.backup())
        backup["birthdays"][0]["name"] = "Alterado"
        backup["birthdays"].append({"name": "Erro", "day": True, "month": 1})
        with self.assertRaises(ValueError):
            self.api.restore(json.dumps(backup))
        self.assertEqual(self.api.store.all()[0].name, "Original")

    def test_edit_and_delete_are_visible_to_calendar(self):
        person_id = self.api.save("", "Ana", 1, 1)
        self.api.save(person_id, "Ana Maria", 2, 1)
        self.assertEqual(len(json.loads(self.api.people("2027-01-01"))), 1)
        self.api.delete(person_id)
        self.assertEqual(json.loads(self.api.people("2027-01-01")), [])
        self.assertTrue(json.loads(self.api.calendar_records())[0]["deleted"])
