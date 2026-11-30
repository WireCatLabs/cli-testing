## b2f4e723d

```json
{"date":"2026-11-30T05:39:41.193Z","commit":"b2f4e723d","node":"v24.19.0","store":{"mb":175,"user_version":0,"tables":353,"pending":{}},"persons":59,"persons_kind_null":0,"kinds_stored":false,"as_is":false,"upkeep_only":false,"no_limit":true,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 1499 / 3116 | 224 / 943 | 44.8 / 60.4 | 0/50 |
| all, --exact, start3 (50) | 376 / 1875 | 51 / 788 | 11.5 / 40.1 | 0/50 |
| all, quick, start3 (50) | 1230 / 2616 | 131 / 924 | 43.4 / 59.5 | 0/50 |
| messages, default (5) | 389 / 540 | 42 / 48 | 12.5 / 18.1 | 0/5 |
| mail, default (5) | 866 / 1047 | 91 / 97 | 28.3 / 35.3 | 0/5 |
| notes, default (5) | 141 / 151 | 35 / 50 | 6.2 / 6.5 | 0/5 |
| events, default (5) | 69 / 81 | 22 / 34 | 3.0 / 3.1 | 0/5 |
| crm, default (5) | 30 / 37 | 16 / 18 | 1.0 / 1.1 | 0/5 |
| business, default (5) | 26 / 31 | 10 / 21 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 130 / 135 | 53 / 64 | 3.5 / 3.5 | 0/5 |
| tracker, default (5) | 47 / 53 | 16 / 18 | 1.7 / 2.1 | 0/5 |
| people, default (5) | 1547 / 2341 | 617 / 1214 | 38.0 / 38.4 | 0/5 |
| tags, default (5) | 19 / 20 | 8 / 10 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 19 / 20 | 9 / 9 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 18 / 20 | 8 / 8 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 21 / 24 | 9 / 11 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 20 / 23 | 8 / 9 | 0.7 / 0.7 | 0/5 |
| messages, quick (5) | 391 / 545 | 31 / 33 | 12.5 / 18.1 | 0/5 |
| mail, quick (5) | 769 / 1016 | 45 / 55 | 28.2 / 35.2 | 0/5 |
| notes, quick (5) | 111 / 123 | 24 / 28 | 6.2 / 6.6 | 0/5 |
| events, quick (5) | 63 / 66 | 19 / 24 | 3.0 / 3.1 | 0/5 |
| crm, quick (5) | 24 / 30 | 13 / 14 | 1.0 / 1.0 | 0/5 |
| business, quick (5) | 20 / 25 | 8 / 11 | 0.7 / 0.7 | 0/5 |
| meetings, quick (5) | 64 / 67 | 24 / 33 | 2.6 / 2.9 | 0/5 |
| tracker, quick (5) | 41 / 48 | 11 / 12 | 1.6 / 2.1 | 0/5 |
| people, quick (5) | 1527 / 2231 | 637 / 1487 | 38.0 / 38.4 | 0/5 |
| tags, quick (5) | 36 / 44 | 14 / 15 | 0.7 / 0.7 | 0/5 |
| projects, quick (5) | 34 / 40 | 13 / 16 | 0.7 / 0.7 | 0/5 |
| organizations, quick (5) | 20 / 21 | 9 / 11 | 0.7 / 0.7 | 0/5 |
| memories, quick (5) | 24 / 33 | 11 / 18 | 0.7 / 0.7 | 0/5 |
| posts, quick (5) | 19 / 19 | 8 / 9 | 0.7 / 0.7 | 0/5 |
