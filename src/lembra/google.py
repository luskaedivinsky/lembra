# SPDX-License-Identifier: GPL-3.0-only
"""OAuth desktop e sincronização unidirecional para uma agenda dedicada."""
import json
from datetime import timedelta

from . import vault
from .locking import profile_lock
from .oauth import google_client_config
from .store import Store

SCOPES = ["https://www.googleapis.com/auth/calendar.app.created"]
SERVICE = "lembra.google"


def credentials(store: Store, client_file=None, interactive=False):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    # O identificador do cofre é por perfil; nenhum token é gravado em SQLite.
    profile = str(store.path.resolve())
    raw = vault.load(SERVICE, profile)
    creds = Credentials.from_authorized_user_info(json.loads(raw), SCOPES) if raw else None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        if not interactive:
            raise RuntimeError("Conecte o Google nas configurações antes de sincronizar.")
        if client_file:
            # Opção avançada: app OAuth próprio da pessoa (JSON baixado do Google Cloud).
            flow = InstalledAppFlow.from_client_secrets_file(str(client_file), SCOPES)
        else:
            config = google_client_config()
            if not config:
                raise RuntimeError("O login Google ainda não está configurado nesta versão. "
                                   "Use a opção avançada com o JSON do seu app OAuth.")
            flow = InstalledAppFlow.from_client_config(config, SCOPES)
        creds = flow.run_local_server(port=0, open_browser=True, timeout_seconds=180,
                                      authorization_prompt_message="Autorize no navegador.",
                                      success_message="Google conectado. Pode fechar esta aba.")
    vault.save(SERVICE, profile, creds.to_json())
    return creds


def disconnect(store):
    vault.delete(SERVICE, str(store.path.resolve()))
    store.set("google_auto_sync", False)
    # Mantém calendar_id para reconectar sem criar uma agenda duplicada.


def connect(store, client_file=None):
    """Login pelo navegador e primeira sincronização (cria a agenda dedicada)."""
    service = service_for(store, client_file, interactive=True)
    return sync(store, service)


def available():
    return google_client_config() is not None


def service_for(store, client_file=None, interactive=False):
    from googleapiclient.discovery import build
    service = build("calendar", "v3", credentials=credentials(store, client_file, interactive),
                    cache_discovery=False)
    if interactive:
        store.set("google_auto_sync", True)
    return service


def event_body(person):
    start = person.occurrence(2000)
    return {
        "summary": f"Aniversário de {person.name}",
        "description": "Gerenciado pelo Lembra. Edite o cadastro no aplicativo.",
        "start": {"date": start.isoformat()},
        "end": {"date": (start + timedelta(days=1)).isoformat()},
        "recurrence": ["RRULE:" + person.recurrence()],
        "transparency": "transparent",
        "reminders": {"useDefault": False, "overrides": [
            {"method": "popup", "minutes": 1440}, {"method": "popup", "minutes": 0}]},
        "extendedProperties": {"private": {"lembra_id": person.id,
                                             "lembra_revision": str(person.revision)}},
    }


def sync(store, service=None):
    with profile_lock(store.path):
        return _sync(store, service)


def _sync(store, service=None):
    """Busca estado remoto atualizado antes de escrever; não importa eventos arbitrários.

    IDs determinísticos recuperam insert após timeout; revisões evitam writes repetidos.
    A remoção local só apaga o evento com marcador exato deste cadastro.
    """
    from googleapiclient.errors import HttpError

    service = service or service_for(store)
    calendar_id = store.get("google_calendar_id")
    if not calendar_id:
        result = service.calendars().insert(body={"summary": "Aniversários · Lembra",
                                                  "description": "Gerenciado pelo Lembra"}).execute()
        calendar_id = result["id"]
        store.set("google_calendar_id", calendar_id)
    events = service.events()
    remote, page = {}, None
    while True:
        result = events.list(calendarId=calendar_id, maxResults=2500,
                             singleEvents=False, showDeleted=False, pageToken=page).execute()
        for item in result.get("items", []):
            marker = item.get("extendedProperties", {}).get("private", {}).get("lembra_id")
            if marker:
                remote[marker] = item
        page = result.get("nextPageToken")
        if not page:
            break
    counts = {"created": 0, "updated": 0, "deleted": 0, "unchanged": 0}
    for person in store.all(include_deleted=True):
        existing = remote.get(person.id)
        if person.deleted:
            if existing:
                try:
                    events.delete(calendarId=calendar_id, eventId=existing["id"]).execute()
                except HttpError as exc:
                    if exc.resp.status not in (404, 410):
                        raise
                counts["deleted"] += 1
            continue
        body = event_body(person)
        if existing:
            # Compara campos de domínio para também reparar alterações manuais remotas.
            if all(existing.get(k) == body[k] for k in body):
                counts["unchanged"] += 1
            else:
                events.patch(calendarId=calendar_id, eventId=existing["id"], body=body).execute()
                counts["updated"] += 1
        else:
            event_id = "b" + person.id.replace("-", "")  # alfabeto base32hex aceito pela API
            try:
                events.insert(calendarId=calendar_id, body={**body, "id": event_id}).execute()
            except HttpError as exc:
                if exc.resp.status != 409:
                    raise
                # Nunca sobrescrever um evento sem confirmar sua propriedade.
                found = events.get(calendarId=calendar_id, eventId=event_id).execute()
                marker = found.get("extendedProperties", {}).get("private", {}).get("lembra_id")
                if marker != person.id:
                    raise RuntimeError("Conflito de identificação do evento; nenhuma sobrescrita.") from exc
                events.patch(calendarId=calendar_id, eventId=event_id,
                             body={**body, "status": "confirmed"}).execute()
            counts["created"] += 1
    return counts

