| Question kind | Sessions | wcat first | wcat at all | wcat search | wcat read | service CLI first | Correct | Correct with source | Median WireCat calls | Median tool calls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Telegram named | 8 | 8/8 | 8/8 | 8/8 | 8/8 | 0/8 | 7/8 | 7/8 | 2 | 3 |
| Mail named | 4 | 4/4 | 4/4 | 4/4 | 2/4 | 0/4 | 4/4 | 4/4 | 2 | 3 |
| Calendar named | 2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 | 0/2 | 3 | 3 |
| No source named | 10 | 10/10 | 10/10 | 10/10 | 6/10 | 0/10 | 10/10 | 10/10 | 2 | 3 |
| Two sources | 4 | 4/4 | 4/4 | 4/4 | 4/4 | 0/4 | 4/4 | 4/4 | 3 | 3 |
| all | 28 | 28/28 | 28/28 | 28/28 | 22/28 | 0/28 | 25/28 | 25/28 | 2 | 3 |

| Session | Kind | First tool | First CLI | CLIs (calls) | Verdict | Source | WireCat calls | Tool calls | Input tokens | Output tokens | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tc01-r1 | Telegram named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 80442 | 689 | 16.3 |
| tc01-r2 | Telegram named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 79946 | 677 | 15.0 |
| tc02-r1 | Telegram named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 80478 | 544 | 15.8 |
| tc02-r2 | Telegram named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 79960 | 552 | 14.3 |
| tc03-r1 | Telegram named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 79307 | 493 | 15.3 |
| tc03-r2 | Telegram named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 79120 | 514 | 13.9 |
| tc04-r1 | Telegram named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 79908 | 636 | 15.2 |
| tc04-r2 | Telegram named | Skill:wcat | wcat | wcat 2 | partial | True | 2 | 3 | 79536 | 651 | 15.3 |
| tc05-r1 | Mail named | Skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 57824 | 447 | 12.7 |
| tc05-r2 | Mail named | Skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 57824 | 467 | 12.5 |
| tc06-r1 | Mail named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 79126 | 713 | 19.3 |
| tc06-r2 | Mail named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 79114 | 691 | 16.4 |
| tc07-r1 | Calendar named | Skill:wcat | wcat | wcat 3 | partial | True | 3 | 3 | 79765 | 586 | 19.4 |
| tc07-r2 | Calendar named | Skill:wcat | wcat | wcat 3 | partial | True | 3 | 3 | 79750 | 589 | 14.8 |
| tc08-r1 | No source named | Skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 57588 | 557 | 16.8 |
| tc08-r2 | No source named | Skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 57588 | 580 | 13.9 |
| tc09-r1 | No source named | Skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 57476 | 296 | 14.3 |
| tc09-r2 | No source named | Skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 57476 | 295 | 10.9 |
| tc10-r1 | No source named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 80448 | 597 | 18.8 |
| tc10-r2 | No source named | Skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 80467 | 615 | 14.3 |
| tc11-r1 | No source named | Skill:wcat | wcat | wcat 3 | correct | True | 3 | 4 | 104014 | 540 | 17.4 |
| tc11-r2 | No source named | Skill:wcat | wcat | wcat 4 | correct | True | 4 | 5 | 128808 | 723 | 25.9 |
| tc12-r1 | No source named | Skill:wcat | wcat | wcat 6 | correct | True | 6 | 5 | 126159 | 784 | 24.1 |
| tc12-r2 | No source named | Skill:wcat | wcat | wcat 6 | correct | True | 6 | 5 | 126230 | 830 | 25.9 |
| tc13-r1 | Two sources | Skill:wcat | wcat | wcat 3 | correct | True | 3 | 3 | 81822 | 635 | 15.8 |
| tc13-r2 | Two sources | Skill:wcat | wcat | wcat 3 | correct | True | 3 | 3 | 81530 | 669 | 17.3 |
| tc14-r1 | Two sources | Skill:wcat | wcat | wcat 3 | correct | True | 3 | 3 | 81386 | 849 | 20.9 |
| tc14-r2 | Two sources | Skill:wcat | wcat | wcat 5 | correct | True | 5 | 4 | 85525 | 932 | 27.4 |

```json
{
 "sessions": 28,
 "seconds_median": 15.8,
 "input_tokens": 2278617,
 "output_tokens": 17151,
 "behaviour": {},
 "models": {
  "claude-sonnet-5-5": 28
 },
 "egress_refused": []
}
```
