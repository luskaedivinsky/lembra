# SPDX-License-Identifier: GPL-3.0-only
"""Integração Windows. Os testes com registro, cofre e PowerShell simulados rodam em
qualquer sistema; os marcados com skipUnless usam o Windows real (CI e 26H2 físico)."""
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from lembra import vault, windows
from lembra.cli import main
from lembra.core import Birthday
from lembra.store import Store

WINDOWS = sys.platform == "win32"


class FakeKey:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeRegistry:
    HKEY_CURRENT_USER = "HKCU"
    KEY_READ, KEY_SET_VALUE, REG_SZ = 1, 2, 1

    def __init__(self):
        self.keys = {}

    def CreateKeyEx(self, root, path, reserved=0, access=0):
        self.keys.setdefault(path, {})
        return FakeKey(path)

    def OpenKey(self, root, path, reserved=0, access=0):
        if path not in self.keys:
            raise FileNotFoundError(path)
        return FakeKey(path)

    def SetValueEx(self, key, name, reserved, kind, value):
        self.keys[key.path][name] = value

    def QueryValueEx(self, key, name):
        try:
            return self.keys[key.path][name], self.REG_SZ
        except KeyError:
            raise FileNotFoundError(name) from None

    def DeleteValue(self, key, name):
        if name not in self.keys[key.path]:
            raise FileNotFoundError(name)
        del self.keys[key.path][name]

    def DeleteKey(self, root, path):
        if path not in self.keys:
            raise FileNotFoundError(path)
        del self.keys[path]


class BrokenRegistry(FakeRegistry):
    def CreateKeyEx(self, *args):
        raise PermissionError("negado por política")


class FakeKeyring:
    def __init__(self):
        self.data = {}

    def get_password(self, service, key):
        return self.data.get((service, key))

    def set_password(self, service, key, value):
        # Mesmo limite do Credential Manager: 2560 bytes em UTF-16.
        if len(value.encode("utf-16-le")) > 2560:
            raise ValueError("segredo grande demais para o Windows")
        self.data[(service, key)] = value

    def delete_password(self, service, key):
        if (service, key) not in self.data:
            raise KeyError(key)
        del self.data[(service, key)]


class ToastTests(unittest.TestCase):
    def fake_run(self, stdout="toast-ok\n", code=0):
        calls = []

        def run(command, **kwargs):
            calls.append((command, kwargs))
            return SimpleNamespace(returncode=code, stdout=stdout, stderr="erro com Maria <x>")
        return run, calls

    def test_xml_escapes_user_text_and_is_well_formed(self):
        xml = windows.toast_xml("Título", "É aniversário de Ana <b>&</b> \"Zé\"")
        root = ET.fromstring(xml)
        texts = [node.text for node in root.iter("text")]
        self.assertEqual(texts, ["Título", "É aniversário de Ana <b>&</b> \"Zé\""])
        self.assertNotIn("<b>", xml)

    def test_toast_passes_data_by_environment_not_command_line(self):
        run, calls = self.fake_run()
        reg = FakeRegistry()
        person = Birthday.new("Ana; $(Remove-Item C:\\)", 1, 1)
        windows.notify_birthday(person, run=run, reg=reg, dry_run=False)
        command, kwargs = calls[0]
        self.assertTrue(command[0].lower().endswith(
            os.path.join("windowspowershell", "v1.0", "powershell.exe")))
        self.assertEqual(command[-2:], ["-Command", "-"])
        self.assertNotIn("Ana", " ".join(command))
        self.assertEqual(kwargs["input"], windows.TOAST_SCRIPT)
        self.assertIn("Remove-Item", kwargs["env"]["LEMBRA_TOAST_XML"])
        self.assertEqual(kwargs["env"]["LEMBRA_TOAST_APPID"], windows.APP_ID)
        self.assertLessEqual(len(kwargs["env"]["LEMBRA_TOAST_TAG"]), 16)
        self.assertEqual(reg.keys[windows.AUMID_KEY]["DisplayName"], "Lembra")
        self.assertEqual(kwargs["creationflags"], windows.CREATE_NO_WINDOW if WINDOWS else 0)

    def test_script_is_one_guarded_statement(self):
        script = windows.TOAST_SCRIPT
        # -Command - executa linha a linha: uma só linha garante que erro não vire sucesso.
        self.assertEqual(script.count("\n"), 1)
        self.assertTrue(script.startswith("try { $ErrorActionPreference = 'Stop';"))
        self.assertIn("catch {", script)
        self.assertIn("exit 1 }", script)
        self.assertLess(script.index(".Show($toast)"), script.index("Write-Output 'toast-ok'"))
        self.assertEqual(script.count("{"), script.count("}"))
        self.assertTrue(script.isascii())  # stdin do PowerShell usa a página OEM

    def test_failure_raises_without_leaking_stderr(self):
        run, _ = self.fake_run(stdout="", code=1)
        with self.assertRaises(RuntimeError) as ctx:
            windows.show_toast("t", "Maria", run=run, reg=FakeRegistry(), dry_run=False)
        self.assertNotIn("Maria", str(ctx.exception))

    def test_registry_policy_falls_back_to_powershell_app_id(self):
        run, calls = self.fake_run()
        windows.show_toast("t", "b", run=run, reg=BrokenRegistry(), dry_run=False)
        self.assertEqual(calls[0][1]["env"]["LEMBRA_TOAST_APPID"], windows.FALLBACK_APP_ID)

    def test_dry_run_does_not_touch_registry(self):
        run, calls = self.fake_run()
        reg = FakeRegistry()
        windows.show_toast("t", "b", run=run, reg=reg, dry_run=True)
        self.assertEqual(reg.keys, {})
        self.assertEqual(calls[0][1]["env"]["LEMBRA_TOAST_DRYRUN"], "1")


class AutostartTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "Program Files" / "Python"
        self.root.mkdir(parents=True)
        (self.root / "python.exe").write_bytes(b"")
        (self.root / "pythonw.exe").write_bytes(b"")

    def tearDown(self):
        self.temp.cleanup()

    def test_roundtrip_uses_pythonw_and_quotes_paths_with_spaces(self):
        reg = FakeRegistry()
        db = Path(self.temp.name) / "Meus Dados" / "birthdays.sqlite3"
        command = windows.enable_autostart(db, reg=reg, executable=self.root / "python.exe")
        self.assertIn('"' + str(self.root / "pythonw.exe") + '"', command)
        self.assertIn('"' + str(db.resolve()) + '"', command)
        self.assertTrue(command.endswith("daemon --notify"))
        self.assertEqual(windows.autostart_status(reg=reg), command)
        self.assertIn(windows.AUMID_KEY, reg.keys)
        self.assertTrue(windows.disable_autostart(reg=reg))
        self.assertIsNone(windows.autostart_status(reg=reg))
        self.assertNotIn(windows.AUMID_KEY, reg.keys)
        self.assertFalse(windows.disable_autostart(reg=reg))

    def test_packaged_executable_runs_itself_in_background(self):
        exe = Path(self.temp.name) / "Lembra App" / "Lembra.exe"
        command = windows.autostart_command(Path("C:/dados/b.sqlite3"), exe, frozen=True)
        self.assertTrue(command.startswith('"' + str(exe) + '" --db '))
        self.assertNotIn(" -m lembra", command)
        self.assertTrue(command.endswith("daemon --notify"))

    def test_falls_back_to_python_when_pythonw_is_missing(self):
        (self.root / "pythonw.exe").unlink()
        self.assertEqual(windows.background_python(self.root / "python.exe"),
                         self.root / "python.exe")


class VaultTests(unittest.TestCase):
    def setUp(self):
        self.kr = FakeKeyring()

    def test_chunk_fits_windows_credential_limit(self):
        self.assertLessEqual(vault.CHUNK * 2, 2560)

    def test_short_value_and_legacy_entries(self):
        vault.save("s", "k", "curto", self.kr)
        self.assertEqual(self.kr.data, {("s", "k"): "curto"})
        self.assertEqual(vault.load("s", "k", self.kr), "curto")

    def test_long_token_is_chunked_and_rewrites_clean_up(self):
        token = "{" + "á" * 2900 + "}"
        vault.save("s", "k", token, self.kr)
        self.assertEqual(vault.load("s", "k", self.kr), token)
        self.assertEqual(len(self.kr.data), 4)  # cabeçalho + 3 partes
        vault.save("s", "k", token + "x" * 1500, self.kr)
        self.assertEqual(len(self.kr.data), 6)  # geração anterior removida
        vault.save("s", "k", "curto", self.kr)
        self.assertEqual(self.kr.data, {("s", "k"): "curto"})

    def test_missing_chunk_means_disconnected(self):
        vault.save("s", "k", "x" * 2500, self.kr)
        victim = next(key for key in self.kr.data if key[1] != "k")
        del self.kr.data[victim]
        self.assertIsNone(vault.load("s", "k", self.kr))

    def test_delete_removes_everything(self):
        vault.save("s", "k", "x" * 2500, self.kr)
        self.assertTrue(vault.delete("s", "k", self.kr))
        self.assertEqual(self.kr.data, {})
        self.assertFalse(vault.delete("s", "k", self.kr))


class CliWindowsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "cli.sqlite3"

    def tearDown(self):
        self.temp.cleanup()

    def test_daemon_once_notifies_once_per_day(self):
        today = date.today()
        Store(self.db).save(Birthday.new("Ana", today.day, today.month))
        seen = []
        with mock.patch.object(windows, "is_windows", return_value=True), \
                mock.patch.object(windows, "notify_birthday", lambda p, d: seen.append(p.name)):
            main(["--db", str(self.db), "daemon", "--notify", "--once"])
            main(["--db", str(self.db), "daemon", "--notify", "--once"])
        self.assertEqual(seen, ["Ana"])

    def test_notification_failure_is_retried_next_cycle(self):
        today = date.today()
        Store(self.db).save(Birthday.new("Ana", today.day, today.month))
        failing = mock.Mock(side_effect=RuntimeError("sem toast"))
        with mock.patch.object(windows, "is_windows", return_value=True), \
                mock.patch.object(windows, "notify_birthday", failing), mock.patch("sys.stderr"):
            main(["--db", str(self.db), "daemon", "--notify", "--once"])
        seen = []
        with mock.patch.object(windows, "is_windows", return_value=True), \
                mock.patch.object(windows, "notify_birthday", lambda p, d: seen.append(p.name)):
            main(["--db", str(self.db), "daemon", "--notify", "--once"])
        self.assertEqual(seen, ["Ana"])

    @unittest.skipIf(WINDOWS, "fora do Windows os comandos recusam com mensagem clara")
    def test_windows_only_commands_fail_cleanly_elsewhere(self):
        for argv in (["daemon", "--notify", "--once"], ["autostart", "enable"], ["notify-test"]):
            with self.assertRaises(SystemExit) as ctx, mock.patch("sys.stderr"):
                main(["--db", str(self.db), *argv])
            self.assertEqual(ctx.exception.code, 1)

    def test_redirected_output_is_utf8(self):
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1] / "src")
        base = [sys.executable, "-m", "lembra", "--db", str(self.db)]
        subprocess.run(base + ["add", "Conceição Ñandú 李", "01/01"], env=env, check=True,
                       capture_output=True)
        out = subprocess.run(base + ["list"], env=env, check=True, capture_output=True).stdout
        text = out.decode("utf-8")
        self.assertIn("Conceição Ñandú 李", text)
        self.assertIn("→", text)


@unittest.skipUnless(WINDOWS, "requer Windows")
class RealWindowsTests(unittest.TestCase):
    def test_powershell_builds_winrt_toast(self):
        # Carrega os tipos WinRT e valida o XML sem exibir (sessão de CI não tem área de trabalho).
        self.assertTrue(windows.show_toast("Lembra · CI", "É aniversário de Zé & <Ana>", "ci",
                                           dry_run=True))

    @unittest.skipUnless(os.environ.get("LEMBRA_TEST_TOAST_SHOW") == "1",
                         "defina LEMBRA_TEST_TOAST_SHOW=1 numa sessão interativa")
    def test_toast_is_shown_on_desktop(self):
        self.assertTrue(windows.show_toast("Lembra · teste", "Toast real no Windows 11.", "ci",
                                           dry_run=False))

    @unittest.skipUnless(os.environ.get("LEMBRA_TEST_REGISTRY") == "1",
                         "defina LEMBRA_TEST_REGISTRY=1 para alterar HKCU")
    def test_real_registry_autostart_roundtrip(self):
        name = "LembraTeste-" + uuid.uuid4().hex[:8]
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "x.sqlite3"
            command = windows.enable_autostart(db, name=name)
            try:
                self.assertEqual(windows.autostart_status(name=name), command)
            finally:
                self.assertTrue(windows.disable_autostart(name=name))
        self.assertIsNone(windows.autostart_status(name=name))

    @unittest.skipUnless(os.environ.get("LEMBRA_TEST_VAULT") == "1",
                         "defina LEMBRA_TEST_VAULT=1 para usar o Gerenciador de Credenciais")
    def test_real_credential_manager_accepts_long_token(self):
        service, key = "lembra.test", "perfil-" + uuid.uuid4().hex
        token = "{" + "ç" * 3500 + "}"
        try:
            vault.save(service, key, token)
            self.assertEqual(vault.load(service, key), token)
        finally:
            vault.delete(service, key)
        self.assertIsNone(vault.load(service, key))


if __name__ == "__main__":
    unittest.main()
