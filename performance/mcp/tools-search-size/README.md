# How big `<cli>_tools_search` answers are, and what would shrink them

Measured 2026-11-28, cli-core 2.0.0 (the files that shape these answers are unchanged in 3.0.0).

## Why this was run

In the agent suite's confirmation case Claude Haiku could not find the send command of max: each
`max_tools_search` answer was too big for Claude Code and came back as "saved to a file"
([model-choice](../../agents/model-choice/README.md#the-confirmation-case-on-haiku-max-2026-11-28)). The question:
how big are these answers in every CLI, where does the size come from, and which change cuts the most without
taking away what the agent needs to pick and call a command.

## Setup

Offline, no server started, no profile, no service called. [measure.mjs](measure.mjs) loads a built CLI's command
program, builds its MCP catalogue with cli-core's own `toolsFromCommands`, then replays cli-core's `search` and the
`tools_search` answer shape for three task queries per CLI, and five variants of that answer:

- **as is**: up to 8 matches, each with its arguments and its output schema;
- **per-schema $defs**: every output schema with its repeated parts moved to `$defs`;
- **top-only + $defs**: the output schema for the first match only, deduplicated;
- **entity name only**: no schema, the name of the answer's type;
- **no output**: no output at all.

```sh
HOME=$(mktemp -d) DBUS_SESSION_BUS_ADDRESS=disabled: node measure.mjs <cli checkout> <dist program file> \
  <messenger|app|memo> <out.json> "send message" "unread messages" "search messages"
node table.cjs <out names...> > tables.md
```

The CLI checkouts must be built against the cli-core they ship with. The three queries per CLI were picked by hand,
not taken from agent transcripts.

## Results

Every answer in characters, in [tables.md](tables.md). Claude Code saves an MCP answer over 25,000 tokens to a
file and warns above 10,000 (its MCP docs). At 3 to 4 characters a token:

| CLIs | As is | Top-only + $defs | No output |
| --- | ---: | ---: | ---: |
| messengers (max, tg, wa) | 129,000 to 306,000 | 19,000 to 32,000 | 8,900 to 18,300 |
| app CLIs and memo | 67,000 to 99,000 | 11,000 to 25,000 | 5,400 to 19,000 |

## What it showed

- **Messenger servers send each match's real output schema**, and the message type is inlined several times in
  each, with no field descriptions. One answer is 129,000 to 306,000 characters, past Claude Code's limit.
- **The app server and memo send no real output schema**: every match carries the same 10,023-character generic
  answer envelope, about 80,000 of every ~88,000 characters, and says nothing about the data.
- **The output schema for the first match only, deduplicated**, brings max's "messages send" from 306,012 to 30,114
  characters. In 37 of the 48 queries the first match was the right command.
- Giving the app server and memo real schemas without the two cuts above would make them bigger (slk 254,000).

## Not measured

- Whether an agent picks and calls commands as well with the smaller answer: that needs the agent suite and the
  model-choice questions run again.
- Queries from real transcripts, and the ranking misses the hand-picked queries found (for example "find contact"
  in hubspot and bitrix24, "unread mail" in mail).

## After: the new answer, measured (2026-11-29)

### Why this was run

The cuts above went into cli-core on the `release/agent-answers` branch. A search now gives at most 5 matches, only
the first 2 with arguments, and no output schema at all. The owner's rule for the change is "not worse for agents".
The question: does the new ranking still put the right command in front of the agent, query by query, and how big
are the answers now.

### Setup

- The same 16 checkouts and 48 queries as above. [after/queries.json](after/queries.json) names each query's right
  command, chosen by hand from each CLI's catalogue. amo and bitrix24 have no command that adds a note to a deal, so
  those 2 queries are not judged. whatsapp-cli did not load (its `node_modules` now holds a newer cli-core than its
  `dist` was built against), so 45 queries ran and 43 are judged.
- [after/measure-after.mjs](after/measure-after.mjs) builds each CLI's catalogue offline from its own `dist` (cli-core
  2.0.0) and answers each query twice: the old 8-match answer, and cli-core's own `searchAnswer` from the branch build.
- "with the keywords" adds the help-example keywords in [after/extra-keywords.json](after/extra-keywords.json) to 5
  commands. This is what the ranking gives once those CLIs add them.
- Command: `CHECKOUTS=<folder of checkouts> CORE=<built cli-core> after/run-all.sh`, then again with
  `extra-keywords.json` as the argument. The results are in [after/results](after/results) and
  [after/results-with-keywords](after/results-with-keywords), and every row is in [after/tables.md](after/tables.md).
- No server was started and no service called. `HOME` was a temporary folder and `DBUS_SESSION_BUS_ADDRESS=disabled:`.

### Results

| | right command first | right command shown |
| --- | ---: | ---: |
| before: 8 matches with output schemas | 36 of 43 | 41 of 43 |
| after: up to 5 matches, cli-core alone | 38 of 43 | 42 of 43 |
| after, with the 5 keywords added | 42 of 43 | 43 of 43 |

No query lost its right command. These queries changed, or were wrong before and still need a keyword:

| CLI | query | right command | before | after | with keywords |
| --- | --- | --- | --- | --- | --- |
| hubspot | find contact | people list | missing | first | first |
| notion | create page | documents create | shown | first | first |
| gcal | free time | calendars busy or `api calendar-freebusy-query` | first (the `api` one; `calendars busy` 7th) | first (`calendars busy`; the `api` one 5th) | same |
| notion | show page | documents show | missing | missing | first |
| attio, hubspot | add a note to a deal | activities create | shown | shown | first |
| bitrix24 | find contact | people list | shown | shown | first |
| mail | unread mail | inbox | shown (7th) | shown (5th) | shown (2nd) |

The keywords to add:

| CLI | command | keywords |
| --- | --- | --- |
| mail | inbox | `unread` |
| notion | documents show | `page` |
| hubspot, attio | activities create | `note` |
| bitrix24 | people list | `find`, `contact` |

Sizes in characters, as JSON text:

| answer | before | after |
| --- | ---: | ---: |
| a search, smallest to largest of the 45 | 67,010 to 306,008 | 863 to 6,573 |
| max "messages send" | 306,008 | 3,296 |
| no words, linear | 95,516 | 5,713 |
| no words, max / tg | 41,132 / 43,820 | 23,626 / 25,561 |
| no words, memo | 46,677 | 28,808 |

### What it showed

- Every search answer is now well under Claude Code's 10,000-token warning, and none is saved to a file.
- The ranking changes that kept quality while cutting from 8 matches to 5:
  - a word that only starts another (`time` in `timer`) counts half;
  - at most 2 commands of a group the task does not name;
  - a tie goes to the command holding the words in more places;
  - `notes` and "note" are one word;
  - the best `api *` command keeps the last place when no hand-written command matched every word;
  - a match is dropped below 45% of the best score, not 50%, so mail's `inbox` stays in the 5.
- The listing with no words is still 23,000 to 29,000 characters in the messengers and memo, which have 250 to 320
  commands and no `api *` group to fold.

### Not measured

- Whether an agent picks and calls commands as well: the Haiku confirmation case and the model-choice questions
  need to run again on the new build.
- The right commands are my picks; the queries are still hand-picked, not from transcripts.
- whatsapp-cli (did not load). Its catalogue is close to max's.
- A real profile with `ask` or `deny` levels adds `availability` to those commands, so real answers are a little
  longer than here.
