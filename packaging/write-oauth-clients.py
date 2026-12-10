#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Grava src/lembra/data/oauth-clients.json a partir das variáveis de ambiente.

Usado pela CI antes de empacotar: LEMBRA_GOOGLE_CLIENT_ID, LEMBRA_GOOGLE_CLIENT_SECRET e
LEMBRA_MICROSOFT_CLIENT_ID vêm das variáveis e segredos do repositório. Sem elas, o arquivo
fica vazio e os botões de login aparecem desativados. Não imprime os valores.
"""
import json
import os
from pathlib import Path

target = Path(__file__).resolve().parents[1] / "src" / "lembra" / "data" / "oauth-clients.json"
data = {
    "google": {"client_id": os.environ.get("LEMBRA_GOOGLE_CLIENT_ID", "").strip(),
               "client_secret": os.environ.get("LEMBRA_GOOGLE_CLIENT_SECRET", "").strip()},
    "microsoft": {"client_id": os.environ.get("LEMBRA_MICROSOFT_CLIENT_ID", "").strip()},
}
target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print(f"Login Google: {'sim' if data['google']['client_id'] else 'não'}; "
      f"login Microsoft: {'sim' if data['microsoft']['client_id'] else 'não'}")
