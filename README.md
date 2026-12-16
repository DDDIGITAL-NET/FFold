<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DDDIGITAL-NET/FFold/main/assets/banner-readme-1280x320-scuro.png">
    <img alt="FFold - Folder icons for Ubuntu" src="https://raw.githubusercontent.com/DDDIGITAL-NET/FFold/main/assets/banner-readme-1280x320-chiaro.png" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://ko-fi.com/dddigitalnet"><img alt="Support on Ko-fi" src="https://img.shields.io/badge/Ko--fi-Support-FF5E5B?logo=ko-fi&logoColor=white"></a>
</p>

[Italiano](README.it.md)

# FFold for Ubuntu

Change the icon of folders, disks and files: drag the target, click an icon. Includes 140 original icons; you can add your own.

<p align="center">
  <img alt="FFold: pick an icon for the folder" src="https://raw.githubusercontent.com/DDDIGITAL-NET/FFold/main/assets/screenshot-ffold.png" width="760">
</p>

## Install

Needs Ubuntu 24.04 or later (GTK 4, libadwaita 1.5).

```bash
sudo apt install python3-gi python3-pil gir1.2-gtk-4.0 gir1.2-adw-1 librsvg2-common
sh install.sh              # for your user only
sh install.sh --uninstall
```

## Good to know

- The icon of folders and files is saved for your user (GNOME): it does not travel with the folder.
- On disks it is written onto the disk and shows up after you plug it in again.
- The library lives in `~/.local/share/ffold/`.

## Test

```bash
python3 test_core.py
```

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Provided without warranty, used at your own risk; misuse is the responsibility of whoever does it: see [DISCLAIMER.md](DISCLAIMER.md).

## Licenses

- Code: GPL-3.0-or-later ([LICENSE](LICENSE))
- Artwork and icons (`IconSet/`, `ffold.png`): CC BY-SA 4.0 ([LICENSE.CC-BY-SA-4.0](LICENSE.CC-BY-SA-4.0))

The licenses grant no rights to the names and logos, including the DDDIGITAL lockup shown inside the app: see [TRADEMARKS.md](TRADEMARKS.md).

(c) 2026 DDDIGITAL, <https://dddigital.net>
