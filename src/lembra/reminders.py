# SPDX-License-Identifier: GPL-3.0-only
"""Entrega diária deduplicada. Hook opcional é HTTPS, assinado e sem redirecionamento."""
from datetime import date
import hashlib
import hmac
import json
import os
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .core import upcoming


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def webhook(person, occurrence):
    url = os.environ.get("LEMBRA_WEBHOOK_URL", "")
    secret = os.environ.get("LEMBRA_WEBHOOK_SECRET", "")
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or not secret:
        raise ValueError("O hook exige URL HTTPS sem credenciais e LEMBRA_WEBHOOK_SECRET.")
    event_id = f"{person.id}:{occurrence}"
    payload = json.dumps({"event": "birthday.reminder", "id": event_id,
                          "name": person.name, "date": str(occurrence)},
                         ensure_ascii=False).encode("utf-8")
    signature = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    request = Request(url, payload, {"Content-Type": "application/json",
                                    "X-Lembra-Signature": "sha256=" + signature,
                                    "Idempotency-Key": event_id})
    with build_opener(NoRedirect).open(request, timeout=15) as response:
        if not 200 <= response.status < 300:
            raise RuntimeError("O hook não confirmou a entrega.")


def deliver(store, callback, channel="desktop", today=None):
    today = today or date.today()
    count = 0
    for person, occurrence in upcoming(store.all(), today, days=0):
        if store.claim(person.id, occurrence, channel):
            try:
                callback(person, occurrence)
            except Exception:
                store.unclaim(person.id, occurrence, channel)
                raise
            count += 1
    return count

