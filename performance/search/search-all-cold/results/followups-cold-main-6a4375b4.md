## 6a4375b43

```json
{"date":"2026-11-30T06:20:06.048Z","commit":"6a4375b43","node":"v24.19.0","store":{"mb":182,"user_version":0,"tables":353,"pending":{}},"persons":59,"persons_kind_null":0,"kinds_stored":false,"as_is":false,"upkeep_only":false,"no_limit":true,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 611 / 5051 | 117 / 233 | 20.2 / 24.6 | 0/50 |
| all, --exact, start3 (50) | 111 / 141 | 26 / 51 | 2.9 / 3.5 | 0/50 |
| all, quick, start3 (50) | 529 / 680 | 81 / 119 | 19.1 / 23.6 | 0/50 |
| messages, default (5) | 172 / 194 | 42 / 64 | 5.0 / 5.2 | 0/5 |
| mail, default (5) | 287 / 340 | 38 / 63 | 9.1 / 10.1 | 0/5 |
| notes, default (5) | 105 / 128 | 17 / 38 | 6.4 / 6.6 | 0/5 |
| events, default (5) | 56 / 72 | 13 / 16 | 2.7 / 2.8 | 0/5 |
| crm, default (5) | 22 / 25 | 8 / 9 | 0.8 / 0.8 | 0/5 |
| business, default (5) | 16 / 27 | 4 / 6 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 78 / 125 | 29 / 87 | 3.3 / 3.5 | 0/5 |
| tracker, default (5) | 41 / 49 | 7 / 13 | 1.7 / 2.0 | 0/5 |
| people, default (5) | 42 / 54 | 9 / 16 | 1.4 / 1.6 | 0/5 |
| tags, default (5) | 15 / 19 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 14 / 27 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 15 / 16 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 17 / 20 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 16 / 29 | 4 / 14 | 0.7 / 0.7 | 0/5 |
| messages, quick (5) | 158 / 173 | 31 / 32 | 5.0 / 5.2 | 0/5 |
| mail, quick (5) | 294 / 310 | 28 / 33 | 9.0 / 10.0 | 0/5 |
| notes, quick (5) | 104 / 144 | 16 / 50 | 6.4 / 6.6 | 0/5 |
| events, quick (5) | 59 / 60 | 13 / 14 | 2.7 / 2.8 | 0/5 |
| crm, quick (5) | 20 / 26 | 8 / 22 | 0.8 / 0.8 | 0/5 |
| business, quick (5) | 16 / 25 | 4 / 5 | 0.7 / 0.7 | 0/5 |
| meetings, quick (5) | 56 / 82 | 16 / 18 | 2.6 / 2.9 | 0/5 |
| tracker, quick (5) | 37 / 47 | 7 / 8 | 1.6 / 2.0 | 0/5 |
| people, quick (5) | 37 / 48 | 8 / 11 | 1.4 / 1.6 | 0/5 |
| tags, quick (5) | 16 / 18 | 5 / 6 | 0.7 / 0.7 | 0/5 |
| projects, quick (5) | 14 / 14 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| organizations, quick (5) | 17 / 24 | 5 / 13 | 0.7 / 0.7 | 0/5 |
| memories, quick (5) | 16 / 17 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| posts, quick (5) | 14 / 15 | 4 / 5 | 0.7 / 0.7 | 0/5 |
