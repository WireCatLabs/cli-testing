## search all quick bench, 2026-11-29T21:42:25.467Z

```json
{
  "date": "2026-11-29T21:42:25.467Z",
  "cli_core": {
    "commit": "f9e9c90e0",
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
  "minutes": 22
}
```

### cli-core: total ms p50 / p95, (median hits of 20)

| queries | mode | read-only, warm | read-only, cold | writable, 1,000 pending, warm | writable, 1,000 pending, cold | writable, drained, warm | writable, drained, cold |
| --- | --- | --- | --- | --- | --- | --- | --- |
| start3 (50) | default | 53.2 / 112 (20) | 198 / 1634 (20) | 285 / 338 (20) | 786 / 937 (20) | 51.2 / 72.9 (20) | 203 / 356 (20) |
| infix3 (20) | default | 45.5 / 75.8 (20) | 162 / 408 (20) | 278 / 307 (20) | 768 / 961 (20) | 44.3 / 62.9 (20) | 167 / 310 (20) |
| word (20) | default | 108 / 176 (20), 1 failed | 867 / 941 (20) | 361 / 419 (20) | 1075 / 1300 (20) | 156 / 199 (20) | 833 / 984 (20) |
| len1 (5) | default | 67.3 / 110 (20) | 178 / 213 (20) | 324 / 375 (20) | 826 / 835 (20) | 99.4 / 149 (20) | 178 / 207 (20) |
| len2 (10) | default | 50.0 / 80.3 (20) | 160 / 230 (20) | 326 / 391 (20) | 960 / 1031 (20) | 77.4 / 130 (20) | 165 / 208 (20) |
| start3 (50) | --exact | 21.0 / 25.5 (20) | 96.1 / 145 (20) | 268 / 359 (20) | 926 / 1008 (20) | 23.4 / 31.3 (20) | 106 / 150 (20) |
| infix3 (20) | --exact | 21.4 / 26.3 (20) | 93.6 / 100 (20) | 244 / 258 (20) | 946 / 1093 (20) | 24.1 / 29.7 (20) | 106 / 117 (20) |
| word (20) | --exact | 68.2 / 113 (20) | 849 / 951 (20) | 287 / 310 (20) | 1212 / 1292 (20) | 67.5 / 86.9 (20) | 760 / 867 (20) |
| len1 (5) | --exact | 25.2 / 71.1 (20) | 108 / 175 (20) | 249 / 269 (20) | 902 / 985 (20) | 23.4 / 28.2 (20) | 105 / 107 (20) |
| len2 (10) | --exact | 32.4 / 86.1 (20) | 91.5 / 103 (20) | 250 / 263 (20) | 762 / 1029 (20) | 23.6 / 29.8 (20) | 104 / 145 (20) |

### wcat: total ms p50 / p95, (median hits of 20)

| queries | mode | read-only, warm | read-only, cold | writable, 1,000 pending, warm | writable, 1,000 pending, cold | writable, drained, warm | writable, drained, cold |
| --- | --- | --- | --- | --- | --- | --- | --- |
| start3 (10) | default | fails: store.not-writable | — | 677 / 911 (20) | 1195 / 1389 (20) | 645 / 727 (20) | 2096 / 2626 (20) |
| infix3 (5) | default | fails: store.not-writable | — | 667 / 684 (20) | 1152 / 1184 (20) | 647 / 707 (20) | 1838 / 3529 (20) |
| word (5) | default | fails: store.not-writable | — | 864 / 884 (20) | 1437 / 1532 (20) | 880 / 1058 (20) | 1244 / 1443 (20), 1 failed |
| len1 (2) | default | fails: store.not-writable | — | 703 / 788 (20) | 1158 / 1288 (20) | 724 / 799 (20) | 784 / 869 (20) |
| len2 (3) | default | fails: store.not-writable | — | 676 / 738 (20) | 1200 / 1324 (20) | 701 / 771 (20) | 717 / 797 (20) |
| start3 (10) | --exact | fails: store.not-writable | — | 643 / 698 (20) | 1276 / 3078 (20) | 607 / 674 (20) | 648 / 749 (20) |
| infix3 (5) | --exact | fails: store.not-writable | — | 646 / 803 (20) | 1435 / 1531 (20) | 583 / 679 (20) | 712 / 1526 (20) |
| word (5) | --exact | fails: store.not-writable | — | 708 / 763 (20) | 1519 / 1723 (20) | 707 / 752 (20) | 1531 / 2613 (20) |
| len1 (2) | --exact | fails: store.not-writable | — | 618 / 631 (20) | 1153 / 1339 (20) | 586 / 739 (20) | 706 / 749 (20) |
| len2 (3) | --exact | fails: store.not-writable | — | 683 / 720 (20) | 1194 / 1608 (20) | 618 / 709 (20) | 758 / 787 (20) |

### cli-core, read-only, warm: hits by kind, summed over one round of each group's queries

| queries | mode | hits by kind |
| --- | --- | --- |
| start3 (50) | default | note 409, meeting 367, message 101, mail 91, event 13, issue 12, deal 7 |
| infix3 (20) | default | note 293, message 59, meeting 29, mail 9, event 3, issue 1 |
| word (20) | default | message 61, mail 61, note 57, deal 57, meeting 57, event 45, issue 42 |
| len1 (5) | default | note 50, meeting 50 |
| len2 (10) | default | note 100, meeting 100 |
| start3 (50) | --exact | note 998 |
| infix3 (20) | --exact | note 394 |
| word (20) | --exact | note 128, message 48, mail 48, event 48, deal 48, meeting 48, issue 32 |
| len1 (5) | --exact | note 100 |
| len2 (10) | --exact | note 200 |

### cli-core: store open against search, ms p50 / p95, all queries

| state, cache | open | search |
| --- | --- | --- |
| read-only, warm | 4.1 / 7.2 | 40.9 / 114 |
| read-only, cold | 13.5 / 47.0 | 146 / 984 |
| writable, 1,000 pending, warm | 78.2 / 103 | 201 / 292 |
| writable, 1,000 pending, cold | 479 / 564 | 391 / 716 |
| writable, drained, warm | 4.8 / 7.6 | 39.6 / 148 |
| writable, drained, cold | 14.4 / 36.9 | 152 / 898 |

