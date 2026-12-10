# SPDX-License-Identifier: GPL-3.0-only
"""Interface nativa GTK4/libadwaita. Rede em thread, widgets apenas no main loop."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import gi

from . import __version__, windows
from .core import Birthday, upcoming
from .ical import export_calendar
from .reminders import deliver
from .store import Store
from .windows import is_windows, notify_birthday

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

APP_ID = "io.github.luskaedivinsky.Lembra"
ICON_DIR = Path(__file__).resolve().parent / "data"
# Ícones simbólicos usados pela janela; o autoteste confere que todos são desenhados.
ICONS = ("emblem-system-symbolic", "x-office-calendar-symbolic", "document-edit-symbolic",
         "user-trash-symbolic", "lembra-gift-symbolic")


class Application(Adw.Application):
    def __init__(self, store):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.store = store
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.busy = False
        self.window = None
        self.selected = None

    def do_startup(self):
        Adw.Application.do_startup(self)
        # Ícone empacotado junto do código: vale para pip, Flatpak e o executável do Windows.
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.IconTheme.get_for_display(display).add_search_path(str(ICON_DIR))
        Gtk.Window.set_default_icon_name(APP_ID)

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Adw.ApplicationWindow(application=self, title="Lembra",
                                            default_width=760, default_height=780)
        self.toasts = Adw.ToastOverlay()
        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title="Lembra", subtitle="Pessoas que importam"))
        settings = Gtk.Button(icon_name="emblem-system-symbolic", tooltip_text="Conexões e dados")
        settings.connect("clicked", self.settings)
        header.pack_end(settings)
        toolbar.add_top_bar(header)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        clamp = Adw.Clamp(maximum_size=680, tightening_threshold=520)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20,
                       margin_top=24, margin_bottom=24, margin_start=18, margin_end=18)
        hero = Gtk.Label(label="Um nome. Uma data. Um carinho.", wrap=True, xalign=0)
        hero.add_css_class("title-1")
        body.append(hero)
        intro = Gtk.Label(label="Guarde aniversários aqui e leve os lembretes para sua agenda.",
                          wrap=True, xalign=0)
        intro.add_css_class("dim-label")
        body.append(intro)
        form = Adw.PreferencesGroup(title="Novo aniversário", description="Só precisamos do nome e do dia/mês.")
        self.name_entry = Adw.EntryRow(title="Nome")
        self.date_entry = Adw.EntryRow(title="Data · DD/MM")
        form.add(self.name_entry)
        form.add(self.date_entry)
        body.append(form)
        actions = Gtk.Box(spacing=10)
        self.save_button = Gtk.Button(label="Adicionar aniversário")
        self.save_button.add_css_class("suggested-action")
        self.save_button.add_css_class("pill")
        self.save_button.connect("clicked", self.save)
        actions.append(self.save_button)
        cancel = Gtk.Button(label="Limpar")
        cancel.add_css_class("flat")
        cancel.connect("clicked", lambda *_: self.clear())
        actions.append(cancel)
        body.append(actions)
        self.status = Gtk.Label(label="Seus aniversários ficam salvos neste dispositivo.", wrap=True, xalign=0)
        self.status.add_css_class("dim-label")
        body.append(self.status)
        self.search = Gtk.SearchEntry(placeholder_text="Buscar uma pessoa…")
        self.search.connect("search-changed", lambda *_: self.refresh())
        body.append(self.search)
        self.people = Adw.PreferencesGroup(title="Próximos aniversários")
        body.append(self.people)
        self.rows = []
        self.empty = Gtk.Label(label="A lista começa com alguém especial. Adicione o primeiro nome.", wrap=True)
        body.append(self.empty)
        clamp.set_child(body)
        scroll.set_child(clamp)
        toolbar.set_content(scroll)
        self.toasts.set_child(toolbar)
        self.window.set_content(self.toasts)
        self.refresh()
        self.window.present()
        self.tick()
        GLib.timeout_add_seconds(60, self.tick)
        GLib.timeout_add_seconds(900, self.auto_sync)
        self.auto_sync()

    def toast(self, text):
        self.toasts.add_toast(Adw.Toast(title=text))

    def clear(self):
        self.selected = None
        self.name_entry.set_text("")
        self.date_entry.set_text("")
        self.save_button.set_label("Adicionar aniversário")

    def save(self, *_):
        try:
            day, month = map(int, self.date_entry.get_text().split("/"))
            name = self.name_entry.get_text().strip()
            person = Birthday(self.selected, name, day, month) if self.selected else Birthday.new(name, day, month)
            self.store.save(person)
        except ValueError:
            self.toast("Informe um nome e uma data válida no formato DD/MM.")
            return
        self.clear()
        self.refresh()
        self.toast("Aniversário salvo")
        self.auto_sync()

    def edit(self, person):
        self.selected = person.id
        self.name_entry.set_text(person.name)
        self.date_entry.set_text(f"{person.day:02}/{person.month:02}")
        self.save_button.set_label("Salvar alterações")
        self.name_entry.grab_focus()

    def remove(self, person):
        dialog = Adw.MessageDialog(transient_for=self.window, heading="Excluir aniversário?",
            body=f"{person.name} será removido daqui e da agenda do Lembra na próxima sincronização.")
        dialog.add_response("cancel", "Cancelar")
        dialog.add_response("delete", "Excluir")
        dialog.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")

        def response(_dialog, choice):
            if choice == "delete":
                self.store.delete(person.id)
                if self.selected == person.id:
                    self.clear()
                self.refresh()
                self.auto_sync()
        dialog.connect("response", response)
        dialog.present()

    def refresh(self):
        for row in self.rows:
            self.people.remove(row)
        self.rows.clear()
        query = self.search.get_text().casefold()
        today = date.today()
        for person, when in upcoming(self.store.all(), today):
            if query not in person.name.casefold():
                continue
            days = (when - today).days
            relative = "Hoje!" if days == 0 else "Amanhã" if days == 1 else f"Em {days} dias"
            row = Adw.ActionRow(title=GLib.markup_escape_text(person.name),
                subtitle=f"{person.day:02}/{person.month:02} · {relative}")
            icon = Gtk.Image(icon_name="x-office-calendar-symbolic")
            row.add_prefix(icon)
            for symbol, hint, callback in [
                ("lembra-gift-symbolic", "Ideias de presente", self.gift_ideas),
                ("document-edit-symbolic", "Editar", self.edit),
                ("user-trash-symbolic", "Excluir", self.remove),
            ]:
                button = Gtk.Button(icon_name=symbol, tooltip_text=hint, valign=Gtk.Align.CENTER)
                button.add_css_class("flat")
                button.connect("clicked", lambda _b, p=person, cb=callback: cb(p))
                row.add_suffix(button)
            self.people.add(row)
            self.rows.append(row)
        self.empty.set_visible(not self.rows)

    def announce(self, person, when):
        if is_windows():
            # GNotification não tem entrega real no Windows; usa o toast nativo.
            notify_birthday(person, when)
            return
        note = Gio.Notification.new("Hoje é dia de celebrar!")
        note.set_body(f"É aniversário de {person.name}.")
        self.send_notification("birthday-" + person.id, note)

    def tick(self):
        self.refresh()
        try:
            deliver(self.store, self.announce)
        except Exception as exc:
            # Uma exceção aqui removeria o timer do GLib e os avisos parariam até reabrir.
            self.status.set_label(f"Não foi possível exibir a notificação ({type(exc).__name__}). "
                                  "Nova tentativa em 1 minuto.")
        return True

    def background(self, work, success="Agenda atualizada", after=None):
        if self.busy:
            self.toast("Uma sincronização já está em andamento.")
            return
        self.busy = True
        self.status.set_label("Conectando à agenda…")
        future = self.pool.submit(work)

        def finish():
            self.busy = False
            try:
                future.result()
                self.status.set_label(success)
                self.toast(success)
            except Exception as exc:
                kind = type(exc).__name__
                if isinstance(exc, ModuleNotFoundError) and exc.name:
                    kind = f"componente ausente: {exc.name}"
                self.status.set_label(f"Não foi possível conectar ({kind}). Seus dados locais estão salvos.")
                detail = str(exc) if isinstance(exc, RuntimeError) else ""
                if isinstance(exc, ImportError):
                    detail = "Falta um componente neste pacote do Lembra. Avise o projeto."
                self.toast(detail or "Confira a conexão, o login da conta e o cofre de senhas.")
            if after:
                after()
            return False
        future.add_done_callback(lambda _f: GLib.idle_add(finish))

    def auto_sync(self):
        from .cloud import connected, sync_all
        if connected(self.store) and not self.busy:
            self.background(lambda: sync_all(self.store))
        return True

    def gift_ideas(self, person):
        """Janela de dicas: perfil editável, três presentes, uma ideia para o dia e mensagem."""
        from . import gifts
        profile = gifts.load_profile(self.store, person)
        window = Adw.Window(transient_for=self.window, modal=True, title="Ideias de presente",
                            default_width=480, default_height=720)
        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title="Ideias de presente", subtitle=person.name))
        toolbar.add_top_bar(header)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=18,
                       margin_bottom=18, margin_start=12, margin_end=12)
        self._chip_style()
        chosen = {key: profile[key] for key in ("gender", "relation", "budget")}
        chips = {}
        hint = Gtk.Label(label="Sugerido pelo nome. Pode mudar.", xalign=0,
                         visible=profile["suggested"])
        hint.add_css_class("dim-label")
        hint.add_css_class("caption")
        for key, title, options in [("gender", "Tratamento", gifts.GENDERS),
                                    ("relation", "Relação", gifts.RELATIONS),
                                    ("budget", "Quanto gastar", gifts.BUDGETS)]:
            section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            heading = Gtk.Label(label=title, xalign=0)
            heading.add_css_class("heading")
            section.append(heading)
            # Botões sempre à vista, como os chips do Android: um toque troca a escolha.
            if hasattr(Adw, "WrapBox"):  # libadwaita 1.7+: quebra a linha como texto
                flow = Adw.WrapBox(child_spacing=8, line_spacing=8)
            else:
                flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, column_spacing=8,
                                   row_spacing=8, max_children_per_line=6)
            group = None
            chips[key] = {}
            for value, label in options.items():
                button = Gtk.ToggleButton(label=label, active=value == chosen[key],
                                          halign=Gtk.Align.START)
                button.add_css_class("lembra-chip")
                if group:
                    button.set_group(group)
                group = group or button
                flow.append(button)
                chips[key][value] = button
            section.append(flow)
            if key == "gender":
                section.append(hint)
            body.append(section)
        ideas = Adw.PreferencesGroup(title="Presentes")
        moment = Adw.PreferencesGroup(title="Para tornar o dia especial")
        message = Adw.PreferencesGroup(title="Mensagem")
        for group in (ideas, moment, message):
            body.append(group)
        rows = []
        message_label = Gtk.Label(wrap=True, xalign=0, selectable=True, margin_top=12,
                                  margin_bottom=12, margin_start=12, margin_end=12)
        frame = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        frame.add_css_class("boxed-list")
        frame.append(message_label)
        message.add(frame)
        copy = Gtk.Button(label="Copiar", tooltip_text="Copiar mensagem", valign=Gtk.Align.CENTER)
        copy.add_css_class("flat")
        message.set_header_suffix(copy)

        def shuffle(*_):
            for group, row in rows:
                group.remove(row)
            rows.clear()
            result = gifts.suggest(person, chosen["gender"], chosen["relation"], chosen["budget"])
            for idea, group in [*((i, ideas) for i in result["gifts"]), (result["moment"], moment)]:
                row = Adw.ActionRow(title=GLib.markup_escape_text(idea.title),
                                    subtitle=GLib.markup_escape_text(idea.detail))
                row.set_subtitle_lines(0)
                group.add(row)
                rows.append((group, row))
            message_label.set_label(result["message"])
            window.ideas = [row for _group, row in rows]

        def changed(button, key, value):
            if not button.get_active() or chosen[key] == value:
                return
            chosen[key] = value
            gifts.save_profile(self.store, person, chosen["gender"], chosen["relation"],
                               chosen["budget"])
            hint.set_visible(False)
            shuffle()

        for key, buttons in chips.items():
            for value, button in buttons.items():
                button.connect("toggled", changed, key, value)

        def choose(key, value):
            chips[key][value].set_active(True)

        copy.connect("clicked", lambda *_: (self.window.get_clipboard().set(message_label.get_label()),
                                            self.toast("Mensagem copiada")))
        again = Gtk.Button(label="Sortear outras ideias", halign=Gtk.Align.CENTER)
        again.add_css_class("suggested-action")
        again.add_css_class("pill")
        again.connect("clicked", shuffle)
        body.append(again)
        note = Gtk.Label(label="As ideias são geradas neste computador. Nenhum nome é enviado "
                         "para a internet.", wrap=True, xalign=0.5)
        note.add_css_class("dim-label")
        note.add_css_class("caption")
        body.append(note)
        shuffle()
        clamp = Adw.Clamp(maximum_size=560, child=body)
        toolbar.set_content(Gtk.ScrolledWindow(child=clamp, hscrollbar_policy=Gtk.PolicyType.NEVER))
        window.set_content(toolbar)
        window.shuffle = shuffle
        window.choose = choose
        self.gift_window = window
        window.present()
        return window

    def _chip_style(self):
        if getattr(self, "_chips_styled", False):
            return
        css = Gtk.CssProvider()
        rules = (
            ".lembra-chip { border-radius: 999px; padding: 4px 14px; min-height: 0;"
            " background: none; box-shadow: inset 0 0 0 1px alpha(currentColor, 0.25); }"
            ".lembra-chip:hover { background-color: alpha(currentColor, 0.06); }"
            ".lembra-chip:checked { background-color: alpha(@accent_bg_color, 0.18);"
            " color: @accent_color; box-shadow: inset 0 0 0 1px alpha(@accent_bg_color, 0.45); }")
        if hasattr(css, "load_from_string"):  # GTK 4.12+
            css.load_from_string(rules)
        else:
            css.load_from_data(rules, -1)
        Gtk.StyleContext.add_provider_for_display(self.window.get_display(), css,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self._chips_styled = True

    def choose_file(self, title, save, callback, filename=None):
        dialog = Gtk.FileChooserNative(title=title, transient_for=self.window,
            action=Gtk.FileChooserAction.SAVE if save else Gtk.FileChooserAction.OPEN,
            accept_label="Salvar" if save else "Abrir", cancel_label="Cancelar")
        if filename:
            dialog.set_current_name(filename)

        def response(chooser, result):
            if result == Gtk.ResponseType.ACCEPT:
                path = chooser.get_file().get_path()
                try:
                    if not path:
                        raise ValueError("Selecione um arquivo local.")
                    callback(Path(path))
                except Exception as exc:
                    self.toast(f"Operação não concluída: {type(exc).__name__}")
            chooser.destroy()
        dialog.connect("response", response)
        dialog.show()

    def settings(self, *_):
        window = Adw.PreferencesWindow(transient_for=self.window, modal=True, title="Conexões e dados")
        page = Adw.PreferencesPage()
        window.add(page)
        connections = Adw.PreferencesGroup(title="Agendas na nuvem",
            description="Entre com sua conta pelo navegador. O Lembra cria uma agenda própria, e os "
                        "lembretes chegam ao celular (inclusive Samsung Calendar) e ao Outlook.")
        page.add(connections)

        def action(group, title, subtitle, label, callback):
            row = Adw.ActionRow(title=title, subtitle=subtitle)
            button = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
            button.connect("clicked", lambda *_: callback())
            row.add_suffix(button)
            group.add(row)
            return row, button

        from . import google, microsoft

        def state(name):
            on = bool(self.store.get(f"{name}_calendar_id")) and self.store.get(f"{name}_auto_sync", True)
            return on

        accounts = {}

        def refresh_accounts():
            for name, (row, button, module, label) in accounts.items():
                if state(name):
                    who = self.store.get(f"{name}_account") or "conta conectada"
                    row.set_subtitle(f"Conectado: {who}")
                    button.set_label("Desconectar")
                    button.set_sensitive(True)
                elif module.available():
                    row.set_subtitle(f"Entrar com sua conta {label} pelo navegador.")
                    button.set_label("Entrar")
                    button.set_sensitive(True)
                else:
                    row.set_subtitle("Login ainda não configurado nesta versão.")
                    button.set_label("Entrar")
                    button.set_sensitive(False)

        def toggle(name, module, label):
            if state(name):
                self.background(lambda: module.disconnect(self.store),
                                f"{label} desconectado; eventos preservados", refresh_accounts)
            else:
                self.status.set_label("Conclua o login na janela do navegador…")
                self.background(lambda: module.connect(self.store),
                                f"{label} conectado e atualizado", refresh_accounts)

        for name, module, title, label in [
            ("google", google, "Google Agenda", "Google"),
            ("microsoft", microsoft, "Outlook e Microsoft 365", "Microsoft"),
        ]:
            row, button = action(connections, title, "", "Entrar",
                                 lambda n=name, m=module, lb=label: toggle(n, m, lb))
            accounts[name] = (row, button, module, label)
        refresh_accounts()
        action(connections, "Sincronizar agora",
               "O Lembra é a origem dos aniversários. Alterações feitas na agenda serão substituídas.",
               "Sincronizar", self.auto_sync)
        self.accounts = accounts

        def connect_file(path):
            self.background(lambda: google.connect(self.store, path),
                            "Google conectado e atualizado", refresh_accounts)

        advanced = Adw.PreferencesGroup(title="Avançado",
            description="Para quem prefere usar o próprio app OAuth do Google Cloud.")
        page.add(advanced)
        action(advanced, "Google com meu app OAuth", "Selecione o JSON do tipo Aplicativo para computador.",
               "Escolher JSON", lambda: self.choose_file("Credenciais OAuth Google", False, connect_file))
        files = Adw.PreferencesGroup(title="Seus dados",
            description="ICS é uma cópia para importar em Outlook, Apple Calendar e outras agendas.")
        page.add(files)

        def export(path):
            path.write_bytes(export_calendar(self.store.all()).encode("utf-8"))
            self.toast("Calendário exportado")

        def restore(path):
            count = self.store.restore(path)
            self.refresh()
            self.toast(f"{count} cadastro(s) restaurado(s)")
            self.auto_sync()
        action(files, "Exportar calendário", "Importar ICS não mantém sincronização automática.", "Exportar",
               lambda: self.choose_file("Exportar calendário", True, export, "aniversarios.ics"))
        action(files, "Backup portável", "Nomes e datas, sem credenciais.", "Salvar",
               lambda: self.choose_file("Backup", True, self.store.backup, "lembra-backup.json"))
        action(files, "Restaurar backup", "Mescla por identificador; substitui cadastros com o mesmo ID.", "Abrir",
               lambda: self.choose_file("Restaurar backup", False, restore))
        if is_windows():
            page.add(self.background_group())
        info = Adw.PreferencesGroup(title=f"Lembra {__version__} · GPLv3",
            description="29/02 é lembrado em 28/02 nos anos comuns. Notificações locais exigem o app aberto e uma sessão compatível.")
        page.add(info)
        self.settings_window = window
        window.present()

    def background_group(self):
        """Windows: liga o aviso com o app fechado sem precisar do terminal."""
        group = Adw.PreferencesGroup(title="Avisos no Windows",
            description="Notificações nativas do Windows, também com a janela fechada.")
        switch = Adw.SwitchRow(title="Avisar com o Lembra fechado",
            subtitle="Inicia em segundo plano quando você entra no Windows. Não precisa de administrador.")
        switch.set_active(bool(windows.autostart_status()))

        def toggled(row, _param):
            try:
                if row.get_active():
                    command = windows.enable_autostart(self.store.path)
                    # Começa agora, sem esperar o próximo login.
                    subprocess.Popen(command, close_fds=True, creationflags=(
                        windows.CREATE_NO_WINDOW | 0x00000008 | 0x00000200))
                    self.toast("Avisos em segundo plano ligados")
                else:
                    windows.disable_autostart()
                    self.toast("Não vai mais iniciar com o Windows")
            except Exception as exc:
                self.toast(f"Não foi possível alterar ({type(exc).__name__})")
        switch.connect("notify::active", toggled)
        group.add(switch)
        test = Adw.ActionRow(title="Testar notificação",
            subtitle="Se nada aparecer, confira Configurações → Sistema → Notificações.")
        button = Gtk.Button(label="Testar", valign=Gtk.Align.CENTER)

        def try_toast(*_):
            try:
                windows.show_toast("Lembra", "Notificações do Lembra funcionando neste computador.", "teste")
            except Exception as exc:
                self.toast(f"O Windows recusou a notificação ({type(exc).__name__})")
        button.connect("clicked", try_toast)
        test.add_suffix(button)
        group.add(test)
        self.background_switch = switch
        return group


def _icon_pixels(window, name):
    theme = Gtk.IconTheme.get_for_display(window.get_display())
    paintable = theme.lookup_icon(name, None, 32, 1, Gtk.TextDirection.NONE, 0)
    snapshot = Gtk.Snapshot()
    paintable.snapshot(snapshot, 32, 32)
    node = snapshot.to_node()
    if node is None:
        return None
    return window.get_renderer().render_texture(node, None).save_to_png_bytes().get_data()


def _renders(window, name):
    pixels = _icon_pixels(window, name)
    return pixels is not None and pixels != _icon_pixels(window, "image-missing")


def self_test(app):
    """Percorre a janela real: cadastro, edição, busca, configurações e ícone.

    Usado pelo teste em Xvfb e pelos executáveis empacotados (lembra gui --self-test),
    que não têm terminal para mostrar erros: o resultado sai no código de saída.
    """
    failures = []

    def exercise():
        try:
            assert app.window is not None, "janela não abriu"
            app.name_entry.set_text("Pessoa de teste")
            app.date_entry.set_text("29/02")
            app.save()
            assert len(app.store.all()) == 1, "cadastro não salvo"
            app.edit(app.store.all()[0])
            app.name_entry.set_text("Pessoa editada")
            app.save()
            assert app.store.all()[0].name == "Pessoa editada", "edição não salva"
            app.search.set_text("editada")
            app.refresh()
            assert len(app.rows) == 1, "busca não encontrou"
            person = app.store.all()[0]
            gift = app.gift_ideas(person)
            assert len(gift.ideas) >= 5, "dicas de presente vazias"
            gift.shuffle()
            gift.choose("budget", "ate500")
            gift.choose("relation", "trabalho")
            from .gifts import load_profile
            saved = load_profile(app.store, person)
            assert (saved["budget"], saved["relation"]) == ("ate500", "trabalho"), "escolha não salva"
            assert len(gift.ideas) >= 5, "dicas da faixa até R$ 500 vazias"
            gift.close()
            app.settings()
            assert app.settings_window is not None, "configurações não abriram"
            assert set(app.accounts) == {"google", "microsoft"}, "agendas na nuvem ausentes"
            theme = Gtk.IconTheme.get_for_display(app.window.get_display())
            assert theme.has_icon(APP_ID), "ícone do app não encontrado"
            # Existir no tema não basta: sem o leitor de SVG o GTK desenha "imagem faltando".
            broken = [name for name in (APP_ID, *ICONS) if not _renders(app.window, name)]
            assert not broken, f"ícones sem desenho: {', '.join(broken)}"
            app.tick()
            # Pacotes prontos (exe, Flatpak) precisam levar tudo que o login usa.
            if getattr(sys, "frozen", False) or os.environ.get("LEMBRA_SELFTEST_LOGIN") == "1":
                from .diagnostics import login_stack
                problems = login_stack()
                assert not problems, "login incompleto: " + "; ".join(problems)
        except Exception as exc:
            failures.append(exc)
        finally:
            app.quit()
        return False

    GLib.timeout_add_seconds(2, exercise)
    app.run([])
    return failures


def _windows_identity():
    # Agrupa a janela com o atalho do Menu Iniciar e com os toasts do mesmo app.
    if is_windows():
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except (AttributeError, OSError):
            pass


def main(store=None, test=False):
    GLib.set_application_name("Lembra")
    _windows_identity()
    if not test:
        Application(store or Store()).run([])
        return
    import tempfile
    with tempfile.TemporaryDirectory() as directory:
        failures = self_test(Application(Store(Path(directory) / "self-test.sqlite3")))
    lines = [f"Autoteste falhou: {type(f).__name__}: {f}" for f in failures]
    for line in lines:
        print(line, file=sys.stderr)
    # Executáveis de janela não têm terminal: a CI lê o resultado deste arquivo.
    log = os.environ.get("LEMBRA_SELFTEST_LOG")
    if log:
        Path(log).write_text("\n".join(lines or ["Autoteste passou."]) + "\n", encoding="utf-8")
    raise SystemExit(1 if failures else 0)
