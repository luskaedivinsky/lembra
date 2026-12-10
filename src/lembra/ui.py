# SPDX-License-Identifier: GPL-3.0-only
"""Interface nativa GTK4/libadwaita. Rede em thread, widgets apenas no main loop."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import gi

from .core import Birthday, upcoming
from .ical import export_calendar
from .reminders import deliver
from .store import Store
from .windows import is_windows, notify_birthday

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

APP_ID = "io.github.luskaedivinsky.Lembra"


class Application(Adw.Application):
    def __init__(self, store):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.store = store
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.busy = False
        self.window = None
        self.selected = None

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

    def background(self, work, success="Agenda atualizada"):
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
                self.status.set_label(f"Não foi possível conectar ({type(exc).__name__}). Seus dados locais estão salvos.")
                self.toast("Confira a conexão, as credenciais OAuth e o cofre de senhas.")
            return False
        future.add_done_callback(lambda _f: GLib.idle_add(finish))

    def auto_sync(self):
        if self.store.get("google_calendar_id") and self.store.get("google_auto_sync", True) and not self.busy:
            from .google import sync
            self.background(lambda: sync(self.store))
        return True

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
        connections = Adw.PreferencesGroup(title="Google Agenda",
            description="Cria uma agenda própria. O Samsung Calendar pode exibi-la pela sua conta Google.")
        page.add(connections)

        def action(group, title, subtitle, label, callback):
            row = Adw.ActionRow(title=title, subtitle=subtitle)
            button = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
            button.connect("clicked", lambda *_: callback())
            row.add_suffix(button)
            group.add(row)

        def connect_file(path):
            from .google import service_for, sync
            self.background(lambda: sync(self.store, service_for(self.store, path, True)), "Google conectado e atualizado")

        def disconnect():
            from .google import disconnect as revoke_local
            def work():
                revoke_local(self.store)
                self.store.set("google_auto_sync", False)
            self.background(work, "Credenciais locais removidas; eventos preservados")

        action(connections, "Conectar conta", "Selecione o JSON OAuth do tipo Aplicativo para computador.",
               "Conectar", lambda: self.choose_file("Credenciais OAuth Google", False, connect_file))
        action(connections, "Atualizar agenda", "O Lembra é a origem dos aniversários. Alterações remotas serão substituídas.",
               "Sincronizar", self.auto_sync)
        action(connections, "Desconectar", "Remove o token do cofre. Revogue o acesso também na conta Google.",
               "Desconectar", disconnect)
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
        info = Adw.PreferencesGroup(title="Lembra 0.1.0 · GPLv3",
            description="29/02 é lembrado em 28/02 nos anos comuns. Notificações locais exigem o app aberto e uma sessão compatível.")
        page.add(info)
        window.present()


def main(store=None):
    GLib.set_application_name("Lembra")
    Application(store or Store()).run([])
