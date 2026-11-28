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
