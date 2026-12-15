#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 DDDIGITAL
"""FFold: trascina cartelle, file o dischi e clicca un'icona."""
import os
import sys
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GLib, GObject, Gtk, Pango

import core
import scene

CSS = b"""
window.ffold {
  color: white;
  background-color: #0b0918;
  background-image:
    radial-gradient(circle at 27% 33%, alpha(#6d3bff, 0.50), transparent 42%),
    radial-gradient(circle at 76% 68%, alpha(#ff2d87, 0.30), transparent 42%),
    radial-gradient(circle at 75% 16%, alpha(#17c7d6, 0.26), transparent 32%),
    linear-gradient(#171233, #07060f);
}
.ffold headerbar { background: transparent; box-shadow: none; }
.ffold gridview, .ffold scrolledwindow { background: transparent; }
.drawer { background: alpha(white, 0.07); border: 1px solid alpha(white, 0.14);
          border-radius: 30px 30px 0 0; padding: 8px 18px 0; }
.handle { background: alpha(white, 0.3); border-radius: 3px; min-width: 64px; min-height: 5px; }
.hero { font-size: 34px; font-weight: 800; letter-spacing: -0.4px; }
.big-button { background: white; color: #1b1340; border-radius: 26px; padding: 12px 34px; font-weight: 700; }
.big-button:hover { background: #ece7ff; }
.big-button:active { transform: scale(0.97); }
@keyframes rise { from { opacity: 0; transform: translateY(28px) scale(0.94); } to { opacity: 1; transform: none; } }
@keyframes pop { from { opacity: 0; transform: scale(0.55); } 70% { opacity: 1; transform: scale(1.04); } to { transform: none; } }
.intro-hero { animation: pop 700ms cubic-bezier(0.22, 1, 0.36, 1) 80ms backwards; }
.intro-1 { animation: rise 500ms cubic-bezier(0.22, 1, 0.36, 1) 320ms backwards; }
.intro-2 { animation: rise 500ms cubic-bezier(0.22, 1, 0.36, 1) 420ms backwards; }
.intro-3 { animation: rise 500ms cubic-bezier(0.22, 1, 0.36, 1) 540ms backwards; }
.hero-image { transition: transform 220ms cubic-bezier(0.22, 1, 0.36, 1); }
.armed .hero-image { transform: scale(1.12); }
.ghost-button { background: alpha(white, 0.12); border-radius: 22px; padding: 9px 22px; font-weight: 700; }
.ghost-button:hover { background: alpha(white, 0.2); }
.link-cta { color: #b9a4ff; }
.drop-notice { background: #241c46; border: 1px solid #8f6bff; border-radius: 26px; padding: 12px 22px; font-weight: 700; }
.tile { padding: 8px; border-radius: 18px; transition: background 120ms; }
.tile:hover { background: alpha(#7c5cff, 0.34); }
.star { min-width: 26px; min-height: 26px; padding: 0; }
"""
HERO = "Lascia qui una cartella"
BUNDLED = Path(__file__).parent / "IconSet"
SORTS = [("recent", "Aggiunte di recente"), ("name", "Nome"), ("usage", "Più usate")]


class Item(GObject.Object):
    def __init__(self, data):
        super().__init__()
        self.data = data


def picture(path, size):
    image = Gtk.Image(pixel_size=size)
    set_picture(image, path, size)
    return image


