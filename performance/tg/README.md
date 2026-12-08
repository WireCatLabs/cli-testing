# Telegram

Measurements of tg-cli's own commands.

- [desktop-export-import](desktop-export-import/README.md): `tg import` of a 687 MiB synthetic Telegram Desktop
  export. The old path refused files over 256 MB and needed 4 commands with a 1,760 MB peak. The streaming import
  takes the whole file in one command at 574 MB, in the same time (364 s against 369 s), and leaves identical rows
  (2026-12-08).
