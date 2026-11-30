## ee73f1623

```json
{"date":"2026-11-30T03:30:22.166Z","commit":"ee73f1623","node":"v24.19.0","store":{"mb":175,"user_version":0,"tables":353,"pending":{}},"persons":59,"persons_kind_null":59,"kinds_stored":false,"as_is":false,"cold":{"method":"dd iflag=nocache count=0","cached_bytes_after":0},"lanes":["messages","mail","notes","events","crm","business","meetings","tracker"]}
```

| rows | cold ms p50 / p95 | warm ms p50 / p95 | cold MB read p50 / p95 | time-limited |
| --- | --- | --- | --- | --- |
| all, default, start3 (50) | 928 / 1207 | 93 / 133 | 36.7 / 49.3 | 0/50 |
| all, --exact, start3 (50) | 80 / 103 | 18 / 27 | 2.5 / 2.9 | 0/50 |
| messages, default (5) | 367 / 498 | 24 / 30 | 12.6 / 18.2 | 0/5 |
| mail, default (5) | 740 / 951 | 43 / 95 | 27.3 / 34.2 | 0/5 |
| notes, default (5) | 100 / 114 | 15 / 19 | 6.1 / 6.4 | 0/5 |
| events, default (5) | 52 / 58 | 12 / 14 | 2.9 / 3.1 | 0/5 |
| crm, default (5) | 21 / 23 | 8 / 12 | 1.0 / 1.0 | 0/5 |
| business, default (5) | 17 / 17 | 6 / 7 | 0.6 / 0.6 | 0/5 |
| meetings, default (5) | 71 / 85 | 26 / 32 | 3.4 / 3.5 | 0/5 |
| tracker, default (5) | 39 / 40 | 7 / 8 | 1.6 / 2.0 | 0/5 |
