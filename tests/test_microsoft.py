# SPDX-License-Identifier: GPL-3.0-only
"""Microsoft Graph simulada; nunca acessa uma conta real."""
import itertools
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lembra import cloud, microsoft, oauth
from lembra.core import Birthday
from lembra.microsoft import PROP_ID, GraphError
from lembra.store import Store


class FakeGraph:
    def __init__(self, page_size=2):
        self.events, self.calendars, self.calls = {}, {}, []
        self.page_size = page_size
        self.ids = (f"e{n}" for n in itertools.count())

    def request(self, method, path, body=None, params=None):
        self.calls.append((method, path))
        if method == "POST" and path == "/me/calendars":
            self.calendars["cal"] = body
            return {"id": "cal"}
        if method == "GET":
            if "cal" not in self.calendars and "cal" in path:
                raise GraphError(404, method)
            start = int(path.rsplit("skip=", 1)[1]) if "skip=" in path else 0
            items = list(self.events.values())
            page = items[start:start + self.page_size]
            result = {"value": [dict(item) for item in page]}
            if start + self.page_size < len(items):
                result["@odata.nextLink"] = f"https://graph/next?skip={start + self.page_size}"
            return result
        if method == "POST":
            event_id = next(self.ids)
            self.events[event_id] = {**body, "id": event_id}
            return self.events[event_id]
        event_id = path.rsplit("/", 1)[1]
        if event_id not in self.events:
            raise GraphError(404, method)
        if method == "PATCH":
            self.events[event_id].update(body)
        elif method == "DELETE":
            del self.events[event_id]
        return {}

    def count(self, method):
        return sum(1 for m, _ in self.calls if m == method)


class MicrosoftSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "db")
        self.graph = FakeGraph()
        self.tz = mock.patch.dict(os.environ, {"TZ": "America/Fortaleza"})
        self.tz.start()

    def tearDown(self):
        self.tz.stop()
        self.temp.cleanup()

    def add(self, name, day, month):
        person = Birthday.new(name, day, month)
        self.store.save(person)
        return person

    def test_creates_dedicated_calendar_and_is_idempotent(self):
        for n in range(5):
            self.add(f"Pessoa {n}", n + 1, 3)
        self.assertEqual(microsoft.sync(self.store, self.graph)["created"], 5)
        self.assertEqual(self.graph.calendars["cal"]["name"], "Aniversários · Lembra")
        self.assertEqual(self.store.get("microsoft_calendar_id"), "cal")
        # Segunda passada pagina (2 por página) e não cria nada de novo.
        self.assertEqual(microsoft.sync(self.store, self.graph)["unchanged"], 5)
        self.assertEqual(self.graph.count("POST"), 6)

    def test_event_shape_all_day_yearly_with_reminder(self):
        person = self.add("Ana", 15, 8)
        microsoft.sync(self.store, self.graph)
        event = next(iter(self.graph.events.values()))
        self.assertTrue(event["isAllDay"])
        self.assertEqual(event["start"], {"dateTime": "2000-08-15T00:00:00",
                                          "timeZone": "America/Fortaleza"})
        self.assertEqual(event["end"]["dateTime"], "2000-08-16T00:00:00")
        self.assertEqual(event["recurrence"]["pattern"],
                         {"type": "absoluteYearly", "interval": 1, "month": 8, "dayOfMonth": 15})
        self.assertEqual(event["reminderMinutesBeforeStart"], 900)
        self.assertEqual(event["singleValueExtendedProperties"][0], {"id": PROP_ID,
                                                                     "value": person.id})

    def test_leap_day_uses_last_day_of_february(self):
        self.add("Bia", 29, 2)
        microsoft.sync(self.store, self.graph)
        pattern = next(iter(self.graph.events.values()))["recurrence"]["pattern"]
        self.assertEqual((pattern["type"], pattern["index"], len(pattern["daysOfWeek"])),
                         ("relativeYearly", "last", 7))

    def test_rename_and_manual_remote_edit_are_repaired(self):
        person = self.add("Ana", 1, 1)
        microsoft.sync(self.store, self.graph)
        self.store.save(Birthday(person.id, "Ana Maria", 1, 1))
        self.assertEqual(microsoft.sync(self.store, self.graph)["updated"], 1)
        event = next(iter(self.graph.events.values()))
        self.assertEqual(event["subject"], "Aniversário de Ana Maria")
        event["subject"] = "Mexido no Outlook"
        self.assertEqual(microsoft.sync(self.store, self.graph)["updated"], 1)
        self.assertEqual(event["subject"], "Aniversário de Ana Maria")

    def test_delete_only_owned_events(self):
        person = self.add("Ana", 1, 1)
        microsoft.sync(self.store, self.graph)
        self.graph.events["alheio"] = {"id": "alheio", "subject": "Dentista"}
        self.store.delete(person.id)
        self.assertEqual(microsoft.sync(self.store, self.graph)["deleted"], 1)
        self.assertEqual(list(self.graph.events), ["alheio"])

    def test_deleted_remote_calendar_is_not_silently_recreated(self):
        self.store.set("microsoft_calendar_id", "cal")
        self.add("Ana", 1, 1)
        with self.assertRaises(RuntimeError):
            microsoft.sync(self.store, self.graph)
        self.assertEqual(self.graph.count("POST"), 0)

    def test_without_client_id_login_is_unavailable(self):
        with mock.patch.object(oauth, "_packaged", return_value={}), \
                mock.patch.dict(os.environ, {"LEMBRA_MICROSOFT_CLIENT_ID": ""}):
            self.assertFalse(microsoft.available())
            with self.assertRaises(RuntimeError):
                microsoft.access_token(self.store, interactive=True)

    def test_timezone_from_environment(self):
        self.assertEqual(microsoft.local_timezone(), "America/Fortaleza")


