# SPDX-License-Identifier: GPL-3.0-only
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("writer", ROOT / "packaging" / "write-oauth-clients.py")
writer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(writer)


class OAuthWriterTests(unittest.TestCase):
    def base(self):
        return json.loads((ROOT / "src" / "lembra" / "data" / "oauth-clients.json").read_text())

    def test_repository_ships_valid_public_google_id(self):
        self.assertRegex(self.base()["google"]["client_id"], writer.GOOGLE_ID)
        self.assertEqual(self.base()["google"]["client_secret"], "")

    def test_truncated_variable_is_ignored_and_secret_is_added(self):
        data, notes = writer.merge(self.base(), {
            "LEMBRA_GOOGLE_CLIENT_ID": ".apps.googleusercontent.com",
            "LEMBRA_GOOGLE_CLIENT_SECRET": " GOCSPX-teste \n"})
        self.assertRegex(data["google"]["client_id"], writer.GOOGLE_ID)
        self.assertEqual(data["google"]["client_secret"], "GOCSPX-teste")
        self.assertEqual(len(notes), 1)
        self.assertNotIn("GOCSPX", notes[0])

    def test_valid_variables_override(self):
        data, notes = writer.merge(self.base(), {
            "LEMBRA_GOOGLE_CLIENT_ID": "1-abc.apps.googleusercontent.com",
            "LEMBRA_MICROSOFT_CLIENT_ID": "11111111-2222-3333-4444-555555555555"})
        self.assertEqual(data["google"]["client_id"], "1-abc.apps.googleusercontent.com")
        self.assertEqual(data["microsoft"]["client_id"], "11111111-2222-3333-4444-555555555555")
        self.assertEqual(notes, [])


class LoginStackTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("msal") and importlib.util.find_spec("googleapiclient"),
                         "requer as extras google e microsoft")
    def test_login_stack_complete_where_installed(self):
        from lembra.diagnostics import login_stack
        self.assertEqual(login_stack(), [])

    def test_missing_module_is_reported_by_name(self):
        from unittest import mock

        from lembra import diagnostics
        with mock.patch.object(diagnostics, "MODULES", ["modulo_que_nao_existe.sub"]):
            problems = diagnostics.login_stack()
        self.assertEqual(len(problems), 1)
        self.assertIn("modulo_que_nao_existe", problems[0])


if __name__ == "__main__":
    unittest.main()
