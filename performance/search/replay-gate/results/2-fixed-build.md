# Search replay gate: wcat-3.10.33 → local-033f500738-22675211

**FAIL** · 293 calls · 2026-12-06 · THRESHOLDS.md

| check | baseline → candidate | result |
|---|---|---|
| 1 unnamed person card pages | 144 → 10 (3.4%, limit 5%) | pass |
| 2 answers seen, dev-right (n=34) | 30 → 34 | pass |
| 2 answers seen, dev-wrong (n=8) | 8 → 8 | pass |
| 2 answers seen, audit-exact (n=51) | 48 → 46 | **fail** |
| 2 answers seen, audit-para (n=51) | 36 → 38 | pass |
| 3 answers seen, all groups | 122 → 126 | pass |
| 4 calls that end in an error | 0 → 0 | pass |
| 5 pages over 12288 bytes | 0 → 0 | pass |
| 6 answers seen in the first 1 call(s), all groups | 114 → 124 | pass |
| 6 answers seen in the first 2 call(s), all groups | 119 → 124 | pass |
| 6 answers seen in the first 3 call(s), all groups | 119 → 125 | pass |
| 7 newest answer (a later version) seen in the first 3 calls, sessions lost (n=27) | 3 lost, 0 gained | **fail** |

Reported only:

| measure | baseline | candidate |
|---|---|---|
| crowded pages | 15 | 71 |
| max page bytes | 9047 | 9511 |
| median chars | 3741 | 4837 |
| median lines | 10 | 10 |
| median seconds | 1.667 | 1.979 |
| newest answer seen in the first 1 call(s), all sessions | 105 | 118 |
| newest answer seen in the first 2 call(s), all sessions | 116 | 118 |
| newest answer seen in the first 3 call(s), all sessions | 116 | 119 |

- newest answer, first 3 calls: gained none; lost dev|wcat-b-newskill|q9b57fb09, dev|wcat-b-new|q9b57fb09, dev|wcat-b|q9b57fb09

- dev-right: gained dev|wcat-b-newskill|qbcc26d76, dev|wcat-b-new|qbcc26d76, dev|wcat-b|q181f14f3, dev|wcat-b|qbcc26d76; lost none

- audit-exact: gained none; lost audit-exact|audit100|25c32a0215, audit-exact|audit36|24e13797dd

- audit-para: gained audit-para|audit39|d41a2109f6, audit-para|audit49|499aa4231a; lost none

Store: builder-2e72fbce70-424d55a3b257 (builder.json, slice). Node v24.19.0. cli-core loaded: baseline 3.14.8 (npm); candidate 3.15.1-dev (local).
