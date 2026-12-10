# SPDX-License-Identifier: GPL-3.0-only
"""Ponte móvel: JSON e SQLite, sem dependência de Android ou GTK."""
import json
from dataclasses import asdict
from datetime import UTC, date, datetime

from . import gifts
from .core import Birthday, upcoming
from .ical import export_calendar
from .store import Store


class MobileAPI:
    def __init__(self, database):
        self.store = Store(database)

    def people(self, today_iso):
        today = date.fromisoformat(today_iso)
        return json.dumps([
            dict(asdict(p), next_date=str(when), days=(when - today).days)
            for p, when in upcoming(self.store.all(), today)
        ], ensure_ascii=False)

    def save(self, person_id, name, day, month):
        if type(day) is not int or type(month) is not int:
            raise ValueError("Dia e mês devem ser números inteiros.")
        person = (Birthday(person_id, name.strip(), day, month) if person_id
                  else Birthday.new(name, day, month))
        self.store.save(person)
        return person.id

    def delete(self, person_id):
        self.store.delete(person_id)
        return True

    def calendar_records(self):
        records = []
        for p in self.store.all(include_deleted=True):
            start = p.occurrence(2000)
            stamp = datetime(start.year, start.month, start.day, tzinfo=UTC)
            records.append(dict(asdict(p), rrule=p.recurrence(),
                                start_ms=int(stamp.timestamp() * 1000)))
        return json.dumps(records, ensure_ascii=False)

    def backup(self):
        return json.dumps({"version": 1, "birthdays": [asdict(p) for p in self.store.all()]},
                          ensure_ascii=False, indent=2)

    def restore(self, text):
        if len(text.encode("utf-8")) > 2_000_000:
            raise ValueError("Backup maior que 2 MB.")
        data = json.loads(text)
        if not isinstance(data, dict) or data.get("version") != 1:
            raise ValueError("Versão de backup não suportada.")
        items = data.get("birthdays")
        if not isinstance(items, list) or len(items) > 10_000:
            raise ValueError("Lista de aniversários inválida (máximo: 10 mil).")
        people = []
        for item in items:
            if not isinstance(item, dict):
                raise ValueError("Registro inválido.")
            if (type(item.get("day")) is not int or type(item.get("month")) is not int
                    or not isinstance(item.get("name"), str)):
                raise ValueError("Nome, dia ou mês inválidos.")
            person = Birthday(**item)
            if person.deleted or type(person.revision) is not int or person.revision < 0:
                raise ValueError("Registro excluído ou revisão inválida.")
            people.append(person)
        # Valida tudo antes de alterar o banco. Importação inteira é uma transação.
        with self.store.connect() as db:
            for p in people:
                db.execute("""INSERT INTO birthdays VALUES (?,?,?,?,?,0)
                  ON CONFLICT(id) DO UPDATE SET name=excluded.name, day=excluded.day,
                  month=excluded.month, revision=birthdays.revision+1, deleted=0""",
                           (p.id, p.name, p.day, p.month, p.revision))
        return len(people)

    def export_ics(self):
        return export_calendar(self.store.all())

    def claim(self, person_id, today_iso):
        date.fromisoformat(today_iso)
        return self.store.claim(person_id, today_iso, "android")

    def unclaim(self, person_id, today_iso):
        self.store.unclaim(person_id, today_iso, "android")
        return True

    def _person(self, person_id):
        person = next((p for p in self.store.all() if p.id == person_id), None)
        if person is None:
            raise ValueError("Cadastro não encontrado.")
        return person

    def gift_profile(self, person_id):
        """Perfil salvo (ou sugerido pelo nome) e as opções, com rótulos para a interface."""
        profile = gifts.load_profile(self.store, self._person(person_id))
        return json.dumps(dict(profile, genders=gifts.GENDERS, relations=gifts.RELATIONS,
                               budgets=gifts.BUDGETS), ensure_ascii=False)

    def gift_ideas(self, person_id, gender, relation, budget, save):
        """Sorteia ideias; com save=True guarda o perfil escolhido. Tudo local, sem rede."""
        person = self._person(person_id)
        if save:
            gifts.save_profile(self.store, person, gender, relation, budget)
        elif gender not in gifts.GENDERS or relation not in gifts.RELATIONS \
                or budget not in gifts.BUDGETS:
            raise ValueError("Perfil de presente inválido.")
        result = gifts.suggest(person, gender, relation, budget)
        idea = lambda i: {"title": i.title, "detail": i.detail}  # noqa: E731
        return json.dumps({"gifts": [idea(i) for i in result["gifts"]],
                           "moment": idea(result["moment"]), "message": result["message"]},
                          ensure_ascii=False)
