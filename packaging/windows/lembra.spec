# SPDX-License-Identifier: GPL-3.0-only
# PyInstaller: gera dist/Lembra/Lembra.exe com Python, GTK4 e libadwaita do MSYS2 UCRT64.
# Uso (terminal UCRT64): python -m PyInstaller --noconfirm packaging/windows/lembra.spec
import os

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

HERE = SPECPATH  # noqa: F821 (definido pelo PyInstaller)

datas = collect_data_files("lembra", includes=["data/*.svg", "data/*.json"])
# Documento de descoberta da Calendar API, usado offline por googleapiclient.
datas += collect_data_files("googleapiclient", includes=["discovery_cache/documents/calendar.v3.json"])
# keyring encontra o backend do Windows por metadados de pacote.
for distribution in ("keyring", "google-api-python-client", "google-auth", "google-auth-oauthlib",
                     "msal"):
    datas += copy_metadata(distribution)

a = Analysis(  # noqa: F821
    [os.path.join(HERE, "lembra_main.py")],
    datas=datas,
    # GdkPixbuf leva os leitores de imagem (inclusive SVG, usado pelos ícones).
    hiddenimports=(collect_submodules("lembra") + collect_submodules("msal")
                   + ["keyring.backends.Windows", "gi.repository.GdkPixbuf"]),
    hookspath=[os.path.join(HERE, "hooks")],
    hooksconfig={
        "gi": {
            "module-versions": {"Gtk": "4.0"},
            "icons": ["Adwaita", "hicolor"],
            "themes": ["Adwaita"],
            "languages": ["pt_BR"],
        },
    },
    excludes=["tkinter", "unittest", "pydoc"],
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Lembra",
    console=False,
    icon=os.path.join(HERE, "lembra.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="Lembra")  # noqa: F821
