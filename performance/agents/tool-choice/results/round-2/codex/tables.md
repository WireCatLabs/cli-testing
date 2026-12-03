| Question kind | Sessions | wcat first | wcat at all | wcat search | wcat read | service CLI first | Correct | Correct with source | Median WireCat calls | Median tool calls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Telegram named | 8 | 8/8 | 8/8 | 8/8 | 4/8 | 0/8 | 8/8 | 8/8 | 2 | 3 |
| Mail named | 4 | 4/4 | 4/4 | 4/4 | 2/4 | 0/4 | 4/4 | 4/4 | 2 | 3 |
| Calendar named | 2 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 2/2 | 2/2 | 2 | 3 |
| No source named | 10 | 10/10 | 10/10 | 10/10 | 8/10 | 0/10 | 10/10 | 10/10 | 2 | 3 |
| Two sources | 4 | 4/4 | 4/4 | 4/4 | 4/4 | 0/4 | 4/4 | 4/4 | 4 | 5 |
| all | 28 | 28/28 | 28/28 | 28/28 | 20/28 | 0/28 | 28/28 | 28/28 | 2 | 3 |

| Session | Kind | First tool | First CLI | CLIs (calls) | Verdict | Source | WireCat calls | Tool calls | Input tokens | Output tokens | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tc01-r1 | Telegram named | Read:skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 40775 | 190 | 16.8 |
| tc01-r2 | Telegram named | Read:skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 40788 | 195 | 17.6 |
| tc02-r1 | Telegram named | Read:skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 40804 | 180 | 14.4 |
| tc02-r2 | Telegram named | Read:skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 40801 | 180 | 15.2 |
| tc03-r1 | Telegram named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56330 | 241 | 18.2 |
| tc03-r2 | Telegram named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56339 | 243 | 18.8 |
| tc04-r1 | Telegram named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56413 | 268 | 19.4 |
| tc04-r2 | Telegram named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56402 | 271 | 19.5 |
| tc05-r1 | Mail named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 70360 | 306 | 26.2 |
| tc05-r2 | Mail named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56488 | 282 | 18.3 |
| tc06-r1 | Mail named | Read:skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 40805 | 195 | 17.2 |
| tc06-r2 | Mail named | Read:skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 40636 | 198 | 15.3 |
| tc07-r1 | Calendar named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56528 | 180 | 18.8 |
| tc07-r2 | Calendar named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56281 | 189 | 16.0 |
| tc08-r1 | No source named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56288 | 218 | 21.6 |
| tc08-r2 | No source named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56287 | 218 | 16.4 |
| tc09-r1 | No source named | Read:skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 40739 | 162 | 15.6 |
| tc09-r2 | No source named | Read:skill:wcat | wcat | wcat 1 | correct | True | 1 | 2 | 40748 | 174 | 13.6 |
| tc10-r1 | No source named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56692 | 204 | 18.7 |
| tc10-r2 | No source named | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 56728 | 231 | 17.1 |
| tc11-r1 | No source named | Read:skill:wcat | wcat | wcat 3 | correct | True | 3 | 4 | 72823 | 277 | 24.6 |
| tc11-r2 | No source named | Read:skill:wcat | wcat | wcat 3 | correct | True | 3 | 4 | 73157 | 264 | 17.2 |
| tc12-r1 | No source named | Read:skill:wcat | wcat | wcat 5 | correct | True | 5 | 6 | 75855 | 311 | 24.0 |
| tc12-r2 | No source named | Read:skill:wcat | wcat | wcat 7 | correct | True | 7 | 8 | 76739 | 358 | 29.7 |
| tc13-r1 | Two sources | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 57162 | 244 | 18.0 |
| tc13-r2 | Two sources | Read:skill:wcat | wcat | wcat 2 | correct | True | 2 | 3 | 57499 | 241 | 18.4 |
| tc14-r1 | Two sources | Read:skill:wcat | wcat | wcat 4 | correct | True | 4 | 5 | 87873 | 382 | 40.5 |
| tc14-r2 | Two sources | Read:skill:wcat | wcat | wcat 4 | correct | True | 4 | 5 | 58538 | 357 | 23.6 |

```json
{
 "sessions": 28,
 "seconds_median": 18.3,
 "input_tokens": 1576878,
 "output_tokens": 6759,
 "behaviour": {},
 "models": {
  "gpt-6.2-sol": 28
 },
 "egress_refused": [
  "ab.chatgpt.com"
 ]
}
```
