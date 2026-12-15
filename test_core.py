# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 DDDIGITAL
import os
import tempfile
from pathlib import Path

from PIL import Image

import core

# Dentro il progetto: i metadati GNOME non funzionano su tutti i /tmp.
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
    tmp = Path(tmp)
    icons = tmp / "sorgenti"
    icons.mkdir()
    image = Image.new("RGBA", (200, 100))
    image.paste((255, 0, 0, 255), (50, 25, 150, 75))
    image.save(icons / "mia_icona-rossa.png")
    (icons / "doppione.png").write_bytes((icons / "mia_icona-rossa.png").read_bytes())
    (icons / "rotta.png").write_text("no")

    library = core.Library(tmp / "lib")
    assert library.import_paths([icons]) == (1, 1, 1)
    item = library.icons[0]
    assert core.Library(tmp / "lib").icons == library.icons

    out = tmp / "n.png"
    out.write_bytes(core.normalized_png(library.path(item)))
    box = Image.open(out).getbbox()
    assert Image.open(out).size == (512, 512) and 470 <= box[2] - box[0] <= 472, box

    target = tmp / "cartella"
    target.mkdir()
    changed, failures = core.batch([target], lambda t: core.apply_icon(library, library.path(item), t))
    assert changed and not failures and core.custom_icon(target).startswith("file://"), failures
    after, _ = core.batch([target], core.remove_icon)
    assert core.custom_icon(target) is None
    core.restore_snapshot(after[0])
    assert core.custom_icon(target)
    core.restore_snapshot(changed[0])
    assert core.custom_icon(target) is None

    old = b"[Volume Info]\nName=Dati\n"
    new = core.volume_info(old, core.VOLUME_ICON)
    assert b"Name=Dati" in new and b"IconFile=.ffold-icon.png" in new
    assert core.volume_info(new, None).strip() == old.strip()
    assert core.volume_info(core.volume_info(None, core.VOLUME_ICON), None) is None

    library.rename(item, "  Nuovo ")
    assert item["name"] == "Nuovo"
    for name in ("e.png", "e.icns"):
        library.export(item, tmp / name)
        assert Image.open(tmp / name).size[0] >= 512, name

    removed = library.delete(item)
    assert not library.icons
    library.undelete(removed)
    assert library.path(item).exists() and library.view(item["name"].upper())
    print("OK")

# Disco: stessa strada dell'app, con una cartella che fa da radice montata.
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
    tmp = Path(tmp)
    Image.new("RGBA", (64, 64), "blue").save(tmp / "a.png")
    disk = tmp / "disco"
    disk.mkdir()
    core.is_volume_root = lambda p: str(p) == str(disk)
    library = core.Library(tmp / "lib")
    changed, failures = core.batch([disk], lambda t: core.apply_icon(library, tmp / "a.png", t))
    assert not failures and (disk / core.VOLUME_ICON).exists() and (disk / core.VOLUME_INFO).exists()
    core.restore_snapshot(changed[0])
    assert os.listdir(disk) == []
    print("OK disco")
