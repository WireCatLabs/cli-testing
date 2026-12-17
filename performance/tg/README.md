# Telegram

Measurements of tg-cli's own commands.

- [desktop-export-import](desktop-export-import/README.md): `tg import` of a 687 MiB synthetic Telegram Desktop
  export. The old path refused files over 256 MB and needed 4 commands with a 1,760 MB peak. The streaming import
  takes the whole file in one command at 574 MB, in the same time (364 s against 369 s), and leaves identical rows
  (2026-12-08).
- [discover-live](discover-live/README.md): `tg discover` on real accounts. Telegram returns public chats the account
  is not in, and a public channel can be read without joining. Post search needs Premium (10 free searches a day).
  122 @name lookups in a row at 3 s ±25% got no flood wait (2026-12-14).
- [discover-hybrid](discover-hybrid/README.md): `tg discover` ranked by words and e5-small meaning together (RRF,
  k=60), on the owner's real catalog, totals only. Posts: P@10 of explicit needs 0.22 → 0.32, nDCG@10 0.36 → 0.55,
  12 leads in the top 10 of 6 queries against 8. Chats: on topic in the top 20 82 → 102 of 120, off topic 38 → 18
  (2026-12-15 and 2026-12-17).