def set_picture(image, path, size):
    try:
        pix = GdkPixbuf.Pixbuf.new_from_file_at_size(str(path), size * 2, size * 2)
        image.set_from_paintable(Gdk.Texture.new_for_pixbuf(pix))
    except GLib.Error:
        image.set_from_icon_name("image-missing")


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="FFold", default_width=1180, default_height=800,
                         css_classes=["ffold"])
        self.set_size_request(760, 620)
        self.library = core.Library()
        self.targets = []
        self.undo, self.redo, self.removed = [], [], None
        self.custom, self.is_dir, self.ticket = None, True, 0
        self.busy = False

        self.pages = Gtk.Stack(transition_type=Gtk.StackTransitionType.OVER_UP_DOWN,
                               transition_duration=350, vexpand=True)
        self.pages.add_named(self.build_home(), "home")
        self.pages.add_named(self.build_drawer(), "drawer")
        view = Adw.ToolbarView()
        view.add_top_bar(self.build_header())
        view.set_content(self.pages)
        self.toasts = Adw.ToastOverlay(child=view)
        self.set_content(self.toasts)
        self.accept_drop(view, library_only=False)

        escape = Gtk.ShortcutController()
        escape.add_shortcut(Gtk.Shortcut.new(
            Gtk.ShortcutTrigger.parse_string("Escape"),
            Gtk.CallbackAction.new(lambda *_: (self.go_home(), True)[1])))
        self.add_controller(escape)

        for name, callback, keys in (
                ("open", self.choose_targets, "<Ctrl>o"), ("import", self.choose_icons, "<Ctrl>i"),
                ("restore", self.restore, "<Ctrl><Shift>r"), ("undo", self.do_undo, "<Ctrl>z"),
                ("redo", self.do_redo, "<Ctrl><Shift>z")):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda *_, f=callback: f())
            self.add_action(action)
            app.set_accels_for_action("win." + name, [keys])

        self.refresh_target()
        self.refresh_library()
        self.refresh_sky()

    # ---- interfaccia ------------------------------------------------------
    def popover_button(self, label, options, **props):
        button = Gtk.MenuButton(label=label, **props)
        menu = Gtk.Popover()
        box = Gtk.Box(orientation=1, spacing=4)
        for text, callback in options:
            entry = Gtk.Button(label=text, css_classes=["flat"])
            entry.connect("clicked", lambda _b, f=callback: (menu.popdown(), f()))
            box.append(entry)
        menu.set_child(box)
        button.set_popover(menu)
        return button

    def add_button(self):
        return self.popover_button("＋ Icone", [
            ("Immagini", lambda: self.choose_icons(False)),
            ("Una cartella di icone", lambda: self.choose_icons(True)),
            ("Le 140 icone FFold", self.import_bundled)])

    def build_header(self):
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title="FFold"))
        self.back = Gtk.Button(icon_name="go-home-symbolic", tooltip_text="Inizio (Esc)")
        self.back.connect("clicked", lambda _b: self.go_home())
        header.pack_start(self.back)
        self.recents = Gtk.MenuButton(label="Recenti")
        header.pack_end(self.recents)
        header.pack_end(self.add_button())
        return header

    def build_home(self):
        overlay = Gtk.Overlay()
        self.sky = scene.Constellation()
        overlay.set_child(self.sky)
        box = Gtk.Box(orientation=1, spacing=10, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.home_box = box
        stage = Gtk.Box(halign=Gtk.Align.CENTER, css_classes=["intro-hero"])
        hero = Gtk.Image(pixel_size=300, css_classes=["hero-image"])
        hero.set_from_paintable(scene.folder_texture(258, 600))
        stage.append(hero)
        self.hero_title = Gtk.Label(label=HERO, css_classes=["hero", "intro-1"])
        subtitle = Gtk.Label(label="Poi le dai un volto nuovo in un clic.",
                             css_classes=["dim-label", "intro-2"])
        actions = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=14, css_classes=["intro-3"])
        choose = Gtk.Button(label="Scegli cartella", css_classes=["big-button"])
        choose.connect("clicked", lambda _b: self.choose_targets(True))
        actions.append(choose)
        self.add_icons_cta = Gtk.Button(label="＋ Aggiungi le tue icone", css_classes=["ghost-button"])
        self.add_icons_cta.connect("clicked", lambda _b: self.choose_icons(True))
        actions.append(self.add_icons_cta)
        other = Gtk.Button(label="oppure un file · Ctrl+O", halign=Gtk.Align.CENTER,
                           css_classes=["flat", "caption", "dim-label", "intro-3"])
        other.connect("clicked", lambda _b: self.choose_targets(False))
        self.set_cta = Gtk.Button(label="Oppure parti dalle 140 icone FFold", halign=Gtk.Align.CENTER,
                                  css_classes=["flat", "link-cta", "intro-3"])
        self.set_cta.connect("clicked", lambda _b: self.import_bundled())
        for widget in (stage, self.hero_title, subtitle, actions, self.set_cta, other):
            box.append(widget)
        overlay.add_overlay(box)
        credit = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin_bottom=12)
        credit.append(Gtk.Label(label="By", css_classes=["caption", "dim-label"]))
        # Gtk.Picture si allarga quanto può: la misura va fissata sull'immagine (2x per la nitidezza).
        mark = GdkPixbuf.Pixbuf.new_from_file_at_scale(
            str(Path(__file__).parent / "DDDigitalLockup.png"), -1, 36, True)
        picture_mark = Gtk.Image(pixel_size=mark.get_width() // 2)
        picture_mark.set_from_paintable(Gdk.Texture.new_for_pixbuf(mark))
        picture_mark.set_size_request(mark.get_width() // 2, 18)
        credit.append(picture_mark)
        overlay.add_overlay(credit)
        # L'entrata vale solo all'apertura: poi le classi si tolgono.
        entering = [(stage, "intro-hero"), (self.hero_title, "intro-1"), (subtitle, "intro-2"),
                    (actions, "intro-3"), (self.set_cta, "intro-3"), (other, "intro-3")]
        GLib.timeout_add(1400, lambda: [w.remove_css_class(c) for w, c in entering] and False)
        return overlay

    def arm(self, on):
        """Cosa sta per succedere: la cartella cresce mentre si trascina sopra."""
        if on:
            self.home_box.add_css_class("armed")
        else:
            self.home_box.remove_css_class("armed")
        self.hero_title.set_label("Rilascia!" if on else HERO)

    def build_drawer(self):
        page = Gtk.Box(orientation=1, spacing=10)
        stage = Gtk.Box(spacing=26, halign=Gtk.Align.CENTER)
        main = Gtk.Box(orientation=1, spacing=2)
        self.target_image = Gtk.Image(pixel_size=150)
        self.target_name = Gtk.Label(css_classes=["title-2"], max_width_chars=34,
                                     ellipsize=Pango.EllipsizeMode.MIDDLE)
        self.target_path = Gtk.Label(css_classes=["dim-label", "caption"], max_width_chars=50,
                                     ellipsize=Pango.EllipsizeMode.MIDDLE)
        for widget in (self.target_image, self.target_name, self.target_path):
            main.append(widget)
        stage.append(main)
        self.others = Gtk.Box(spacing=12, valign=Gtk.Align.CENTER)
        stage.append(self.others)
        page.append(stage)

        drawer = Gtk.Box(orientation=1, spacing=10, vexpand=True, css_classes=["drawer"],
                         margin_start=20, margin_end=20)
        drawer.append(Gtk.Box(css_classes=["handle"], halign=Gtk.Align.CENTER))
        bar = Gtk.Box(spacing=8)
        self.search = Gtk.SearchEntry(placeholder_text="Cerca", hexpand=True)
        self.search.connect("search-changed", lambda _e: self.refresh_library())
        self.sort = Gtk.DropDown.new_from_strings([label for _k, label in SORTS])
        self.sort.connect("notify::selected", lambda *_: self.refresh_library())
        self.favorites = Gtk.ToggleButton(label="Preferiti")
        self.favorites.connect("toggled", lambda _b: self.refresh_library())
        self.restore_button = Gtk.Button(label="Ripristina", action_name="win.restore",
                                         tooltip_text="Rimette l'icona originale")
        undo = Gtk.Button(icon_name="edit-undo-symbolic", action_name="win.undo",
                          tooltip_text="Annulla (Ctrl+Z)")
        for widget in (self.search, self.sort, self.favorites, self.restore_button, undo):
            bar.append(widget)
        drawer.append(bar)

        self.store = Gio.ListStore(item_type=Item)
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self.setup_tile)
        factory.connect("bind", self.bind_tile)
        grid = Gtk.GridView(model=Gtk.NoSelection(model=self.store), factory=factory,
                            max_columns=16, min_columns=3, single_click_activate=True)
        grid.connect("activate", lambda _g, pos: self.apply(self.store.get_item(pos).data))
        self.stack = Gtk.Stack(vexpand=True)
        self.stack.add_named(Gtk.ScrolledWindow(child=grid), "grid")
        self.empty = Adw.StatusPage(icon_name="folder-pictures-symbolic")
        self.empty_cta = Gtk.Button(label="＋ Aggiungi una cartella di icone",
                                    css_classes=["big-button"], halign=Gtk.Align.CENTER)
        self.empty_cta.connect("clicked", lambda _b: self.choose_icons(True))
        self.empty.set_child(self.empty_cta)
        self.stack.add_named(self.empty, "empty")
        drawer.append(self.stack)
        notice = Gtk.Label(label="Rilascia per aggiungere alla libreria", css_classes=["drop-notice"],
                           halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER,
                           visible=False, can_target=False)
        overlay = Gtk.Overlay(child=drawer, vexpand=True)
        overlay.add_overlay(notice)
        page.append(overlay)
        drop = self.accept_drop(drawer, library_only=True)
        drop.connect("enter", lambda *_: (notice.set_visible(True), Gdk.DragAction.COPY)[1])
        drop.connect("leave", lambda *_: notice.set_visible(False))
        return page

    def setup_tile(self, _factory, cell):
        box = Gtk.Box(orientation=1, spacing=6, css_classes=["tile"])
        overlay = Gtk.Overlay()
        box.image = Gtk.Image(pixel_size=96)
        overlay.set_child(box.image)
        box.star = Gtk.Button(css_classes=["flat", "circular", "star"],
                              halign=Gtk.Align.END, valign=Gtk.Align.START,
                              tooltip_text="Preferito")
        box.star.connect("clicked", lambda _b: self.toggle_favorite(box.item))
        overlay.add_overlay(box.star)
        box.label = Gtk.Label(wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, lines=2,
                              ellipsize=Pango.EllipsizeMode.END, justify=Gtk.Justification.CENTER,
                              width_chars=14, max_width_chars=14, css_classes=["caption"])
        box.append(overlay)
        box.append(box.label)
        click = Gtk.GestureClick(button=Gdk.BUTTON_SECONDARY)
        click.connect("pressed", lambda *_: self.tile_menu(box))
        box.add_controller(click)
        hover = Gtk.EventControllerMotion()
        hover.connect("enter", lambda *_: set_picture(
            self.target_image, self.library.path(box.item), 150))
        hover.connect("leave", lambda *_: self.show_target_icon())
        box.add_controller(hover)
        cell.set_child(box)

    def bind_tile(self, _factory, cell):
        box, item = cell.get_child(), cell.get_item().data
        box.item = item
        box.label.set_text(item["name"])
        box.set_tooltip_text(item["name"])
        box.star.set_icon_name("starred-symbolic" if item["favorite"] else "non-starred-symbolic")
        set_picture(box.image, self.library.path(item), 96)

    def tile_menu(self, box):
        popover = Gtk.Popover()
        options = Gtk.Box(orientation=1, spacing=2)
        item = box.item
        for label, action in (
                ("Applica al bersaglio", self.apply), ("Anteprima", self.preview),
                ("Copia icona", self.copy), ("Esporta PNG…", lambda i: self.export(i, "png")),
                ("Esporta ICNS…", lambda i: self.export(i, "icns")),
                ("Aggiungi o togli dai preferiti", self.toggle_favorite),
                ("Rinomina…", self.rename), ("Elimina dalla libreria", self.confirm_delete)):
            button = Gtk.Button(label=label, css_classes=["flat"])
            button.connect("clicked", lambda _b, f=action: (popover.popdown(), f(item)))
            options.append(button)
        popover.set_child(options)
        popover.set_parent(box)
        popover.connect("closed", lambda p: GLib.idle_add(p.unparent))
        popover.popup()

    def ask(self, heading, body, accept, callback, child=None, destructive=False):
        dialog = Adw.AlertDialog(heading=heading, body=body)
        dialog.add_response("no", "Annulla" if destructive or accept == "Salva" else "Chiudi")
        dialog.add_response("yes", accept)
        dialog.set_response_appearance("yes", Adw.ResponseAppearance.DESTRUCTIVE if destructive
                                       else Adw.ResponseAppearance.SUGGESTED)
        if child:
            dialog.set_extra_child(child)
        dialog.connect("response", lambda _d, answer: callback() if answer == "yes" else None)
        dialog.present(self)

    def preview(self, item):
        uses = item["uses"]
        line = "Mai applicata" if not uses else "Applicata 1 volta" if uses == 1 else f"Applicata {uses} volte"
        self.ask(item["name"], line, "Applica", lambda: self.apply(item),
                 child=picture(self.library.path(item), 256))

    def rename(self, item):
        entry = Gtk.Entry(text=item["name"], activates_default=True)

        def save():
            self.library.rename(item, entry.get_text())
            self.refresh_library()

        self.ask("Rinomina icona", "", "Salva", save, child=entry)

    def confirm_delete(self, item):
        self.ask("Eliminare l'icona?", f"«{item['name']}» verrà spostata nel Cestino.", "Elimina",
                 lambda: self.delete(item), destructive=True)

    def copy(self, item):
        try:
            data = core.normalized_png(self.library.path(item), canvas=1024)
            self.get_clipboard().set(Gdk.Texture.new_from_bytes(GLib.Bytes.new(data)))
        except (OSError, ValueError, GLib.Error) as error:
            self.toast(f"Errore: {error}")
            return
        self.toast("Icona copiata")

    def export(self, item, extension):
        dialog = Gtk.FileDialog(title="Esporta icona", initial_name=f"{item['name']}.{extension}")

        def finish(dialog, result):
            try:
                destination = dialog.save_finish(result).get_path()
            except GLib.Error:
                return  # annullato
            self.background(lambda: self.library.export(item, destination),
                            lambda _r: self.toast(f"Icona esportata come {extension.upper()}"))

        dialog.save(self, None, finish)

    def accept_drop(self, widget, library_only):
        drop = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop.connect("drop", lambda _t, value, *_: self.dropped(
            [f.get_path() for f in value.get_files() if f.get_path()], library_only))
        if not library_only:
            drop.connect("enter", lambda *_: (self.arm(True), Gdk.DragAction.COPY)[1])
            drop.connect("leave", lambda *_: self.arm(False))
        widget.add_controller(drop)
        return drop

    def dropped(self, paths, library_only):
        self.arm(False)
        images = paths if library_only else [p for p in paths if core.is_image(p)]
        if images:
            self.import_paths(images)
        if not library_only:
            targets = [p for p in paths if not core.is_image(p)]
            if targets:
                self.select(targets)
        return bool(paths)

    # ---- stato ------------------------------------------------------------
    def toast(self, text, button=None, callback=None):
        toast = Adw.Toast(title=GLib.markup_escape_text(text), timeout=7 if button else 3)
        if button:
            toast.set_button_label(button)
            toast.connect("button-clicked", lambda _t: callback())
        self.toasts.add_toast(toast)

    def refresh_library(self):
        self.search.set_placeholder_text(f"Cerca tra {len(self.library.icons)} icone")
        items = self.library.view(self.search.get_text(), self.favorites.get_active(),
                                  SORTS[self.sort.get_selected()][0])
        self.store.splice(0, self.store.get_n_items(), [Item(i) for i in items])
        self.add_icons_cta.set_visible(not self.library.icons)
        self.set_cta.set_visible(not self.library.icons)
        if not items:
            empty = not self.library.icons
            self.empty_cta.set_visible(empty)
            self.empty.set_title("Libreria vuota" if empty else "Nessun risultato")
            self.empty.set_description("Trascina qui immagini o una cartella di icone" if empty else "")
        self.stack.set_visible_child_name("grid" if items else "empty")

    def refresh_sky(self):
        self.sky.set_icons([self.library.path(i) for i in self.library.view(sort="usage")])

    def show_target_icon(self):
        if self.custom:
            set_picture(self.target_image, Gio.File.new_for_uri(self.custom).get_path(), 150)
        elif not self.is_dir:
            self.target_image.set_from_icon_name("text-x-generic")
        else:
            self.target_image.set_from_paintable(scene.folder_texture(258, 300))

    def refresh_target(self):
        first = self.targets[0] if self.targets else None
        self.pages.set_visible_child_name("drawer" if first else "home")
        self.back.set_visible(bool(first))
        self.custom, self.is_dir = None, True
        if first:
            self.target_name.set_text(os.path.basename(first) or first)
            self.target_path.set_text(first.replace(str(Path.home()), "~", 1))
        self.show_target_icon()
        self.restore_button.set_sensitive(len(self.targets) > 1)

        self.ticket += 1
        ticket, others, recents = self.ticket, self.targets[1:5], list(self.library.recents)

        def read():
            info = {"others": {p: os.path.isdir(p) for p in others},
                    "there": {p for p in recents if os.path.exists(p)}}
            if first:
                info.update(kind=core.kind(first), is_dir=os.path.isdir(first), custom=None)
                try:
                    uri = core.custom_icon(first)
                    if uri and uri.startswith("file://"):
                        info["custom"] = uri
                except GLib.Error:
                    pass
            GLib.idle_add(show, info)

        def show(info):
            if ticket != self.ticket:
                return  # nel frattempo è cambiato il bersaglio
            if first:
                self.custom, self.is_dir = info["custom"], info["is_dir"]
                self.target_path.set_text(f"{info['kind']} · {first.replace(str(Path.home()), '~', 1)}")
                self.restore_button.set_sensitive(len(self.targets) > 1 or bool(self.custom))
            self.show_target_icon()
            self.fill_others(info["others"])
            self.fill_recents(recents, info["there"])

        self.fill_others(dict.fromkeys(others, True))
        self.fill_recents(recents, set(recents))
        threading.Thread(target=read, daemon=True).start()

    def fill_others(self, folders):
        # gli altri bersagli, affiancati
        while child := self.others.get_first_child():
            self.others.remove(child)
        for path, is_dir in folders.items():
            small = Gtk.Box(orientation=1, tooltip_text=path)
            small.append(Gtk.Image(pixel_size=56, icon_name="folder" if is_dir else "text-x-generic"))
            small.append(Gtk.Label(label=os.path.basename(path), max_width_chars=10,
                                   ellipsize=Pango.EllipsizeMode.END, css_classes=["caption"]))
            self.others.append(small)
        if len(self.targets) > 5:
            self.others.append(Gtk.Label(label=f"+{len(self.targets) - 5}"))

    def fill_recents(self, recents, there):
        menu = Gtk.Popover()
        box = Gtk.Box(orientation=1, spacing=2)
        for path in recents:
            entry = Gtk.Button(css_classes=["flat"], sensitive=path in there, tooltip_text=path)
            entry.set_child(Gtk.Label(label=os.path.basename(path) or path, xalign=0))
            entry.connect("clicked", lambda _b, p=path: (menu.popdown(), self.select([p])))
            box.append(entry)
        if recents:
            clear = Gtk.Button(label="Svuota", css_classes=["flat", "dim-label"])
            clear.connect("clicked", lambda _b: (menu.popdown(), self.clear_recents()))
            box.append(clear)
        else:
            box.append(Gtk.Label(label="Nessun recente", css_classes=["dim-label"]))
        menu.set_child(box)
        self.recents.set_popover(menu)

    def go_home(self):
        if self.search.get_text():
            self.search.set_text("")  # prima Esc svuota la ricerca
            return
        self.targets = []
        self.refresh_target()

    def clear_recents(self):
        self.library.recents = []
        self.library.save()
        self.refresh_target()

    def select(self, paths):
        self.targets = list(dict.fromkeys(os.path.abspath(p) for p in paths))
        for path in reversed(self.targets):
            self.library.remember(path)
        self.refresh_target()

    def choose(self, title, folders, done):
        dialog = Gtk.FileDialog(title=title)

        def finish(dialog, result):
            try:
                files = (dialog.select_multiple_folders_finish(result) if folders
                         else dialog.open_multiple_finish(result))
            except GLib.Error:
                return  # annullato
            done([f.get_path() for f in files if f.get_path()])

        method = dialog.select_multiple_folders if folders else dialog.open_multiple
        method(self, None, finish)

    def choose_targets(self, folders=True):
        self.choose("Di cosa cambiare l'icona", folders, self.select)

    def choose_icons(self, folders=False):
        self.choose("Aggiungi icone", folders, self.import_paths)

    def background(self, work, done):
        """Una sola scrittura alla volta, fuori dal thread della finestra."""
        if self.busy:
            self.toast("Attendi: operazione in corso")
            return False
        self.busy = True

        def finish(result, error):
            self.busy = False
            if error:
                self.toast(f"Errore: {error}")
            else:
                done(result)

        def run():
            try:
                GLib.idle_add(finish, work(), None)
            except Exception as error:  # il thread non deve morire in silenzio
                GLib.idle_add(finish, None, error)

        threading.Thread(target=run, daemon=True).start()
        return True

    # ---- azioni -----------------------------------------------------------
    def import_bundled(self):
        self.import_paths([str(BUNDLED)])

    def import_paths(self, paths):
        def done(result):
            added, duplicates, failed = result
            parts = [f"{added} icona aggiunta" if added == 1 else f"{added} icone aggiunte" if added else "",
                     f"{duplicates} già presenti" if duplicates else "",
                     f"{failed} non lette" if failed else ""]
            self.toast(" · ".join(filter(None, parts)) or "Nessuna icona trovata")
            self.refresh_library()
            self.refresh_sky()

        self.background(lambda: self.library.import_paths(paths), done)

    def report(self, changed, failures, message):
        if failures:
            self.toast(f"{len(failures)} su {len(changed) + len(failures)} non riusciti: "
                       f"{failures[0][1]}")
        else:
            self.toast(message, "Annulla", self.do_undo)

    def apply(self, item):
        if not self.targets:
            self.toast("Prima scegli una cartella, un file o un disco")
            return
        targets, source = list(self.targets), self.library.path(item)

        def done(result):
            changed, failures = result
            if changed:
                self.undo.append(changed)
                self.redo.clear()
                self.removed = None
                item["uses"] += 1
                self.library.save()
            disk = any(s["volume"] is not None for s in changed)
            self.report(changed, failures, "Icona applicata" + (" (il disco la mostra al prossimo collegamento)" if disk else ""))
            self.refresh_target()

        self.background(lambda: core.batch(
            targets, lambda t: core.apply_icon(self.library, source, t)), done)

    def restore(self):
        targets = list(self.targets)
        if not targets:
            return

        def done(result):
            changed, failures = result
            if changed:
                self.undo.append(changed)
                self.redo.clear()
                self.removed = None
            self.report(changed, failures, "Icona originale ripristinata")
            self.refresh_target()

        self.background(lambda: core.batch(targets, core.remove_icon), done)

    def step(self, source, destination):
        if not source:
            return
        states = source[-1]
        by_path = {s["path"]: s for s in states}

        def done(result):
            changed, failures = result
            source.pop()
            if changed:
                destination.append(changed)
            if failures:
                self.toast(f"Non riuscito: {failures[0][1]}")
            self.refresh_target()

        self.background(lambda: core.batch(
            list(by_path), lambda p: core.restore_snapshot(by_path[p])), done)

    def typing(self):
        """Un campo vuoto ha il focus da solo: lì annulla deve restare sulle icone."""
        focus = self.get_focus()
        return isinstance(focus, Gtk.Text) and bool(focus.get_text())

    def do_undo(self):
        if self.typing():
            self.get_focus().activate_action("text.undo", None)
            return
        if self.removed:
            self.library.undelete(self.removed)
            self.removed = None
            self.refresh_library()
        else:
            self.step(self.undo, self.redo)

    def do_redo(self):
        if self.typing():
            self.get_focus().activate_action("text.redo", None)
            return
        self.step(self.redo, self.undo)

    def toggle_favorite(self, item):
        item["favorite"] = not item["favorite"]
        self.library.save()
        self.refresh_library()

    def delete(self, item):
        if self.busy:
            return
        self.removed = self.library.delete(item)
        self.refresh_library()
        self.toast("Icona spostata nel Cestino", "Annulla", self.do_undo)


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id="net.dddigital.FFold")

    def do_activate(self):
        if not self.props.active_window:
            Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
            css = Gtk.CssProvider()
            css.load_from_data(CSS)
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            Window(self)
        self.props.active_window.present()


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
