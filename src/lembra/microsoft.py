# SPDX-License-Identifier: GPL-3.0-only
"""Microsoft (Outlook.com, Hotmail, Microsoft 365): login no navegador e agenda dedicada.

Cliente público com PKCE via MSAL, sem segredo. Permissão delegada Calendars.ReadWrite,
usada apenas na agenda "Aniversários · Lembra" criada pelo app. Mesmas regras do
Google: direção Lembra → Microsoft, estado remoto lido antes de escrever, eventos
marcados com propriedade estendida própria e nunca tocamos em eventos sem marcador.
O Samsung Calendar mostra essa agenda quando a conta Microsoft está no celular.
"""
import json
import os
import sys
from datetime import timedelta
from pathlib import Path

from . import vault
from .locking import profile_lock
from .oauth import microsoft_client_id

AUTHORITY = "https://login.microsoftonline.com/common"
SCOPES = ["Calendars.ReadWrite"]
SERVICE = "lembra.microsoft"
GRAPH = "https://graph.microsoft.com/v1.0"
CALENDAR_NAME = "Aniversários · Lembra"
# Propriedades estendidas do Lembra (GUID próprio, fixo): identificam os eventos gerenciados.
_GUID = "{6c656d62-7261-4c65-8d62-72614c656d62}"
PROP_ID = f"String {_GUID} Name lembra_id"
PROP_REVISION = f"String {_GUID} Name lembra_revision"
# Lembrete único que o Outlook permite: 9h do dia anterior, contado da meia-noite do dia.
REMINDER_MINUTES = 15 * 60
ALL_DAYS = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]


def available():
    return microsoft_client_id() is not None


def _profile(store):
    return str(store.path.resolve())


def _app(store):
    import msal

    client_id = microsoft_client_id()
    if not client_id:
        raise RuntimeError("O login Microsoft ainda não está configurado nesta versão.")
    cache = msal.SerializableTokenCache()
    raw = vault.load(SERVICE, _profile(store))
    if raw:
        cache.deserialize(raw)
    return msal.PublicClientApplication(client_id, authority=AUTHORITY, token_cache=cache), cache


def _save(store, cache):
    if cache.has_state_changed:
        vault.save(SERVICE, _profile(store), cache.serialize())


def access_token(store, interactive=False):
    app, cache = _app(store)
    result = None
    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])
    if not result and interactive:
        result = app.acquire_token_interactive(
            SCOPES, prompt="select_account", timeout=180,
            success_template="Conta Microsoft conectada ao Lembra. Pode fechar esta aba.",
            error_template="O login não foi concluído: {error}. Feche a aba e tente de novo.")
    _save(store, cache)
    if not result or "access_token" not in result:
        if interactive:
            raise RuntimeError("O login Microsoft não foi concluído.")
        raise RuntimeError("Conecte a conta Microsoft nas configurações antes de sincronizar.")
    account = (result.get("id_token_claims") or {}).get("preferred_username")
    if account:
        store.set("microsoft_account", account)
    return result["access_token"]


def connect(store):
    access_token(store, interactive=True)
    store.set("microsoft_auto_sync", True)
    return sync(store)


def disconnect(store):
    vault.delete(SERVICE, _profile(store))
    store.set("microsoft_auto_sync", False)
    # Mantém o ID da agenda para reconectar sem criar outra.


class GraphError(RuntimeError):
    def __init__(self, status, method):
        super().__init__(f"Microsoft Graph respondeu {status} em {method}.")
        self.status = status


class Graph:
    """Cliente HTTP mínimo; nunca registra corpos de resposta (podem ter nomes)."""

    def __init__(self, token, session=None):
        import requests

        self.session = session or requests.Session()
        self.headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def request(self, method, path, body=None, params=None):
        url = path if path.startswith("https://") else GRAPH + path
        response = self.session.request(method, url, headers=self.headers, params=params,
                                        data=json.dumps(body) if body is not None else None,
                                        timeout=30)
        if response.status_code >= 400:
            raise GraphError(response.status_code, method)
        return response.json() if response.content else {}


def local_timezone():
    """Fuso para eventos de dia inteiro: nome do Windows ou IANA (a Graph aceita os dois)."""
    if os.environ.get("TZ"):
        return os.environ["TZ"].lstrip(":")
    if sys.platform == "win32":
        try:
            import winreg
            key = r"SYSTEM\CurrentControlSet\Control\TimeZoneInformation"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
                return winreg.QueryValueEx(handle, "TimeZoneKeyName")[0]
        except OSError:
            return "UTC"
    try:
        return Path("/etc/timezone").read_text(encoding="utf-8").strip() or "UTC"
    except OSError:
        pass
    target = str(Path("/etc/localtime").resolve())
    return target.split("zoneinfo/", 1)[1] if "zoneinfo/" in target else "UTC"


