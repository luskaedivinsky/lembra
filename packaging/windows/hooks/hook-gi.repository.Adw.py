# SPDX-License-Identifier: GPL-3.0-only
"""Coleta typelib e DLL do libadwaita 1 para o PyInstaller (vale se o hook oficial faltar)."""
from PyInstaller.utils.hooks.gi import GiModuleInfo

module_info = GiModuleInfo("Adw", "1")
if module_info.available:
    binaries, datas, hiddenimports = module_info.collect_typelib_data()
