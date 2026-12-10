# SPDX-License-Identifier: GPL-3.0-only
"""Sincronização com todas as agendas conectadas, sob uma única trava por perfil."""
from .locking import profile_lock

PROVIDERS = ("google", "microsoft")


def connected(store):
    """Provedores com agenda criada e sincronização automática ligada."""
    return [name for name in PROVIDERS
            if store.get(f"{name}_calendar_id") and store.get(f"{name}_auto_sync", True)]


def sync_all(store, only=None):
    """Sincroniza cada agenda conectada. Uma falha não impede as outras.

    Retorna {provedor: contagens}. Se algum falhar, levanta a primeira exceção depois
    de tentar todos, para quem chamou mostrar o erro e tentar no próximo ciclo.
    """
    results, failure = {}, None
    with profile_lock(store.path):
        for name in only or connected(store):
            try:
                if name == "google":
                    from .google import _sync
                else:
                    from .microsoft import _sync
                results[name] = _sync(store)
            except Exception as exc:  # cada provedor tem seus próprios erros de rede
                failure = failure or exc
    if failure:
        raise failure
    return results
