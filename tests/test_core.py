# SPDX-License-Identifier: GPL-3.0-only
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from lembra.core import Birthday, upcoming
from lembra.ical import export_calendar
from lembra.locking import profile_lock
from lembra.reminders import deliver
from lembra.store import Store


class DomainTests(unittest.TestCase):
    def test_date_validation(self):
        for day, month in [(31, 4), (0, 1), (1, 13)]:
            with self.assertRaises(ValueError):
                Birthday.new("Ana", day, month)
        with self.assertRaises(ValueError):
            Birthday.new("  ", 1, 1)

    def test_next_year(self):
        person = Birthday.new("Ana", 1, 1)
        self.assertEqual(person.next_date(date(2026, 12, 31)), date(2027, 1, 1))
        self.assertEqual(person.next_date(date(2027, 1, 1)), date(2027, 1, 1))

    def test_leap_day_policy(self):
        person = Birthday.new("Bia", 29, 2)
        self.assertEqual(person.occurrence(2027), date(2027, 2, 28))
        self.assertEqual(person.occurrence(2028), date(2028, 2, 29))
        self.assertIn("BYMONTHDAY=-1", person.recurrence())

    def test_ics_crlf_folding_escape_and_stable_uid(self):
        person = Birthday.new("José, Silva; " + "á" * 100, 31, 12)
        text = export_calendar([person])
        self.assertIn("José\\, Silva\\;", text)
        self.assertIn("DTEND;VALUE=DATE:20010101", text)
        self.assertIn(f"UID:{person.id}@lembra.local", text)
        self.assertTrue(all(len(line.encode()) <= 75 for line in text.split("\r\n")))
        self.assertNotIn("\n", text.replace("\r\n", ""))

    def test_today_and_order(self):
        people = [Birthday.new("B", 2, 1), Birthday.new("A", 1, 1)]
        self.assertEqual(len(upcoming(people, date(2027, 1, 1), 0)), 1)
        self.assertEqual(upcoming(people, date(2027, 1, 1))[0][0].name, "A")


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "test.sqlite3")
        self.person = Birthday.new("Ana", 9, 12)
        self.store.save(self.person)

    def tearDown(self):
        self.temp.cleanup()

    def test_update_delete_restore(self):
        edited = Birthday(self.person.id, "Ana Maria", 10, 12)
        self.store.save(edited)
        self.assertEqual(self.store.all()[0].revision, 1)
        self.store.delete(self.person.id)
        self.assertEqual(self.store.all(), [])
        self.assertTrue(self.store.all(True)[0].deleted)
        self.store.save(edited)
        self.assertEqual(self.store.all()[0].revision, 3)

    def test_backup_and_invalid_restore_does_not_partially_import(self):
        path = Path(self.temp.name) / "backup.json"
        self.store.backup(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertNotIn("settings", data)
        data["birthdays"].append({"id": "bad"})
        path.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaises(TypeError):
            self.store.restore(path)
        self.assertEqual(len(self.store.all()), 1)

    def test_notification_deduplication_and_retry(self):
        seen = []
        def callback(p, d):
            seen.append(p.name)
        deliver(self.store, callback, today=date(2026, 12, 9))
        deliver(self.store, callback, today=date(2026, 12, 9))
        self.assertEqual(seen, ["Ana"])
        def fail(p, d):
            raise OSError("offline")
        with self.assertRaises(OSError):
            deliver(self.store, fail, "hook", date(2026, 12, 9))
        self.assertEqual(deliver(self.store, callback, "hook", date(2026, 12, 9)), 1)

    def test_sync_lock_prevents_concurrent_writes_and_releases(self):
        with profile_lock(self.store.path):
            with self.assertRaises(RuntimeError):
                with profile_lock(self.store.path):
                    self.fail("Segundo sincronizador não deveria adquirir o lock")
        with profile_lock(self.store.path):
            pass


if __name__ == "__main__":
    unittest.main()

