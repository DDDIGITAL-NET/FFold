# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 DDDIGITAL
"""FFold per Linux: libreria di icone e applicazione a cartelle, file e dischi."""
import configparser
import hashlib
import io
import json
import os
import re
import time
import uuid
from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gio, GLib, GdkPixbuf
from PIL import Image

DATA = Path(os.environ.get("FFOLD_HOME") or Path(GLib.get_user_data_dir()) / "ffold")
EXTENSIONS = {".png", ".icns", ".jpg", ".jpeg", ".tiff", ".tif", ".heic", ".heif",
              ".gif", ".bmp", ".webp", ".svg", ".ico"}
ATTR = "metadata::custom-icon"
VOLUME_INFO = ".xdg-volume-info"
VOLUME_ICON = ".ffold-icon.png"


def is_image(path):
    return Path(path).suffix.lower() in EXTENSIONS and not Path(path).is_dir()


def pretty_name(path):
    return " ".join(re.split(r"[_\-\s]+", Path(path).stem)).strip() or "Icona"


def normalized_png(source, canvas=512, content=0.92):
    """Ritaglia il bordo trasparente e ridisegna al 92% di un quadrato."""
    # GdkPixbuf legge anche SVG, ICNS e HEIC; PIL fa il ritaglio.
    info, width, height = GdkPixbuf.Pixbuf.get_file_info(str(source))
    if info is None:
        raise ValueError("Immagine non leggibile")
    if info.get_name() == "svg":
        pix = GdkPixbuf.Pixbuf.new_from_file_at_size(str(source), 1024, 1024)
    else:
        pix = GdkPixbuf.Pixbuf.new_from_file(str(source))
    pix = pix.add_alpha(False, 0, 0, 0)
    image = Image.frombytes("RGBA", (pix.get_width(), pix.get_height()),
                            pix.read_pixel_bytes().get_data(), "raw", "RGBA",
                            pix.get_rowstride())
    box = image.getchannel("A").point(lambda a: 255 if a > 10 else 0).getbbox()
    if box:
        image = image.crop(box)
    scale = canvas * content / max(image.size)
    image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))),
                         Image.LANCZOS)
    out = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    out.paste(image, ((canvas - image.width) // 2, (canvas - image.height) // 2))
    buffer = io.BytesIO()
    out.save(buffer, "PNG")
    return buffer.getvalue()


def write_atomic(path, data):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


class Library:
    def __init__(self, root=DATA):
        self.root = Path(root)
        self.icons_dir = self.root / "Icons"
        self.applied_dir = self.root / "applied"
        self.index = self.root / "library.json"
        for folder in (self.icons_dir, self.applied_dir):
            folder.mkdir(parents=True, exist_ok=True)
        self.icons, self.recents = [], []
        if self.index.exists():
            try:
                data = json.loads(self.index.read_text())
                self.icons = data["icons"]
                self.recents = data["recents"]
            except (ValueError, KeyError, TypeError):
                # Indice rovinato: lo si mette da parte invece di sovrascriverlo.
                self.index.rename(self.index.with_name(f"library.rotto-{int(time.time())}.json"))
        self.icons = [i for i in self.icons if self.path(i).exists()]

    def save(self):
        write_atomic(self.index, json.dumps({"icons": self.icons, "recents": self.recents}).encode())

    def path(self, item):
        return self.icons_dir / item["file"]

    def scan(self, paths, limit=4000):
        found = []
        for path in map(Path, paths):
            if path.is_dir():
                for folder, dirs, files in os.walk(path):
                    dirs[:] = sorted(d for d in dirs if not d.startswith("."))
                    found += [Path(folder) / f for f in sorted(files)
                              if not f.startswith(".") and is_image(Path(folder) / f)]
                    if len(found) >= limit:
                        break
            elif is_image(path):
                found.append(path)
        return found[:limit]

    def import_paths(self, paths):
        """Ritorna (aggiunte, doppioni, non lette)."""
        known = {i["hash"] for i in self.icons}
        new, duplicates, failed = [], 0, 0
        for source in self.scan(paths):
            try:
                data = source.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                if digest in known:
                    duplicates += 1
                    continue
                if GdkPixbuf.Pixbuf.get_file_info(str(source))[0] is None:
                    raise ValueError
                name = uuid.uuid4().hex + source.suffix.lower()
                (self.icons_dir / name).write_bytes(data)
            except (OSError, ValueError, GLib.Error):
                failed += 1
                continue
            known.add(digest)
            new.append({"id": uuid.uuid4().hex, "file": name, "name": pretty_name(source),
                        "favorite": False, "added": time.time(), "uses": 0, "hash": digest})
        self.icons = new + self.icons
        self.save()
        return len(new), duplicates, failed

    def view(self, query="", favorites=False, sort="recent"):
        items = [i for i in self.icons
                 if query.casefold() in i["name"].casefold() and (i["favorite"] or not favorites)]
        key = {"recent": lambda i: -i["added"],
               "name": lambda i: GLib.utf8_collate_key_for_filename(i["name"], -1),
               "usage": lambda i: (-i["uses"], -i["added"])}[sort]
        return sorted(items, key=key)

    def rename(self, item, name):
        if name.strip():
            item["name"] = name.strip()
            self.save()

    def export(self, item, destination):
        """PNG o ICNS a 1024, secondo l'estensione."""
        data = normalized_png(self.path(item), canvas=1024)
        if str(destination).lower().endswith(".icns"):
            Image.open(io.BytesIO(data)).save(destination, "ICNS")
        else:
            write_atomic(destination, data)

    def delete(self, item):
        """Sposta nel Cestino; ritorna il necessario per annullare."""
        path = self.path(item)
        removed = (self.icons.index(item), item, path.read_bytes())
        try:
            Gio.File.new_for_path(str(path)).trash(None)
        except GLib.Error:
            path.unlink()
        self.icons.remove(item)
        self.save()
        return removed

    def undelete(self, removed):
        index, item, data = removed
        self.path(item).write_bytes(data)
        self.icons.insert(min(index, len(self.icons)), item)
        self.save()

    def remember(self, path):
        path = str(path)
        self.recents = ([path] + [p for p in self.recents if p != path])[:12]
        self.save()


# ---- applicazione ---------------------------------------------------------

def is_volume_root(path):
    path = os.path.realpath(path)
    return path != "/" and os.path.ismount(path)


def kind(path):
    if is_volume_root(path):
        return "Disco"
    return "Cartella" if os.path.isdir(path) else "File"


def custom_icon(path):
    info = Gio.File.new_for_path(str(path)).query_info(ATTR, Gio.FileQueryInfoFlags.NONE, None)
    return info.get_attribute_string(ATTR)


def set_custom_icon(path, uri):
    file = Gio.File.new_for_path(str(path))
    if uri:
        file.set_attribute_string(ATTR, uri, Gio.FileQueryInfoFlags.NONE, None)
    elif custom_icon(path):
        file.set_attribute(ATTR, Gio.FileAttributeType.INVALID, None, Gio.FileQueryInfoFlags.NONE, None)
    try:
        os.utime(path)  # File aggiorna la vista
    except OSError:
        pass


def _read(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def _put(path, data):
    if data is None:
        path.unlink(missing_ok=True)
    else:
        write_atomic(path, data)


def snapshot(path):
    state = {"path": str(path), "uri": custom_icon(path), "volume": None}
    if is_volume_root(path):
        root = Path(path)
        state["volume"] = (_read(root / VOLUME_INFO), _read(root / VOLUME_ICON))
    return state


def restore_snapshot(state):
    if state["volume"] is not None:
        root = Path(state["path"])
        for name, data in zip((VOLUME_INFO, VOLUME_ICON), state["volume"]):
            if _read(root / name) != data:
                _put(root / name, data)
    set_custom_icon(state["path"], state["uri"])


def volume_info(old, icon_name):
    """Aggiunge o toglie la nostra icona lasciando intatto il resto del file."""
    config = configparser.ConfigParser(interpolation=None)
    config.optionxform = str
    if old:
        config.read_string(old.decode("utf-8"))
    if not config.has_section("Volume Info"):
        config.add_section("Volume Info")
    section = config["Volume Info"]
    if icon_name:
        section.pop("Icon", None)
        section["IconFile"] = icon_name
    elif section.get("IconFile") == VOLUME_ICON:
        del section["IconFile"]
    if not section and len(config.sections()) == 1:
        return None
    out = io.StringIO()
    config.write(out, space_around_delimiters=False)
    return out.getvalue().encode()


def apply_icon(library, source, target):
    png = normalized_png(source)
    stored = library.applied_dir / (hashlib.sha256(png).hexdigest() + ".png")
    write_atomic(stored, png)
    if is_volume_root(target):
        root = Path(target)
        info = volume_info(_read(root / VOLUME_INFO), VOLUME_ICON)
        write_atomic(root / VOLUME_ICON, png)
        write_atomic(root / VOLUME_INFO, info)
    set_custom_icon(target, stored.as_uri())


def remove_icon(target):
    if is_volume_root(target):
        root = Path(target)
        old = _read(root / VOLUME_INFO)
        if old is not None:
            _put(root / VOLUME_INFO, volume_info(old, None))
        (root / VOLUME_ICON).unlink(missing_ok=True)
    set_custom_icon(target, None)


def batch(targets, operation):
    """Ritorna (fotografie di ciò che è cambiato, [(percorso, errore)])."""
    changed, failures = [], []
    for target in targets:
        state = None
        try:
            state = snapshot(target)
            operation(target)
            changed.append(state)
        except (OSError, ValueError, GLib.Error, configparser.Error) as error:
            if state:
                try:
                    restore_snapshot(state)  # niente scritture a metà
                except (OSError, GLib.Error):
                    pass
            failures.append((str(target), str(error)))
    return changed, failures
