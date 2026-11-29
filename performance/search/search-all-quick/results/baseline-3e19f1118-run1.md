## search all quick bench, 2026-11-29T21:10:56.353Z

```json
{
  "date": "2026-11-29T21:10:56.353Z",
  "cli_core": {
    "commit": "3e19f1118",
    "dirty_src": false,
    "version": "3.4.1"
  },
  "node": "v24.19.0",
  "sqlite": "3.53.3",
  "cpu": "AMD Ryzen AI 9 HX 370 w/ Radeon 890M",
  "cores": 24,
  "ram_gb": 59,
  "store": {
    "file": "$SEARCH_BENCH_DIR/store-v1-seed42.db",
    "data_version": 1,
    "seed": 42,
    "scale": 1,
    "mb": 175,
    "rows": {
      "messages": 100400,
      "chats": 100,
      "email_threads": 20300,
      "emails": 20300,
      "notes": 1000,
      "documents": 2200,
      "calendar_entries": 3100,
      "meetings": 200,
      "meeting_transcript_rows": 6000,
      "tracker_items": 1013,
      "deals": 500
    },
    "pending": {
      "document_index_pending": 200,
      "event_index_pending": 100
    }
  },
  "cold": {
    "method": "dd iflag=nocache count=0 (posix_fadvise DONTNEED) on the store file",
    "cached_bytes_after": 0
  },
  "limit": 20,
  "reps": 20,
  "modes": [
    {
      "name": "default",
      "request": {},
      "flags": []
    },
    {
      "name": "--exact",
      "request": {
        "exact": true
      },
      "flags": [
        "--exact"
      ]
    }
  ],
  "queries": {
    "start3": [
      "inf",
      "coc",
      "pro",
      "din",
      "del",
      "ofi",
      "fac",
      "кли",
      "под",
      "спр",
      "rou",
      "pay",
      "шко",
      "cam",
      "net",
      "inv",
      "max",
      "rep",
      "val",
      "аре",
      "дог",
      "ana",
      "vec",
      "рел",
      "sch",
      "min",
      "vau",
      "кух",
      "dis",
      "col",
      "alq",
      "ban",
      "про",
      "ayu",
      "mus",
      "ind",
      "str",
      "опл",
      "fli",
      "cof",
      "sup",
      "пог",
      "ито",
      "але",
      "pre",
      "mar",
      "tok",
      "bac",
      "cop",
      "cli"
    ],
    "infix3": [
      "нас",
      "ark",
      "abr",
      "epo",
      "lej",
      "ale",
      "ect",
      "nas",
      "alc",
      "kat",
      "ign",
      "uar",
      "alu",
      "nvo",
      "ine",
      "лек",
      "кат",
      "ayr",
      "ixe",
      "oke"
    ],
    "word": [
      "doctor",
      "value",
      "revisión",
      "екатерина",
      "router",
      "flight",
      "погода",
      "batch",
      "signal",
      "garden",
      "anastasia",
      "network",
      "school",
      "vector",
      "alquiler",
      "valentina",
      "planning",
      "train",
      "stream",
      "jardín"
    ],
    "len1": [
      "a",
      "m",
      "s",
      "к",
      "в"
    ],
    "len2": [
      "an",
      "va",
      "se",
      "ma",
      "in",
      "ко",
      "до",
      "пр",
      "re",
      "co"
    ]
  },
  "wcat": {
    "entry": "$SEARCH_BENCH_DIR/wcat-3.2.0/node_modules/@wirecat/wirecat/dist/bin/wcat-wirecat.js",
    "version": "3.2.0",
    "cli_core": "3.4.0",
    "reps": 5,
    "queries": {
      "start3": 10,
      "infix3": 5,
      "word": 5,
      "len1": 2,
      "len2": 3
    }
  },
  "minutes": 27
}
```

### cli-core: total ms p50 / p95, (median hits of 20)

