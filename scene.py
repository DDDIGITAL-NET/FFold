# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 DDDIGITAL
"""Cartelle disegnate e la costellazione della prima schermata."""
import math

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GdkPixbuf, GLib, Graphene, Gtk

HUES = [340, 165, 28, 212, 45, 290, 8, 190, 130, 232, 320, 258, 200, 15]
# x, y, larghezza su una tela 1400x920; i lontani (sfocati) per ultimi.
NEAR = [(250, 260, 130), (1150, 240, 120), (210, 520, 105), (1180, 560, 140), (400, 140, 84), (1000, 130, 90)]
FAR = [(130, 140, 80), (1270, 110, 70), (90, 660, 70), (1330, 720, 90), (420, 80, 56), (960, 780, 60),
       (380, 800, 64), (1180, 400, 50)]


def folder_texture(hue, size=256):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 -4 100 100">
<linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="hsl({hue},80%,52%)"/><stop offset="1" stop-color="hsl({hue},75%,36%)"/></linearGradient>
<linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="hsl({hue},95%,74%)"/><stop offset="1" stop-color="hsl({hue},80%,52%)"/></linearGradient>
<path d="M5 17q0-8 8-8h23q4 0 7 3l6 6h38q8 0 8 8v48q0 8-8 8H13q-8 0-8-8z" fill="url(#a)"/>
<rect x="11" y="24" width="78" height="30" rx="4" fill="#fff" opacity=".9"/>
<rect x="3" y="31" width="94" height="51" rx="9" fill="url(#b)"/>
<path d="M12 32h76q8 0 8.500 7" stroke="#fff" stroke-width="1.200" fill="none" opacity=".6"/></svg>'''
    loader = GdkPixbuf.PixbufLoader.new_with_type("svg")
    loader.write(svg.encode())
    loader.close()
    return Gdk.Texture.new_for_pixbuf(loader.get_pixbuf())


def file_texture(path, size=256):
    try:
        return Gdk.Texture.new_for_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_size(str(path), size, size))
    except GLib.Error:
        return None


class Constellation(Gtk.Widget):
    """Icone che galleggiano attorno alla cartella centrale."""

    def __init__(self):
        super().__init__(can_target=False)
        self.textures = []
        self.seconds = 0.0
        self.set_icons([])
        # All'apertura le icone escono dal centro (0 -> 1).
        self.progress = 0.0
        self.intro = Adw.TimedAnimation.new(self, 0, 1, 1300, Adw.CallbackAnimationTarget.new(self.advance))
        self.intro.set_easing(Adw.Easing.LINEAR)
        self.connect("map", self.start_intro)
        self.add_tick_callback(self.tick)

    def start_intro(self, _widget):
        if self.progress == 0:
            self.intro.play()

    def advance(self, value, *_):
        self.progress = value
        self.queue_draw()

    def set_icons(self, paths):
        """Le icone della libreria; dove mancano, cartelle di esempio."""
        own = [t for t in (file_texture(p) for p in paths[:len(NEAR) + len(FAR)]) if t]
        self.textures = own + [folder_texture(HUES[i % len(HUES)])
                               for i in range(len(own), len(NEAR) + len(FAR))]
        self.queue_draw()

    def tick(self, _widget, clock):
        moving = Gtk.Settings.get_default().props.gtk_enable_animations
        now = clock.get_frame_time() / 1e6
        if moving and self.get_mapped() and now - self.seconds > 1 / 30:
            self.seconds = now
            self.queue_draw()
        return True

    def do_snapshot(self, snapshot):
        width, height = self.get_width(), self.get_height()
        scale = min(width / 1400, height / 920)
        for i, (x, y, w) in enumerate(NEAR + FAR):
            far = i >= len(NEAR)
            # partenza scaglionata, frenata morbida senza rimbalzo
            t = min(1.0, max(0.0, (self.progress - 0.03 * i) / 0.55))
            eased = 1 - (1 - t) ** 3
            x, y = 700 + (x - 700) * eased, 380 + (y - 380) * eased
            side = w * scale * (0.3 + 0.7 * eased)
            bob = math.sin(self.seconds * 0.7 + i * 1.7) * (3 if far else 7) * scale
            rect = Graphene.Rect().init(x / 1400 * width - side / 2, y / 920 * height - side / 2 + bob,
                                        side, side)
            snapshot.push_opacity(eased * (0.5 if far else 1))
            if far:
                snapshot.push_blur(8 * scale)
            snapshot.append_texture(self.textures[i], rect)
            if far:
                snapshot.pop()
            snapshot.pop()
