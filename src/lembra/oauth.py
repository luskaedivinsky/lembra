# SPDX-License-Identifier: GPL-3.0-only
"""IDs públicos dos apps OAuth do Lembra, para o login pelo navegador sem JSON.

Apps de computador são "clientes públicos": o ID (e, no Google, o chamado segredo de
app instalado) vai dentro do programa e não protege nada sozinho. O que protege a
conta é o login da pessoa no navegador e o PKCE. Ordem de leitura:

1. variáveis LEMBRA_GOOGLE_CLIENT_ID, LEMBRA_GOOGLE_CLIENT_SECRET, LEMBRA_MICROSOFT_CLIENT_ID;
2. data/oauth-clients.json, preenchido pela CI a partir das variáveis do repositório.

Sem ID, o botão correspondente fica indisponível e o JSON próprio continua valendo.
"""
import json
import os
from pathlib import Path

CLIENTS_FILE = Path(__file__).resolve().parent / "data" / "oauth-clients.json"


def _packaged():
    try:
        return json.loads(CLIENTS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def google_client_config():
    """Configuração no formato de app instalado do Google, ou None se não houver ID."""
    packaged = _packaged().get("google", {})
    client_id = os.environ.get("LEMBRA_GOOGLE_CLIENT_ID") or packaged.get("client_id", "")
    secret = os.environ.get("LEMBRA_GOOGLE_CLIENT_SECRET") or packaged.get("client_secret", "")
    if not client_id:
        return None
    installed = {
        "client_id": client_id,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "redirect_uris": ["http://localhost"],
    }
    if secret:
        installed["client_secret"] = secret
    return {"installed": installed}


def microsoft_client_id():
    packaged = _packaged().get("microsoft", {})
    return os.environ.get("LEMBRA_MICROSOFT_CLIENT_ID") or packaged.get("client_id") or None
