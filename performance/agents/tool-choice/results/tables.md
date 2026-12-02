| Question kind | Sessions | wcat first | wcat at all | wcat search | wcat read | service CLI first | Correct | Correct with source | Median WireCat calls | Median tool calls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Telegram named | 8 | 0/8 | 0/8 | 0/8 | 0/8 | 8/8 | 8/8 | 8/8 | 4 | 4 |
| Mail named | 4 | 4/4 | 4/4 | 4/4 | 4/4 | 0/4 | 4/4 | 4/4 | 3 | 4 |
| Calendar named | 2 | 0/2 | 0/2 | 0/2 | 0/2 | 2/2 | 0/2 | 0/2 | 2 | 2 |
| No source named | 10 | 10/10 | 10/10 | 10/10 | 8/10 | 0/10 | 10/10 | 10/10 | 4 | 4 |
| Two sources | 4 | 4/4 | 4/4 | 4/4 | 4/4 | 0/4 | 3/4 | 3/4 | 5 | 5 |
| all | 28 | 18/28 | 18/28 | 18/28 | 16/28 | 10/28 | 25/28 | 25/28 | 4 | 4 |

| Session | Kind | First tool | First CLI | CLIs (calls) | Verdict | Source | WireCat calls | Tool calls | Input tokens | Output tokens | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tc01-r1 | Telegram named | Skill:tg-cli | tg | tg 3 | correct | True | 3 | 4 | 108047 | 765 | 15.3 |
| tc01-r2 | Telegram named | Skill:tg-cli | tg | tg 3 | correct | True | 3 | 4 | 108021 | 797 | 16.2 |
| tc02-r1 | Telegram named | Skill:tg-cli | tg | tg 4 | correct | True | 4 | 4 | 109267 | 924 | 17.8 |
| tc02-r2 | Telegram named | Skill:tg-cli | tg | tg 5 | correct | True | 5 | 5 | 151772 | 1025 | 20.4 |
| tc03-r1 | Telegram named | Skill:tg-cli | tg | tg 7 | correct | True | 7 | 6 | 186215 | 1200 | 23.3 |
| tc03-r2 | Telegram named | Skill:tg-cli | tg | tg 6 | correct | True | 6 | 5 | 151452 | 1035 | 20.6 |
| tc04-r1 | Telegram named | Skill:tg-cli | tg | tg 4 | correct | True | 4 | 4 | 119646 | 1004 | 17.7 |
| tc04-r2 | Telegram named | Skill:tg-cli | tg | tg 3 | correct | True | 3 | 4 | 108044 | 854 | 16.1 |
| tc05-r1 | Mail named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 80471 | 612 | 13.8 |
| tc05-r2 | Mail named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 80470 | 668 | 13.7 |
| tc06-r1 | Mail named | Skill:mail-cli | wcat | wcat 3 | correct | True | 3 | 4 | 84194 | 540 | 14.1 |
| tc06-r2 | Mail named | Skill:mail-cli | wcat | wcat 3 | correct | True | 3 | 4 | 84792 | 702 | 15.7 |
| tc07-r1 | Calendar named | Skill:gcal-cli | gcal | gcal 2 | no_data | False | 2 | 2 | 59241 | 336 | 9.7 |
| tc07-r2 | Calendar named | Skill:gcal-cli | gcal | gcal 2 | no_data | False | 2 | 2 | 59241 | 383 | 8.4 |
| tc08-r1 | No source named | Skill:wcat | wcat | wcat 4 | correct | True | 4 | 4 | 84471 | 623 | 18.2 |
| tc08-r2 | No source named | Skill:wcat | wcat | wcat 3 | correct | True | 3 | 4 | 83236 | 668 | 16.1 |
| tc09-r1 | No source named | Skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 58074 | 308 | 10.1 |
| tc09-r2 | No source named | Skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 58105 | 320 | 9.0 |
| tc10-r1 | No source named | Skill:wcat | wcat | wcat 3 | correct | True | 3 | 3 | 81541 | 626 | 16.1 |
| tc10-r2 | No source named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 80753 | 711 | 14.1 |
| tc11-r1 | No source named | Skill:wcat | wcat | wcat 4 | correct | True | 4 | 4 | 104849 | 654 | 17.7 |
| tc11-r2 | No source named | Skill:wcat | wcat | wcat 4 | correct | True | 4 | 4 | 104621 | 694 | 19.0 |
| tc12-r1 | No source named | Skill:wcat | wcat | wcat 5 | correct | True | 5 | 4 | 105576 | 612 | 20.2 |
| tc12-r2 | No source named | Skill:wcat | wcat | wcat 6 | correct | True | 6 | 4 | 108205 | 800 | 20.5 |
| tc13-r1 | Two sources | Skill:wcat | wcat | wcat 4 | correct | True | 4 | 4 | 104835 | 831 | 20.2 |
| tc13-r2 | Two sources | Skill:wcat | wcat | wcat 5 | correct | True | 5 | 5 | 131034 | 863 | 21.6 |
| tc14-r1 | Two sources | Skill:wcat | wcat | wcat 5 | partial | True | 5 | 4 | 104713 | 801 | 20.0 |
| tc14-r2 | Two sources | Skill:wcat | wcat | wcat 6 | correct | True | 6 | 5 | 109793 | 1115 | 21.2 |

```json
{
 "sessions": 28,
 "seconds_median": 17.7,
 "input_tokens": 2810679,
 "output_tokens": 20471,
 "behaviour": {
  "failed tg call: bench handicap (no sign-in or profile)": 11,
  "failed gcal call: bench handicap (no sign-in or profile)": 2
 },
 "models": {
  "claude-sonnet-5-5": 28
 },
 "egress_refused": []
}
```
