# SPDX-License-Identifier: GPL-3.0-only
"""Ponto de entrada do Lembra.exe: sem argumentos abre a janela; com argumentos é a CLI.

O executável é de janela (sem console). Comandos como `autostart` e `daemon --notify`
são usados pelo instalador e pelo início automático; a saída vai para daemon.log.
"""
from lembra.cli import main

if __name__ == "__main__":
    main()