def recurrence(person):
    if (person.month, person.day) == (2, 29):
        # "Último dia de fevereiro": 29 nos anos bissextos, 28 nos comuns, como no Google.
        pattern = {"type": "relativeYearly", "interval": 1, "month": 2,
                   "daysOfWeek": ALL_DAYS, "index": "last"}
    else:
        pattern = {"type": "absoluteYearly", "interval": 1, "month": person.month,
                   "dayOfMonth": person.day}
    start = person.occurrence(2000)  # âncora técnica, não é ano de nascimento
    return {"pattern": pattern, "range": {"type": "noEnd", "startDate": start.isoformat()}}


def event_body(person, timezone):
    start = person.occurrence(2000)
    return {
        "subject": f"Aniversário de {person.name}",
        "body": {"contentType": "text",
                 "content": "Gerenciado pelo Lembra. Edite o cadastro no aplicativo."},
        "isAllDay": True,
        "start": {"dateTime": f"{start.isoformat()}T00:00:00", "timeZone": timezone},
        "end": {"dateTime": f"{(start + timedelta(days=1)).isoformat()}T00:00:00",
                "timeZone": timezone},
        "showAs": "free",
        "isReminderOn": True,
        "reminderMinutesBeforeStart": REMINDER_MINUTES,
        "recurrence": recurrence(person),
        "singleValueExtendedProperties": [
            {"id": PROP_ID, "value": person.id},
            {"id": PROP_REVISION, "value": str(person.revision)},
        ],
    }


def _props(item):
    return {p.get("id", "").lower(): p.get("value")
            for p in item.get("singleValueExtendedProperties") or []}


def _matches(existing, body):
    props = _props(existing)
    revision = props.get(PROP_REVISION.lower())
    pattern = (existing.get("recurrence") or {}).get("pattern") or {}
    wanted = body["recurrence"]["pattern"]
    return (existing.get("subject") == body["subject"]
            and revision == body["singleValueExtendedProperties"][1]["value"]
            and all(pattern.get(k) == v for k, v in wanted.items())
            and (existing.get("start") or {}).get("dateTime", "")[:10]
            == body["start"]["dateTime"][:10])


def sync(store, graph=None):
    with profile_lock(store.path):
        return _sync(store, graph)


def _sync(store, graph=None):
    graph = graph or Graph(access_token(store))
    calendar_id = store.get("microsoft_calendar_id")
    if not calendar_id:
        calendar_id = graph.request("POST", "/me/calendars", {"name": CALENDAR_NAME})["id"]
        store.set("microsoft_calendar_id", calendar_id)
    expand = (f"singleValueExtendedProperties($filter=id eq '{PROP_ID}' "
              f"or id eq '{PROP_REVISION}')")
    remote, page = {}, f"/me/calendars/{calendar_id}/events"
    params = {"$select": "id,subject,start,recurrence", "$expand": expand, "$top": "200"}
    while page:
        try:
            result = graph.request("GET", page, params=params)
        except GraphError as exc:
            if exc.status == 404:
                raise RuntimeError("A agenda do Lembra não existe mais na conta Microsoft. "
                                   "Restaure o backup num perfil novo para recriá-la.") from exc
            raise
        for item in result.get("value", []):
            marker = _props(item).get(PROP_ID.lower())
            if marker:
                remote[marker] = item
        page, params = result.get("@odata.nextLink"), None
    counts = {"created": 0, "updated": 0, "deleted": 0, "unchanged": 0}
    timezone = local_timezone()
    for person in store.all(include_deleted=True):
        existing = remote.get(person.id)
        if person.deleted:
            if existing:
                try:
                    graph.request("DELETE", f"/me/events/{existing['id']}")
                except GraphError as exc:
                    if exc.status not in (404, 410):
                        raise
                counts["deleted"] += 1
            continue
        body = event_body(person, timezone)
        if not existing:
            graph.request("POST", f"/me/calendars/{calendar_id}/events", body)
            counts["created"] += 1
        elif _matches(existing, body):
            counts["unchanged"] += 1
        else:
            graph.request("PATCH", f"/me/events/{existing['id']}", body)
            counts["updated"] += 1
    return counts
