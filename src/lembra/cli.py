# SPDX-License-Identifier: GPL-3.0-only
import argparse
import sys
import time
from datetime import date
from pathlib import Path

from .core import Birthday, upcoming
from .ical import export_calendar
from .store import Store


def main(argv=None):
    parser = argparse.ArgumentParser(description="Lembra · aniversários e agendas livres")
    parser.add_argument("--db", type=Path, help="Caminho alternativo para o banco local")
    commands = parser.add_subparsers(dest="command")
    add = commands.add_parser("add", help="Cadastrar nome e dia/mês")
    add.add_argument("name")
    add.add_argument("birthday", help="DD/MM, sem ano")
    edit = commands.add_parser("edit")
    edit.add_argument("id")
    edit.add_argument("name")
    edit.add_argument("birthday")
    commands.add_parser("list")
    remove = commands.add_parser("remove")
    remove.add_argument("id")
    for command in ("export", "backup", "restore"):
        commands.add_parser(command).add_argument("path", type=Path)
    commands.add_parser("gui")
    commands.add_parser("sync")
    commands.add_parser("disconnect")
    login = commands.add_parser("connect-google")
    login.add_argument("client_json", type=Path)
    daemon = commands.add_parser("daemon", help="Sincronização e hooks em segundo plano")
    daemon.add_argument("--interval", type=int, default=900)
    daemon.add_argument("--hook", action="store_true", help="Enviar aniversários ao hook configurado")
    commands.add_parser("today")
    args = parser.parse_args(argv)
    store = Store(args.db)
    try:
        if args.command in (None, "gui"):
            from .ui import main as gui
            gui(store)
        elif args.command in ("add", "edit"):
            day, month = map(int, args.birthday.split("/"))
            if args.command == "edit":
                if not any(p.id == args.id for p in store.all()):
                    raise ValueError("Cadastro não encontrado.")
                person = Birthday(args.id, args.name.strip(), day, month)
            else:
                person = Birthday.new(args.name, day, month)
            store.save(person)
            print(person.id)
        elif args.command in ("list", "today"):
            for person, when in upcoming(store.all(), days=0 if args.command == "today" else 366):
                print(f"{person.id}  {person.day:02}/{person.month:02}  {person.name}  → {when}")
        elif args.command == "remove":
            store.delete(args.id)
        elif args.command == "export":
            args.path.write_bytes(export_calendar(store.all()).encode("utf-8"))
            print(args.path)
        elif args.command == "backup":
            store.backup(args.path)
        elif args.command == "restore":
            print(f"{store.restore(args.path)} cadastro(s) restaurado(s).")
        elif args.command == "connect-google":
            from .google import service_for, sync
            service = service_for(store, args.client_json, interactive=True)
            print(sync(store, service))
        elif args.command == "disconnect":
            from .google import disconnect
            disconnect(store)
        elif args.command == "sync":
            from .google import sync
            print(sync(store))
        elif args.command == "daemon":
            if args.interval < 60:
                raise ValueError("O intervalo mínimo é de 60 segundos.")
            from .google import sync
            from .reminders import deliver, webhook
            while True:
                try:
                    if store.get("google_calendar_id") and store.get("google_auto_sync", True):
                        print(date.today(), sync(store), flush=True)
                    if args.hook:
                        deliver(store, webhook, "webhook")
                except Exception as exc:
                    # Não registrar tokens, payloads ou mensagens de respostas remotas.
                    print(f"Falha temporária ({type(exc).__name__}); nova tentativa no próximo ciclo.",
                          file=sys.stderr, flush=True)
                time.sleep(args.interval)
    except KeyboardInterrupt:
        return
    except Exception as exc:
        print(f"Erro ({type(exc).__name__}): verifique os dados, as dependências e a conexão.",
              file=sys.stderr)
        if isinstance(exc, (ValueError, RuntimeError, ImportError)):
            print(str(exc), file=sys.stderr)
        raise SystemExit(1) from None
