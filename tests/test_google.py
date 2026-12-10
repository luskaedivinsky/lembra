# SPDX-License-Identifier: GPL-3.0-only
"""Testes com transporte simulado; nunca acessam a conta Google."""
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock

from googleapiclient.errors import HttpError
from httplib2 import Response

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

    def test_retry_after_insert_timeout_recovers_owned_event(self):
        self.events.list.return_value.execute.return_value = {"items": []}
        self.events.insert.return_value.execute.side_effect = HttpError(
            Response({"status": "409"}), b'{"error":{"message":"exists"}}')
        self.events.get.return_value.execute.return_value = event_body(self.person)
        sync(self.store, self.service)
        self.assertEqual(self.events.patch.call_args.kwargs["body"]["status"], "confirmed")

    def test_id_collision_never_overwrites_unowned_event(self):
        self.events.list.return_value.execute.return_value = {"items": []}
        self.events.insert.return_value.execute.side_effect = HttpError(
            Response({"status": "409"}), b'{"error":{"message":"exists"}}')
        self.events.get.return_value.execute.return_value = {"id": "unowned"}
        with self.assertRaises(RuntimeError):
            sync(self.store, self.service)
        self.events.patch.assert_not_called()

    def test_read_failure_does_not_delete_or_write_events(self):
        self.events.list.return_value.execute.side_effect = OSError("offline")
        with self.assertRaises(OSError):
            sync(self.store, self.service)
        self.events.insert.assert_not_called()
        self.events.patch.assert_not_called()
        self.events.delete.assert_not_called()


class GoogleLoginTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "db")

    def tearDown(self):
        self.temp.cleanup()

    def test_login_without_json_uses_embedded_public_client(self):
        from unittest import mock

        from lembra import google
        creds = mock.Mock(valid=True, expired=False)
        creds.to_json.return_value = "{}"
        flow = mock.Mock()
        flow.run_local_server.return_value = creds
        env = {"LEMBRA_GOOGLE_CLIENT_ID": "id.apps.googleusercontent.com",
               "LEMBRA_GOOGLE_CLIENT_SECRET": "publico"}
        with mock.patch.dict("os.environ", env), \
                mock.patch.object(google.vault, "load", return_value=None), \
                mock.patch.object(google.vault, "save"), \
                mock.patch("google_auth_oauthlib.flow.InstalledAppFlow.from_client_config",
                           return_value=flow) as from_config:
            self.assertIs(google.credentials(self.store, interactive=True), creds)
        config, scopes = from_config.call_args.args
        self.assertEqual(config["installed"]["client_id"], env["LEMBRA_GOOGLE_CLIENT_ID"])
        self.assertEqual(scopes, google.SCOPES)

    def test_login_without_any_client_explains_the_json_option(self):
        from unittest import mock

        from lembra import google, oauth
        with mock.patch.object(oauth, "_packaged", return_value={}), \
                mock.patch.dict("os.environ", {"LEMBRA_GOOGLE_CLIENT_ID": ""}), \
                mock.patch.object(google.vault, "load", return_value=None):
            with self.assertRaises(RuntimeError) as ctx:
                google.credentials(self.store, interactive=True)
        self.assertIn("JSON", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
