# SPDX-License-Identifier: GPL-3.0-only
"""iCalendar RFC 5545: CRLF, escaping e folding por octetos UTF-8."""
from datetime import date, datetime, timedelta, timezone


def escape(text):
    return text.replace("\\", "\\\\").replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,")


def fold(line):
    parts, current, size = [], "", 0
    for char in line:
        length = len(char.encode("utf-8"))
        if size + length > 75:
            parts.append(current)
            current, size = " ", 1
        current += char
        size += length
    return "\r\n".join(parts + [current])


def export_calendar(people, today=None):
    today = today or date.today()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Lembra//PT-BR", "CALSCALE:GREGORIAN",
             "X-WR-CALNAME:Aniversários · Lembra"]
    for person in people:
        if person.deleted:
            continue
        start = person.occurrence(2000)  # Âncora estável; não é ano de nascimento.
        lines += ["BEGIN:VEVENT", f"UID:{person.id}@lembra.local", f"DTSTAMP:{stamp}",
                  f"SEQUENCE:{person.revision}", f"DTSTART;VALUE=DATE:{start:%Y%m%d}",
                  f"DTEND;VALUE=DATE:{start + timedelta(days=1):%Y%m%d}",
                  f"RRULE:{person.recurrence()}", f"SUMMARY:{escape('Aniversário de ' + person.name)}",
                  "TRANSP:TRANSPARENT", "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-P1D",
                  f"DESCRIPTION:{escape('Aniversário de ' + person.name)}", "END:VALARM", "END:VEVENT"]
    return "\r\n".join(fold(line) for line in lines + ["END:VCALENDAR"]) + "\r\n"
