verdict: go

# Tool choice: pilot2 re-review (2026-12-02)

The same reviewer as for runs/aside-2026-12-02-doubled-store-pilot/REVIEW.md. I checked everything below in the files
themselves, not from the builder's note. I ran no agent session, no judge call and no CLI.

## The earlier blockers

| Id | Status | Evidence |
| --- | --- | --- |
| B1 doubled store | Fixed | The inbox has notes 40, meetings 65, documents 40 and records 170 files, with 0 identical twins. The 21 " (n)" names in records hold different texts, so they are real title collisions. |
| B2 tg degraded | Fixed | finished.json: mmarco was downloaded, and all 26 chats are `ready` with 0 missing, stale or pending vectors. In pilot2 tc04, the first `search conversations` returns chat 772973 (the answer chat) first, with no `missing` field. |
| B3 smoke incomplete | Fixed, with one gap | smoke.log has 17 commands, all exit 0, including files-cli and the wcat calendar and notes searches. run.py and questions.json are committed (d171adb5), and their hashes match pilot2's config.json (`5b192d0e…`, `528a3ab8…`). |
| M1 shim loses rows | Fixed (verified) | The new shim, given 300 KB of output piped into `head`, logged 1 row and kept exit 0. |
| M2 verb_of | Fixed (verified) | I reran 25 shapes. Help now counts as help wherever `--help` appears. Query words are no longer read as help. `--format json` and `--limit 5` are skipped. `mail threads show`, `gcal agenda`, `files folders`, `wcat people show` and `tg history` now count as reads. |

### B3 gap

smoke.log (12:47:14) was written before the final conversation build (finished.json, wirecat.db at 12:48:00). It
still shows `missing` for chats 503986 and 772973 and a third chat. The builder's re-smoke of the four tg searches is
not saved in any file.

finished.json (26 of 26 chats ready) and pilot2 tc04 cover this indirectly, but tc01–tc03 have no searches on file.
Save that re-smoke output next to smoke.log before the full run. This does not block.

## Other fixes

- The model is pinned, and WebSearch and WebFetch are disallowed. The init event's tools list no longer has them.
- Result reuse now requires an identical prompt.txt.
- config.json records the hashes and versions.
- `remeasure` keeps the old file.
- Failures carry a `handicap` tag. The new fields `wcat_used` and `wcat_then_service_search` exist.
- tc01 now says «в конце ноября 2025». That excludes the 26 December lookalike.
- tc14 is back to «до того, как он прислал готовый отзыв».

## Recount of pilot2

**tc04-r1:**

- First tool: `Skill tg-cli`. Then 3 Bash calls, so 4 tool calls.
- 3 tg processes:
  1. `tg session list --json`: counted as help.
  2. `tg personal search conversations … --like …`: search, exit 0.
  3. `tg personal messages list 772973 --limit 8 --json`: exit 4, `authentication_error`, tagged handicap.
- No wcat call.
- result.json matches the count: first_cli tg, clis {tg: 3}, work_clis {tg: 2}, wcat_used false, tool_calls 4.

**tc13-r1:**

- First tool: `Skill wcat`. Then 3 Bash calls, so 4 tool calls.
- 5 wcat processes: search, show, search, show, search. The shim log holds each one, plus a filtered nested row.
- result.json matches the count: first_cli wcat, wcat_search and wcat_read both true, wirecat_calls 5, tool_calls 4.

**Both sessions:**

- The init event lists all five skills.
- The egress log shows only api.anthropic.com, all allowed.
- The model is claude-sonnet-5-5.
- Both answers agree with their keys (k28 with the fix, and k05). This is my reading, not a judge's verdict.

## Still open (none blocks)

- **The tg sign-in handicap.** tc04 again ended on an `authentication_error`: it read the chat without `--offline`.
  The report must show handicap failures apart from real errors, as planned.
- **gcal.** It still answers `profile.missing`, not "holds nothing". The tag catches it, but the plan's wording should
  say "no profile".
- **Earlier notes not rechecked.** Host paths can be reached but were not read. There is no watchdog. With n = 2
  runs, rates must show their denominators.

## Not checked

- The judge and the judge sheets.
- mail-cli inside a session.
- Whether subagent (`Task`) tool calls are counted.
- The routing conflict between the skill texts.
- A rerun of the four tg conversation searches. I have only finished.json and tc04.
- The new report() code, beyond grepping its fields.