class FakeMsal:
    """Substitui msal.PublicClientApplication sem rede."""

    def __init__(self, accounts=(), silent=None, interactive=None):
        self.accounts, self.silent, self.interactive = list(accounts), silent, interactive
        self.interactive_calls = 0

    def module(self):
        fake = self

        class Cache:
            has_state_changed = True

            def deserialize(self, raw):
                pass

            def serialize(self):
                return '{"cache": "x"}'

        class App:
            def __init__(self, client_id, authority, token_cache):
                fake.client_id, fake.authority = client_id, authority

            def get_accounts(self):
                return fake.accounts

            def acquire_token_silent(self, scopes, account):
                return fake.silent

            def acquire_token_interactive(self, scopes, **kwargs):
                fake.interactive_calls += 1
                fake.kwargs = kwargs
                return fake.interactive

        return mock.Mock(SerializableTokenCache=Cache, PublicClientApplication=App)


class MicrosoftAuthTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "db")
        self.env = mock.patch.dict(os.environ, {"LEMBRA_MICROSOFT_CLIENT_ID": "cliente-publico"})
        self.env.start()
        self.saved = {}
        self.vault = [mock.patch.object(microsoft.vault, "load", return_value=None),
                      mock.patch.object(microsoft.vault, "save",
                                        side_effect=lambda s, k, v: self.saved.update({k: v}))]
        for patcher in self.vault:
            patcher.start()

    def tearDown(self):
        for patcher in self.vault:
            patcher.stop()
        self.env.stop()
        self.temp.cleanup()

    def test_interactive_login_uses_public_client_and_saves_cache(self):
        fake = FakeMsal(interactive={"access_token": "tok",
                                     "id_token_claims": {"preferred_username": "a@outlook.com"}})
        with mock.patch.dict("sys.modules", {"msal": fake.module()}):
            self.assertEqual(microsoft.access_token(self.store, interactive=True), "tok")
        self.assertEqual((fake.client_id, fake.authority),
                         ("cliente-publico", "https://login.microsoftonline.com/common"))
        self.assertEqual(fake.kwargs["prompt"], "select_account")
        self.assertEqual(self.store.get("microsoft_account"), "a@outlook.com")
        self.assertIn(str(self.store.path.resolve()), self.saved)

    def test_background_sync_never_opens_browser(self):
        fake = FakeMsal(accounts=[{"username": "a"}], silent=None)
        with mock.patch.dict("sys.modules", {"msal": fake.module()}), \
                self.assertRaises(RuntimeError):
            microsoft.access_token(self.store, interactive=False)
        self.assertEqual(fake.interactive_calls, 0)


class CloudTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "db")

    def tearDown(self):
        self.temp.cleanup()

    def test_connected_respects_disconnect(self):
        self.assertEqual(cloud.connected(self.store), [])
        self.store.set("google_calendar_id", "g")
        self.store.set("microsoft_calendar_id", "m")
        self.assertEqual(cloud.connected(self.store), ["google", "microsoft"])
        self.store.set("microsoft_auto_sync", False)
        self.assertEqual(cloud.connected(self.store), ["google"])

    def test_one_provider_failing_does_not_block_the_other(self):
        self.store.set("google_calendar_id", "g")
        self.store.set("microsoft_calendar_id", "m")
        done = []
        with mock.patch("lembra.google._sync", side_effect=OSError("offline")), \
                mock.patch("lembra.microsoft._sync", side_effect=lambda s: done.append("ms") or {}):
            with self.assertRaises(OSError):
                cloud.sync_all(self.store)
        self.assertEqual(done, ["ms"])


class OAuthConfigTests(unittest.TestCase):
    def test_google_config_from_environment_and_packaged_file(self):
        with mock.patch.dict(os.environ, {"LEMBRA_GOOGLE_CLIENT_ID": "id.apps",
                                          "LEMBRA_GOOGLE_CLIENT_SECRET": "s"}):
            config = oauth.google_client_config()["installed"]
        self.assertEqual((config["client_id"], config["client_secret"]), ("id.apps", "s"))
        with mock.patch.object(oauth, "_packaged", return_value={"google": {"client_id": ""}}), \
                mock.patch.dict(os.environ, {"LEMBRA_GOOGLE_CLIENT_ID": ""}):
            self.assertIsNone(oauth.google_client_config())

    def test_packaged_file_is_valid_json_with_both_providers(self):
        data = oauth._packaged()
        self.assertIn("google", data)
        self.assertIn("microsoft", data)


if __name__ == "__main__":
    unittest.main()
