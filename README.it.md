<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DDDIGITAL-NET/FFold/main/assets/banner-readme-1280x320-scuro.png">
    <img alt="FFold - Folder icons for Ubuntu" src="https://raw.githubusercontent.com/DDDIGITAL-NET/FFold/main/assets/banner-readme-1280x320-chiaro.png" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://ko-fi.com/dddigitalnet"><img alt="Sostienici su Ko-fi" src="https://img.shields.io/badge/Ko--fi-Sostienici-FF5E5B?logo=ko-fi&logoColor=white"></a>
</p>

[English](README.md)

# FFold per Ubuntu

Cambia l'icona di cartelle, dischi e file: trascini il bersaglio, clicchi un'icona. Include 140 icone originali; puoi aggiungere le tue.

<p align="center">
  <img alt="FFold: scegli un'icona per la cartella" src="https://raw.githubusercontent.com/DDDIGITAL-NET/FFold/main/assets/screenshot-ffold.png" width="760">
</p>

## Installazione

Serve Ubuntu 24.04 o successivo (GTK 4, libadwaita 1.5).

```bash
sudo apt install python3-gi python3-pil gir1.2-gtk-4.0 gir1.2-adw-1 librsvg2-common
sh install.sh              # solo per il tuo utente
sh install.sh --uninstall
```

## Da sapere

- L'icona di cartelle e file è salvata per il tuo utente (GNOME): non viaggia con la cartella.
- Sui dischi viene scritta nel disco e compare dopo averlo ricollegato.
- La libreria sta in `~/.local/share/ffold/`.

## Verifica

```bash
python3 test_core.py
```

## Contribuire e sicurezza

Vedi [CONTRIBUTING.md](CONTRIBUTING.md) e [SECURITY.md](SECURITY.md). Fornito senza garanzia e usato a proprio rischio; l'uso improprio è responsabilità di chi lo fa: vedi [DISCLAIMER.md](DISCLAIMER.md).

## Licenze

- Codice: GPL-3.0-or-later ([LICENSE](LICENSE))
- Grafica e icone (`IconSet/`, `ffold.png`): CC BY-SA 4.0 ([LICENSE.CC-BY-SA-4.0](LICENSE.CC-BY-SA-4.0))

Le licenze non danno diritti su nomi e loghi, compreso il lockup DDDIGITAL mostrato nell'app: vedi [TRADEMARKS.md](TRADEMARKS.md).

(c) 2026 DDDIGITAL, <https://dddigital.net>
