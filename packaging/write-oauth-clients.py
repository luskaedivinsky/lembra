#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Completa src/lembra/data/oauth-clients.json com variáveis de ambiente antes de empacotar.

O arquivo do repositório já traz os IDs públicos do Lembra. A CI acrescenta a chave do
Google (segredo do repositório) e pode trocar um ID por outro, mas só aceita IDs com
formato válido: um valor cortado ou com espaço não estraga o login. Não imprime valores.
"""
import json
import os
import re
from pathlib import Path

TARGET = Path(__file__).resolve().parents[1] / "src" / "lembra" / "data" / "oauth-clients.json"
GOOGLE_ID = re.compile(r"^\d+-[a-z0-9]+\.apps\.googleusercontent\.com$")
GUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def merge(data, env):
    google, microsoft = data.setdefault("google", {}), data.setdefault("microsoft", {})
    notes = []
    for key, field, pattern, target in [
        ("LEMBRA_GOOGLE_CLIENT_ID", "client_id", GOOGLE_ID, google),
        ("LEMBRA_MICROSOFT_CLIENT_ID", "client_id", GUID, microsoft),
    ]:
        value = env.get(key, "").strip()
        if value and pattern.match(value):
            target[field] = value
        elif value:
            notes.append(f"{key} ignorada: formato inválido; mantido o valor do repositório.")
    secret = env.get("LEMBRA_GOOGLE_CLIENT_SECRET", "").strip()
    if secret:
        google["client_secret"] = secret
    return data, notes


def main():
    data, notes = merge(json.loads(TARGET.read_text(encoding="utf-8")), os.environ)
    TARGET.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    for note in notes:
        print(note)
    google = data["google"]
    print(f"Login Google: {'sim' if google.get('client_id') else 'não'} "
          f"(chave: {'sim' if google.get('client_secret') else 'não'}); "
          f"login Microsoft: {'sim' if data['microsoft'].get('client_id') else 'não'}")


if __name__ == "__main__":
    main()
