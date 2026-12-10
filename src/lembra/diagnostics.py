# SPDX-License-Identifier: GPL-3.0-only
"""Confere se tudo que o login e a sincronização usam está presente.

Os pacotes Python dessas partes só são carregados quando alguém clica em Entrar.
Num executável empacotado, um módulo esquecido só apareceria nessa hora; o autoteste
chama esta função para o erro aparecer já na CI, com o nome do módulo.
"""
import importlib
import sys

MODULES = [
    "google_auth_oauthlib.flow", "google.oauth2.credentials", "google.auth.transport.requests",
    "googleapiclient.discovery", "googleapiclient.errors", "keyring", "msal", "requests",
]


def login_stack():
    """Lista de problemas encontrados (vazia quando está tudo certo)."""
    problems = []
    for name in MODULES:
        try:
            importlib.import_module(name)
        except Exception as exc:  # ImportError e erros de inicialização do pacote
            missing = getattr(exc, "name", None) or name
            problems.append(f"{name}: {type(exc).__name__} ({missing})")
    if problems:
        return problems
    try:
        from googleapiclient.discovery import build
        # Usa o documento de descoberta embutido; não acessa a rede.
        build("calendar", "v3", developerKey="autoteste", static_discovery=True,
              cache_discovery=False)
    except Exception as exc:
        problems.append(f"descoberta da Calendar API: {type(exc).__name__}: {exc}")
    try:
        import requests.certs
        with open(requests.certs.where(), "rb"):
            pass
    except Exception as exc:
        problems.append(f"certificados TLS: {type(exc).__name__}")
    try:
        import keyring
        backend = type(keyring.get_keyring()).__module__
        if sys.platform == "win32" and "Windows" not in backend:
            problems.append(f"cofre do Windows indisponível (backend {backend})")
    except Exception as exc:
        problems.append(f"cofre: {type(exc).__name__}: {exc}")
    return problems
