# SPDX-License-Identifier: GPL-3.0-only
import argparse
import sys
import time
from datetime import date
from pathlib import Path

from .core import Birthday, upcoming
from .ical import export_calendar
from .store import Store

LOG_LIMIT = 1_000_000


def _utf8_streams():
    """No Windows, saída redirecionada usa a página de código local (cp1252) e falha em
    caracteres como '→'. O console interativo já é Unicode; arquivos e pipes viram UTF-8.
    Com pythonw.exe (início automático) não há console: stdout/stderr são None.
    """
    if sys.platform != "win32":
        return
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure") and not stream.isatty():
            stream.reconfigure(encoding="utf-8")


def _windowless_log(store):
    """Sem console (pythonw), registra o daemon num arquivo do perfil, sem dados pessoais."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    path = store.path.with_name("daemon.log")
    if path.exists() and path.stat().st_size > LOG_LIMIT:
        path.unlink()
    log = open(path, "a", encoding="utf-8", buffering=1)  # vive enquanto o processo durar
    sys.stdout = sys.stdout or log
    sys.stderr = sys.stderr or log


def _notifier():
    from .windows import is_windows, notify_birthday
    if not is_windows():
        raise ValueError("--notify usa o toast nativo do Windows. Em outros sistemas, "
                         "mantenha a interface aberta ou use os lembretes do Google.")
    return notify_birthday


def _daemon(store, args):
    if args.interval < 60:
        raise ValueError("O intervalo mínimo é de 60 segundos.")
    notify = _notifier() if args.notify else None
    _windowless_log(store)
    from .reminders import deliver, webhook
    next_sync = 0.0

    def attempt(label, work):
        try:
            work()
        except Exception as exc:
            # Não registrar tokens, payloads, nomes ou mensagens de respostas remotas.
            print(f"{label}: falha temporária ({type(exc).__name__}); "
                  "nova tentativa no próximo ciclo.", file=sys.stderr, flush=True)

    def remote():
        from .cloud import connected, sync_all
        if connected(store):
            print(date.today(), sync_all(store), flush=True)

    while True:
        if time.monotonic() >= next_sync:
            next_sync = time.monotonic() + args.interval
            attempt("Sincronização", remote)
            if args.hook:
                attempt("Hook", lambda: deliver(store, webhook, "webhook"))
        if notify:
            # Mesmo canal da interface: a pessoa recebe um único aviso por dia.
            attempt("Notificação", lambda: deliver(store, notify, "desktop"))
        if args.once:
            return
        # Com notificações, verifica a virada do dia a cada minuto; a rede segue o intervalo.
        time.sleep(60 if notify else args.interval)


def _autostart(store, action):
    from . import windows
    if not windows.is_windows():
        raise ValueError("Início automático integrado só no Windows nesta versão. "
                         "Veja docs/AUTOMATION.md para systemd e LaunchAgent.")
    if action == "enable":
        print(windows.enable_autostart(store.path))
        print("O Lembra vai iniciar em segundo plano quando você entrar no Windows.")
    elif action == "disable":
        removed = windows.disable_autostart()
        print("Início automático removido." if removed else "Início automático já estava desligado.")
    else:
        command = windows.autostart_status()
        print(command if command else "Início automático desligado.")


def main(argv=None):
    _utf8_streams()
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
    gui_parser = commands.add_parser("gui", help="Abrir a janela (padrão sem comando)")
    gui_parser.add_argument("--self-test", action="store_true",
                            help="Abrir, percorrer a janela com dados temporários e sair")
    commands.add_parser("sync", help="Sincronizar todas as agendas conectadas")
    disconnect = commands.add_parser("disconnect", help="Remover o login de uma agenda")
    disconnect.add_argument("provider", nargs="?", default="google", choices=["google", "microsoft"])
    login = commands.add_parser("connect-google", help="Entrar com Google pelo navegador")
    login.add_argument("client_json", type=Path, nargs="?",
                       help="Opcional: JSON do seu próprio app OAuth (opção avançada)")
    commands.add_parser("connect-microsoft", help="Entrar com Microsoft (Outlook) pelo navegador")
    daemon = commands.add_parser("daemon", help="Sincronização, hooks e avisos em segundo plano")
    daemon.add_argument("--interval", type=int, default=900)
    daemon.add_argument("--hook", action="store_true", help="Enviar aniversários ao hook configurado")
    daemon.add_argument("--notify", action="store_true",
                        help="Exibir notificações nativas do Windows sem a janela aberta")
    daemon.add_argument("--once", action="store_true", help="Executar um único ciclo e sair")
    commands.add_parser("today")
    gift = commands.add_parser("presente", help="Sortear ideias de presente para alguém")
    gift.add_argument("id")
    gift.add_argument("--genero", choices=["f", "m", "nenhum"], help="Corrige a sugestão pelo nome")
    gift.add_argument("--relacao", choices=["familia", "amigo", "par", "trabalho"])
    gift.add_argument("--orcamento", choices=["ate50", "ate150", "ate300", "ate500"],
                      help="Até R$ 50, R$ 50 a 150, R$ 150 a 300 ou R$ 300 a 500")
    autostart = commands.add_parser("autostart", help="Windows: iniciar lembretes ao entrar na conta")
    autostart.add_argument("action", choices=["enable", "disable", "status"])
    commands.add_parser("notify-test", help="Windows: exibir uma notificação de teste")
    args = parser.parse_args(argv)
    store = Store(args.db)
    try:
        if args.command in (None, "gui"):
            try:
                from .ui import main as gui
            except ImportError as exc:
                raise RuntimeError("A interface gráfica precisa de GTK4, libadwaita e PyGObject "
                                   "(no Windows, pelo MSYS2 UCRT64). Os comandos do terminal "
                                   "funcionam sem eles: lembra --help") from exc
            gui(store, test=getattr(args, "self_test", False))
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
        elif args.command == "presente":
            from . import gifts
            person = next((p for p in store.all() if p.id == args.id), None)
            if not person:
                raise ValueError("Cadastro não encontrado.")
            profile = gifts.load_profile(store, person)
            gender = {"nenhum": ""}.get(args.genero, args.genero)
            gender = profile["gender"] if gender is None else gender
            relation = args.relacao or profile["relation"]
            budget = args.orcamento or profile["budget"]
            if args.genero or args.relacao or args.orcamento:
                gifts.save_profile(store, person, gender, relation, budget)
            result = gifts.suggest(person, gender, relation, budget)
            print(f"Ideias para {person.name} ({gifts.GENDERS[gender]}, "
                  f"{gifts.RELATIONS[relation]}, {gifts.BUDGETS[budget]}):")
            for idea in result["gifts"]:
                print(f"  • {idea.title}: {idea.detail}")
            print(f"Para o dia: {result['moment'].title}. {result['moment'].detail}")
            print(f"Mensagem: {result['message']}")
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
            from .google import connect
            print(connect(store, args.client_json))
        elif args.command == "connect-microsoft":
            from .microsoft import connect
            print(connect(store))
        elif args.command == "disconnect":
            if args.provider == "microsoft":
                from .microsoft import disconnect as remove_login
            else:
                from .google import disconnect as remove_login
            remove_login(store)
        elif args.command == "sync":
            from .cloud import connected, sync_all
            if not connected(store):
                raise RuntimeError("Nenhuma agenda conectada. Use connect-google ou connect-microsoft.")
            print(sync_all(store))
        elif args.command == "daemon":
            _daemon(store, args)
        elif args.command == "autostart":
            _autostart(store, args.action)
        elif args.command == "notify-test":
            from .windows import is_windows, show_toast
            if not is_windows():
                raise ValueError("notify-test usa o toast nativo do Windows.")
            show_toast("Lembra", "Notificações do Lembra funcionando neste computador.", "teste")
            print("Notificação enviada.")
    except KeyboardInterrupt:
        return
    except Exception as exc:
        print(f"Erro ({type(exc).__name__}): verifique os dados, as dependências e a conexão.",
              file=sys.stderr)
        if isinstance(exc, (ValueError, RuntimeError, ImportError)):
            print(str(exc), file=sys.stderr)
        raise SystemExit(1) from None