| queries | mode | read-only, warm | read-only, cold | writable, 1,000 pending, warm | writable, 1,000 pending, cold | writable, drained, warm | writable, drained, cold |
| --- | --- | --- | --- | --- | --- | --- | --- |
| start3 (50) | default | 69.3 / 104 (20) | 214 / 264 (20) | 431 / 856 (20) | 1199 / 1593 (20) | 88.2 / 117 (20) | 254 / 1590 (20) |
| infix3 (20) | default | 49.7 / 96.9 (20) | 171 / 242 (20) | 474 / 600 (20) | 1179 / 1380 (20) | 82.3 / 107 (20) | 198 / 323 (20) |
| word (20) | default | 153 / 218 (20), 1 failed | 891 / 1019 (20) | 553 / 1009 (20) | 1456 / 1610 (20) | 196 / 278 (20) | 859 / 978 (20) |
| len1 (5) | default | 88.5 / 139 (20) | 187 / 213 (20) | 590 / 822 (20) | 1261 / 1323 (20) | 122 / 185 (20) | 202 / 251 (20) |
| len2 (10) | default | 60.7 / 133 (20) | 162 / 234 (20) | 551 / 746 (20) | 1181 / 1258 (20) | 99.2 / 157 (20) | 181 / 212 (20) |
| start3 (50) | --exact | 24.7 / 53.9 (20) | 97.9 / 144 (20) | 422 / 522 (20) | 1206 / 1498 (20) | 35.4 / 56.7 (20) | 112 / 139 (20) |
| infix3 (20) | --exact | 24.0 / 49.9 (20) | 110 / 121 (20) | 412 / 472 (20) | 1318 / 2104 (20) | 28.8 / 47.6 (20) | 112 / 146 (20) |
| word (20) | --exact | 76.6 / 125 (20) | 787 / 903 (20) | 455 / 522 (20) | 1389 / 1557 (20) | 79.1 / 105 (20) | 794 / 940 (20) |
| len1 (5) | --exact | 25.1 / 72.2 (20) | 99.4 / 107 (20) | 428 / 439 (20) | 1168 / 1806 (20) | 28.6 / 47.1 (20) | 114 / 129 (20) |
| len2 (10) | --exact | 28.4 / 60.9 (20) | 97.6 / 108 (20) | 425 / 1503 (20) | 1082 / 1188 (20) | 28.8 / 45.6 (20) | 111 / 114 (20) |

### wcat: total ms p50 / p95, (median hits of 20)

| queries | mode | read-only, warm | read-only, cold | writable, 1,000 pending, warm | writable, 1,000 pending, cold | writable, drained, warm | writable, drained, cold |
| --- | --- | --- | --- | --- | --- | --- | --- |
| start3 (50) | default | fails: store.not-writable | — | 705 / 788 (20) | 1354 / 1524 (20) | 496 / 655 (20) | 2166 / 2532 (20) |
| infix3 (20) | default | fails: store.not-writable | — | 761 / 1284 (20) | 1394 / 1480 (20) | 486 / 760 (20) | 1933 / 3374 (20) |
| word (20) | default | fails: store.not-writable | — | 1125 / 1184 (20) | 1624 / 1714 (20) | 659 / 1040 (20) | 1819 / 5950 (20), 2 failed |
| len1 (5) | default | fails: store.not-writable | — | 695 / 825 (20) | 1298 / 1342 (20) | 583 / 802 (20) | 804 / 843 (20) |
| len2 (10) | default | fails: store.not-writable | — | 753 / 777 (20) | 1275 / 1313 (20) | 467 / 507 (20) | 733 / 864 (20) |
| start3 (50) | --exact | fails: store.not-writable | — | 737 / 1006 (20) | 1221 / 1358 (20) | 422 / 565 (20) | 752 / 1681 (20) |
| infix3 (20) | --exact | fails: store.not-writable | — | 693 / 820 (20) | 1387 / 1443 (20) | 456 / 614 (20) | 1552 / 1635 (20) |
| word (20) | --exact | fails: store.not-writable | — | 810 / 914 (20) | 1518 / 1567 (20) | 667 / 762 (20) | fails: query.time-limit |
| len1 (5) | --exact | fails: store.not-writable | — | 762 / 768 (20) | 1287 / 1840 (20) | 542 / 592 (20) | 1445 / 1514 (20) |
| len2 (10) | --exact | fails: store.not-writable | — | 821 / 829 (20) | 1197 / 1220 (20) | 578 / 736 (20) | 1558 / 1697 (20) |

### cli-core: store open against search, ms p50 / p95, all queries

| state, cache | open | search |
| --- | --- | --- |
| read-only, warm | 4.9 / 9.1 | 47.2 / 150 |
| read-only, cold | 14.0 / 20.7 | 149 / 892 |
| writable, 1,000 pending, warm | 122 / 188 | 318 / 619 |
| writable, 1,000 pending, cold | 600 / 781 | 607 / 1008 |
| writable, drained, warm | 7.4 / 11.3 | 67.2 / 188 |
| writable, drained, cold | 16.7 / 54.0 | 175 / 962 |

