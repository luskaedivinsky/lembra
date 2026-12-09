# SPDX-License-Identifier: GPL-3.0-only
"""Regras de domínio independentes de GTK, rede e sistema operacional."""
import calendar
import uuid
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class Birthday:
    id: str
    name: str
    day: int
    month: int
    revision: int = 0
    deleted: bool = False

    def __post_init__(self):
        uuid.UUID(self.id)
        if not self.name.strip() or len(self.name) > 200:
            raise ValueError("O nome deve ter entre 1 e 200 caracteres.")
        if any(ord(c) < 32 for c in self.name):
            raise ValueError("O nome não pode conter quebras de linha ou controles.")
        date(2000, self.month, self.day)  # Permite 29/02, sem inventar ano de nascimento.

    @classmethod
    def new(cls, name: str, day: int, month: int):
        return cls(str(uuid.uuid4()), name.strip(), day, month)

    def occurrence(self, year: int) -> date:
        # Política explícita e igual em todas as integrações: 28/02 em anos comuns.
        day = min(self.day, calendar.monthrange(year, self.month)[1])
        return date(year, self.month, day)

    def next_date(self, today: date) -> date:
        candidate = self.occurrence(today.year)
        return candidate if candidate >= today else self.occurrence(today.year + 1)

    def recurrence(self) -> str:
        if (self.month, self.day) == (2, 29):
            return "FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=-1"
        return f"FREQ=YEARLY;BYMONTH={self.month};BYMONTHDAY={self.day}"


def upcoming(people, today=None, days=366):
    today = today or date.today()
    return sorted(
        ((p, p.next_date(today)) for p in people
         if not p.deleted and p.next_date(today) <= today + timedelta(days=days)),
        key=lambda item: (item[1], item[0].name.casefold()),
    )

