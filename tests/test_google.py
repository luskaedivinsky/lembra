# SPDX-License-Identifier: GPL-3.0-only
"""Testes com transporte simulado; nunca acessam a conta Google."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from lembra.core import Birthday
from lembra.google import event_body, sync
from lembra.store import Store


class GoogleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "db")
        self.person = Birthday.new("Ana", 29, 2)
        self.store.save(self.person)
        self.store.set("google_calendar_id", "dedicated-calendar")
        self.service = Mock()
        self.events = self.service.events.return_value

    def tearDown(self):
        self.temp.cleanup()

    def test_create_stable_id_and_no_duplicate_on_second_sync(self):
        self.events.list.return_value.execute.return_value = {"items": []}
        self.assertEqual(sync(self.store, self.service)["created"], 1)
        body = self.events.insert.call_args.kwargs["body"]
        self.assertEqual(body["id"], "b" + self.person.id.replace("-", ""))
        self.events.list.return_value.execute.return_value = {"items": [body]}
        self.assertEqual(sync(self.store, self.service)["unchanged"], 1)
        self.assertEqual(self.events.insert.call_count, 1)

    def test_pagination_update_and_delete_only_owned_event(self):
        remote = {**event_body(self.person), "id": "owned"}
        self.events.list.return_value.execute.side_effect = [
            {"items": [{"id": "unrelated", "summary": "Dentista"}], "nextPageToken": "page2"},
            {"items": [remote]},
        ]
        self.store.delete(self.person.id)
        self.assertEqual(sync(self.store, self.service)["deleted"], 1)
        self.events.delete.assert_called_once_with(calendarId="dedicated-calendar", eventId="owned")

    def test_remote_change_repaired(self):
        remote = deepcopy(event_body(self.person))
        remote.update(id="owned", summary="Alterado")
        self.events.list.return_value.execute.return_value = {"items": [remote]}
        self.assertEqual(sync(self.store, self.service)["updated"], 1)
        self.assertEqual(self.events.patch.call_args.kwargs["body"]["summary"], "Aniversário de Ana")


if __name__ == "__main__":
    unittest.main()
