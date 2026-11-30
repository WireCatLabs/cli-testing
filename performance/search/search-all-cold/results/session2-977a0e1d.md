## 977a0e1d7

```json
{"date":"2026-11-30T03:28:39.233Z","commit":"977a0e1d7","node":"v24.19.0","store":{"mb":175,"user_version":0,"tables":353,"pending":{}},"persons":59,"persons_kind_null":0,"kinds_stored":false,"as_is":false,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker","people","tags","projects","organizations","memories","posts"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 1087 / 1761 | 153 / 238 | 38.0 / 59.6 | 0/50 |
| all, --exact, start3 (50) | 91 / 896 | 20 / 50 | 2.8 / 39.2 | 0/50 |
| messages, default (5) | 380 / 511 | 26 / 28 | 12.6 / 18.3 | 0/5 |
| mail, default (5) | 755 / 951 | 47 / 105 | 28.6 / 35.6 | 0/5 |
| notes, default (5) | 106 / 107 | 13 / 15 | 6.2 / 6.5 | 0/5 |
| events, default (5) | 52 / 54 | 11 / 11 | 3.0 / 3.1 | 0/5 |
| crm, default (5) | 20 / 21 | 7 / 8 | 1.0 / 1.1 | 0/5 |
| business, default (5) | 14 / 15 | 4 / 4 | 0.7 / 0.7 | 0/5 |
| meetings, default (5) | 73 / 96 | 25 / 28 | 3.5 / 3.5 | 0/5 |
| tracker, default (5) | 34 / 40 | 6 / 11 | 1.7 / 2.1 | 0/5 |
| people, default (5) | 819 / 871 | 11 / 40 | 37.3 / 37.4 | 0/5 |
| tags, default (5) | 17 / 20 | 6 / 9 | 0.7 / 0.7 | 0/5 |
| projects, default (5) | 14 / 15 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| organizations, default (5) | 14 / 14 | 5 / 5 | 0.7 / 0.7 | 0/5 |
| memories, default (5) | 18 / 21 | 6 / 8 | 0.7 / 0.7 | 0/5 |
| posts, default (5) | 17 / 24 | 5 / 6 | 0.7 / 0.7 | 0/5 |
