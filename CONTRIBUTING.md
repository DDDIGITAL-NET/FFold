# Contributing

Thanks for helping. Contact: info@dddigital.net. / Grazie del contributo; si accettano issue e PR in italiano o inglese.

## Before you start

- Open an issue first for anything bigger than a small fix.
- Supported targets: Ubuntu 24.04 or later, GNOME, GTK 4, libadwaita 1.5.
- Security problems: do not open an issue, see [SECURITY.md](SECURITY.md).

## Code

- Python 3 (GTK4/libadwaita) and POSIX shell. Keep changes small and in the style of the surrounding code.
- New files get a two-line header: `SPDX-License-Identifier: GPL-3.0-or-later` and `Copyright (C) 2026 DDDIGITAL` (or your name).
- Never touch a real user's folders when testing: use a throwaway home.

## Tests

```bash
python3 test_core.py
```

Add or update a test for new logic.

## Icons

New icons: PNG 512x512, your own original work (no third-party characters, logos or trademarks). They are licensed CC BY-SA 4.0.

## Pull requests

1. Fork, branch from `main`.
2. One topic per PR; describe what and why, and how you tested.
3. Make sure `python3 test_core.py` passes.

## Licensing of contributions

By sending a contribution you agree it is licensed under the license of the part you change: GPL-3.0-or-later for code, CC BY-SA 4.0 for artwork. You keep your copyright. No rights over the names and logos are granted ([TRADEMARKS.md](TRADEMARKS.md)).

By participating you accept the [Code of Conduct](CODE_OF_CONDUCT.md).
