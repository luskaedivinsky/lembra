# SPDX-License-Identifier: GPL-3.0-only
"""Cofre do sistema para o token OAuth, via keyring.

O Gerenciador de Credenciais do Windows limita cada segredo a 2560 bytes, gravados
em UTF-16 (1280 caracteres). Um token Google serializado pode chegar perto disso,
então valores longos são fatiados. A escrita é feita em uma geração nova e só
depois o cabeçalho passa a apontar para ela; uma falha no meio mantém o valor
anterior legível. Valores curtos gravados por versões antigas continuam válidos.
"""
import secrets

CHUNK = 1000
HEADER = "lembra-chunks:"


def _keyring(backend):
    if backend is not None:
        return backend
    import keyring
    return keyring


def _parse(raw):
    if not raw or not raw.startswith(HEADER):
        return None
    try:
        generation, count = raw[len(HEADER):].split(":")
        return generation, int(count)
    except ValueError:
        return None


def _chunk_key(key, generation, index):
    return f"{key}#{generation}.{index}"


def load(service, key, backend=None):
    kr = _keyring(backend)
    raw = kr.get_password(service, key)
    header = _parse(raw)
    if not header:
        return raw
    generation, count = header
    parts = [kr.get_password(service, _chunk_key(key, generation, i)) for i in range(count)]
    if any(part is None for part in parts):
        return None  # Cofre incompleto: tratado como desconectado, pede novo login.
    return "".join(parts)


def _delete_generation(kr, service, key, header):
    if not header:
        return
    generation, count = header
    for i in range(count):
        try:
            kr.delete_password(service, _chunk_key(key, generation, i))
        except Exception:  # keyring.errors.PasswordDeleteError varia por backend
            pass


def save(service, key, value, backend=None):
    kr = _keyring(backend)
    previous = _parse(kr.get_password(service, key))
    if len(value) <= CHUNK:
        kr.set_password(service, key, value)
    else:
        generation = secrets.token_hex(4)
        parts = [value[i:i + CHUNK] for i in range(0, len(value), CHUNK)]
        for i, part in enumerate(parts):
            kr.set_password(service, _chunk_key(key, generation, i), part)
        kr.set_password(service, key, f"{HEADER}{generation}:{len(parts)}")
    _delete_generation(kr, service, key, previous)


def delete(service, key, backend=None):
    kr = _keyring(backend)
    raw = kr.get_password(service, key)
    if raw is None:
        return False
    _delete_generation(kr, service, key, _parse(raw))
    kr.delete_password(service, key)
    return True
