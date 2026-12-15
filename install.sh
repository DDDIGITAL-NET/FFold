#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 DDDIGITAL
# Installa FFold per il solo utente. --uninstall lo toglie (la libreria resta).
set -eu
src=$(dirname "$(readlink -f "$0")")
data=${XDG_DATA_HOME:-$HOME/.local/share}
app=$data/ffold-app
desktop=$data/applications/net.dddigital.FFold.desktop
icons=$data/icons/hicolor
icon=$icons/512x512/apps/net.dddigital.FFold.png
if [ "${1:-}" = "--uninstall" ]; then
    rm -rf "$app" "$desktop" "$icon"
    exit
fi
mkdir -p "$app" "$data/applications" "${icon%/*}"
cp "$src/ffold.png" "$icon"
cp "$src/ffold.py" "$src/core.py" "$src/scene.py" "$src/DDDigitalLockup.png" "$app/"
rm -rf "$app/IconSet" && cp -r "$src/IconSet" "$app/"
cp "$src/COPYRIGHT" "$src/LICENSE" "$src/LICENSE.CC-BY-SA-4.0" "$app/"
cat > "$desktop" <<EOF
[Desktop Entry]
Type=Application
Name=FFold
Comment=Icone di cartelle, file e dischi in un clic
Exec=python3 "$app/ffold.py"
Icon=net.dddigital.FFold
Categories=Utility;GTK;
EOF
# senza questo la cache già esistente nasconde l'icona nuova
gtk-update-icon-cache -qtf "$icons" 2>/dev/null || true
