# SPDX-License-Identifier: GPL-3.0-only
"""Integração com o Windows 10/11: toast nativo, AUMID e início com a sessão.

Sem dependências fora da biblioteca padrão. O toast usa as APIs WinRT pelo
Windows PowerShell 5.1, que acompanha todas as edições do Windows 11 (inclusive
26H2). O script é fixo e recebe os dados por variáveis de ambiente, nunca por
interpolação na linha de comando. Funções aceitam `reg`/`run` para testes.
"""
import os
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

APP_ID = "io.github.luskaedivinsky.Lembra"
DISPLAY_NAME = "Lembra"
AUMID_KEY = r"Software\Classes\AppUserModelId" + "\\" + APP_ID
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "Lembra"
# AUMID do próprio Windows PowerShell: usado só se o registro do Lembra falhar.
FALLBACK_APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
CREATE_NO_WINDOW = 0x08000000

# Lido pela entrada padrão (-Command -): não depende da política de execução de
# scripts e evita -EncodedCommand, que antivírus costumam tratar como suspeito.
# Nesse modo o PowerShell executa linha a linha e segue adiante após um erro, então
# tudo fica em uma única linha dentro de try/catch: qualquer falha sai com código 1.
_TOAST_STEPS = [
    "$ErrorActionPreference = 'Stop'",
    "$null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications,"
    " ContentType = WindowsRuntime]",
    "$null = [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument,"
    " ContentType = WindowsRuntime]",
    "$xml = New-Object Windows.Data.Xml.Dom.XmlDocument",
    "$xml.LoadXml($env:LEMBRA_TOAST_XML)",
    "$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)",
    "$toast.Tag = $env:LEMBRA_TOAST_TAG",
    "$toast.Group = 'lembra'",
    "if ($env:LEMBRA_TOAST_DRYRUN -ne '1') {"
    " [Windows.UI.Notifications.ToastNotificationManager]::"
    "CreateToastNotifier($env:LEMBRA_TOAST_APPID).Show($toast) }",
    "Write-Output 'toast-ok'",
    "exit 0",
]
TOAST_SCRIPT = ("try { " + "; ".join(_TOAST_STEPS) + " } catch {"
                " [Console]::Error.WriteLine($_.Exception.GetType().FullName); exit 1 }\n")


def is_windows():
    return sys.platform == "win32"


def toast_xml(title, body):
    """XML do toast genérico; textos sempre escapados (nomes são dados do usuário)."""
    return ('<toast launch="lembra" activationType="foreground"><visual>'
            '<binding template="ToastGeneric">'
            f"<text>{escape(title)}</text><text>{escape(body)}</text>"
            '</binding></visual><audio src="ms-winsoundevent:Notification.Default"/></toast>')


def powershell_path():
    root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    # Caminho absoluto: não depende do PATH, que pode apontar para outro executável.
    return str(Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")


def _registry(reg):
    if reg is not None:
        return reg
    import winreg
    return winreg


def register_app_id(reg=None):
    """Registra o AUMID em HKCU para o Windows exibir 'Lembra' como remetente.

    Não exige administrador. Retorna o AUMID a usar no toast.
    """
    try:
        reg = _registry(reg)
        with reg.CreateKeyEx(reg.HKEY_CURRENT_USER, AUMID_KEY, 0, reg.KEY_SET_VALUE) as key:
            reg.SetValueEx(key, "DisplayName", 0, reg.REG_SZ, DISPLAY_NAME)
        return APP_ID
    except OSError:
        return FALLBACK_APP_ID


def unregister_app_id(reg=None):
    reg = _registry(reg)
    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER, AUMID_KEY, 0, reg.KEY_SET_VALUE) as key:
            reg.DeleteValue(key, "DisplayName")
        reg.DeleteKey(reg.HKEY_CURRENT_USER, AUMID_KEY)
    except FileNotFoundError:
        pass


def show_toast(title, body, tag="lembra", *, run=subprocess.run, reg=None, dry_run=None):
    """Exibe um toast nativo. Levanta RuntimeError se o Windows recusar."""
    if dry_run is None:
        dry_run = os.environ.get("LEMBRA_TOAST_DRYRUN") == "1"
    env = dict(os.environ,
               LEMBRA_TOAST_XML=toast_xml(title, body),
               LEMBRA_TOAST_TAG=tag[:64],
               LEMBRA_TOAST_APPID=FALLBACK_APP_ID if dry_run else register_app_id(reg),
               LEMBRA_TOAST_DRYRUN="1" if dry_run else "0")
    command = [powershell_path(), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", "-"]
    flags = CREATE_NO_WINDOW if is_windows() else 0
    result = run(command, input=TOAST_SCRIPT, env=env, capture_output=True, text=True,
                 encoding="utf-8", errors="replace", timeout=30, creationflags=flags)
    if result.returncode != 0 or "toast-ok" not in (result.stdout or ""):
        # Não repassa stderr: pode conter o XML com o nome da pessoa.
        raise RuntimeError(f"O Windows não exibiu a notificação (código {result.returncode}).")
    return True


def notify_birthday(person, _occurrence=None, **kwargs):
    tag = "b" + person.id.replace("-", "")[:15]
    return show_toast("Hoje é dia de celebrar!", f"É aniversário de {person.name}.", tag, **kwargs)


def background_python(executable=None):
    """pythonw.exe ao lado do interpretador atual, para rodar sem janela de console."""
    current = Path(executable or sys.executable)
    candidate = current.with_name("pythonw.exe")
    return candidate if candidate.exists() else current


def autostart_command(db_path, executable=None, frozen=None):
    if frozen is None:
        frozen = getattr(sys, "frozen", False)
    if frozen:
        # Executável empacotado (Lembra.exe): já é um app de janela, sem console.
        args = [str(executable or sys.executable), "--db", str(db_path), "daemon", "--notify"]
    else:
        args = [str(background_python(executable)), "-m", "lembra", "--db", str(db_path),
                "daemon", "--notify"]
    return subprocess.list2cmdline(args)


def enable_autostart(db_path, *, reg=None, executable=None, name=RUN_VALUE):
    """Inicia o daemon de lembretes ao entrar na conta (HKCU\\...\\Run, sem administrador)."""
    reg = _registry(reg)
    command = autostart_command(Path(db_path).resolve(), executable)
    with reg.CreateKeyEx(reg.HKEY_CURRENT_USER, RUN_KEY, 0, reg.KEY_SET_VALUE) as key:
        reg.SetValueEx(key, name, 0, reg.REG_SZ, command)
    register_app_id(reg)
    return command


def disable_autostart(*, reg=None, name=RUN_VALUE):
    reg = _registry(reg)
    removed = False
    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER, RUN_KEY, 0, reg.KEY_SET_VALUE) as key:
            reg.DeleteValue(key, name)
            removed = True
    except FileNotFoundError:
        pass
    unregister_app_id(reg)
    return removed


def autostart_status(*, reg=None, name=RUN_VALUE):
    reg = _registry(reg)
    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER, RUN_KEY, 0, reg.KEY_READ) as key:
            return reg.QueryValueEx(key, name)[0]
    except FileNotFoundError:
        return None
