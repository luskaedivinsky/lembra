# SPDX-License-Identifier: GPL-3.0-only
"""Abre e percorre widgets reais em Xvfb; não usa dados pessoais nem OAuth."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lembra.store import Store  # noqa: E402
from lembra.ui import Application, GLib  # noqa: E402

with tempfile.TemporaryDirectory() as directory:
    app = Application(Store(Path(directory) / "smoke.db"))
    failures = []

    def exercise():
        try:
            assert app.window is not None
            app.name_entry.set_text("Pessoa de teste")
            app.date_entry.set_text("29/02")
            app.save()
            assert len(app.store.all()) == 1
            app.edit(app.store.all()[0])
            app.name_entry.set_text("Pessoa editada")
            app.save()
            assert app.store.all()[0].name == "Pessoa editada"
            app.settings()
        except Exception as exc:
            failures.append(exc)
        finally:
            app.quit()
        return False

    GLib.timeout_add_seconds(2, exercise)
    app.run([])
    if failures:
        raise failures[0]
