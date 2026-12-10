# SPDX-License-Identifier: GPL-3.0-only
"""Abre e percorre widgets reais em Xvfb; não usa dados pessoais nem OAuth."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lembra.store import Store  # noqa: E402
from lembra.ui import Application, self_test  # noqa: E402

with tempfile.TemporaryDirectory() as directory:
    failures = self_test(Application(Store(Path(directory) / "smoke.db")))
    if failures:
        raise failures[0]
