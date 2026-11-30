# Warm A/B of the messages and mail lanes after the cli-core #3519 follow-ups

Medians of 15 warm runs per query, in ms, then their sum. Builds in turns, one process each:

- `before`: cli-core `b2f4e723` (3.6.0, before #3513), on the v81 copy of the bench store;
- `main`: cli-core `6a4375b4` (#3513);
- `after`: the #3519 branch (`994758df`), on the same v82 store as `main`.

## Calm run (07:11, load 4–9), messages lane, earlier copy of warm.ts

```text
1 before 17.0 23.9 19.1 24.4 23.1  sum 108
1 main   22.2 36.0 29.1 36.0 35.9  sum 159
1 after  18.6 31.1 24.8 30.9 29.2  sum 135
2 before 15.9 24.4 18.8 24.8 23.6  sum 108
2 main   21.6 35.9 28.6 35.7 35.8  sum 158
2 after  17.9 29.0 23.5 30.4 29.1  sum 130
3 before 15.6 24.2 19.1 24.1 22.2  sum 105
3 main   21.6 36.8 28.5 35.4 36.7  sum 159
3 after  19.6 29.6 24.3 30.1 34.4  sum 138
```

## Busy run (07:31, load 22–23), warm.ts as committed

```text
messages 1 before: ana 31.2  mar 41.8  inf 27.3  val 38.9  pay 35.0  sum 174 ms
messages 1 main: ana 27.4  mar 58.2  inf 42.7  val 44.6  pay 52.6  sum 225 ms
messages 1 after: ana 29.8  mar 38.2  inf 31.4  val 37.3  pay 43.4  sum 180 ms
messages 2 before: ana 25.8  mar 41.2  inf 28.5  val 34.3  pay 36.7  sum 166 ms
messages 2 main: ana 39.1  mar 69.4  inf 47.4  val 58.3  pay 65.6  sum 280 ms
messages 2 after: ana 33.0  mar 47.4  inf 38.5  val 47.0  pay 46.1  sum 212 ms
messages 3 before: ana 26.7  mar 39.2  inf 29.0  val 37.9  pay 34.8  sum 167 ms
messages 3 main: ana 28.4  mar 60.4  inf 45.9  val 51.5  pay 45.7  sum 232 ms
messages 3 after: ana 19.7  mar 34.4  inf 28.3  val 34.5  pay 33.3  sum 150 ms
mail 1 before: ana 30.3  mar 44.6  inf 31.6  val 42.4  pay 42.3  sum 191 ms
mail 1 main: ana 23.5  mar 40.0  inf 27.4  val 39.3  pay 35.2  sum 165 ms
mail 1 after: ana 17.9  mar 30.8  inf 22.0  val 31.5  pay 27.3  sum 129 ms
mail 2 before: ana 27.0  mar 47.7  inf 33.9  val 41.9  pay 41.3  sum 192 ms
mail 2 main: ana 21.2  mar 38.4  inf 27.1  val 36.5  pay 34.2  sum 157 ms
mail 2 after: ana 19.4  mar 33.4  inf 23.3  val 32.4  pay 28.1  sum 137 ms
mail 3 before: ana 26.3  mar 44.6  inf 34.2  val 44.9  pay 39.5  sum 190 ms
mail 3 main: ana 24.3  mar 102.5  inf 77.5  val 117.1  pay 153.8  sum 475 ms
mail 3 after: ana 67.7  mar 137.1  inf 71.2  val 113.1  pay 64.6  sum 454 ms
```
