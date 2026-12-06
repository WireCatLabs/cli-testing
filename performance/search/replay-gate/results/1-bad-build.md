# Search replay gate: wcat-3.10.31 → wcat-3.10.33

**FAIL** · 293 calls · 2026-12-06 · THRESHOLDS.md

| check | baseline → candidate | result |
|---|---|---|
| 1 unnamed person card pages | 3 → 144 (49.1%, limit 5%) | **fail** |
| 2 answers seen, dev-right (n=34) | 31 → 30 | pass |
| 2 answers seen, dev-wrong (n=8) | 8 → 8 | pass |
| 2 answers seen, audit-exact (n=51) | 48 → 48 | pass |
| 2 answers seen, audit-para (n=51) | 38 → 36 | **fail** |
| 3 answers seen, all groups | 125 → 122 | **fail** |
| 4 calls that end in an error | 0 → 0 | pass |
| 5 pages over 12288 bytes | 0 → 0 | pass |
| 6 answers seen in the first 1 call(s), all groups | 117 → 114 | **fail** |
| 6 answers seen in the first 2 call(s), all groups | 122 → 119 | **fail** |
| 6 answers seen in the first 3 call(s), all groups | 123 → 119 | **fail** |
| 7 newest answer (a later version) seen in the first 3 calls, sessions lost (n=27) | 0 lost, 0 gained | pass |

Reported only:

| measure | baseline | candidate |
|---|---|---|
| crowded pages | 15 | 15 |
| max page bytes | 9047 | 9047 |
| median chars | 4078 | 3741 |
| median lines | 10 | 10 |
| median seconds | 3.534 | 1.667 |
| newest answer seen in the first 1 call(s), all sessions | 108 | 105 |
| newest answer seen in the first 2 call(s), all sessions | 119 | 116 |
| newest answer seen in the first 3 call(s), all sessions | 120 | 116 |

- dev-right: gained none; lost dev|wcat-b|q181f14f3

- audit-para: gained none; lost audit-para|audit21|eb7b848bcf, audit-para|audit39|d41a2109f6

Store: builder-2e72fbce70-424d55a3b257 (builder.json, slice). Node v24.19.0. cli-core loaded: baseline 3.14.5 (npm); candidate 3.14.8 (npm).
