# Performance

- [generation](generation/README.md): how much of a new CLI the shared foundation writes — `ydisk` against
  notion-cli, and `attio` from a config file.
- [kit](kit/README.md): an existing CLI moved onto the kit — notion-cli's sync source from `wirecat.config.ts`.
- [search](search/README.md): message and document search quality and speed.
- [runs](runs/README.md): run records — the `runs` commands, and secrets hidden in them by content.
- [documents](documents/README.md): reading documents into text, starting with HTML.
- [mail](mail/README.md): reading a mailbox into the store — Gmail import speed and limits, the sender score
  against Gmail's Spam, and re-indexing after a large rules change.
- [store](store/README.md): the shared SQLite store — filters, migrations, write-lock contention, table sizes.
- [tg](tg/README.md): tg-cli's own commands — importing a Telegram Desktop export of any size, finding public
  chats without joining them, and ranking what `discover` found by words and meaning together.
- [people](people/README.md): cli-core's people list — telling people the owner knows from background ones.
- [crm](crm/README.md): cli-core's CRM sync — how saving deals scales with a portal's size, and how fast a narrowed copy drops a whole portal's contacts. Whether `b24 search all` finds the right deal.
- [output](output/README.md): what each output form costs an agent — `--compact` against JSON, in bytes and
  tokens.
- [events](events/README.md): how processes that share the store learn about each other's changes — polling
  against file watching.
- [agents](agents/README.md): what the CLIs cost the AI agent that reads their answers — output size and meeting workflows.
- [mcp](mcp/README.md): what the CLIs' MCP servers send to an agent — the size of `tools_search` answers, and
  whether an MCP call behaves as the same command in the terminal.
- [tracker](tracker/README.md): issue trackers — linear-cli against its rivals on the same questions.
- [tasks](tasks/README.md): tasks found in messages — duplicate detection.
- [classifiers](classifiers/README.md): message labels (spam, bot, worth remembering) with small local models
  instead of an LLM.
- [desktop](desktop/README.md): WireCat Desktop — how long each page waits for its data, and how fast clicks paint.
- [command-server](command-server/README.md): `commands --serve` for WireCat Desktop — several requests at once
  through one process.
- [startup](startup/README.md): install size and cold start of the five CLIs, and which packages a simple
  command loads.
- [projects](projects/README.md): gathering cited evidence about a project — what it finds against a frozen
  baseline.
- [cli](cli/README.md): what the shared command layer costs every command — the shared-command check — and how
  the `wcat` umbrella command can get onto PATH.
- [calendar](calendar/README.md): gcal and cli-core's calendar engine — start, offline reads on a large store, sync
  cost without the network, MCP.
- [ci](ci/README.md): how long the pull-request checks take, and where the time goes.
- [docs-site](docs-site/README.md): building wirecat.dev — where `next build`'s memory went, and what fixed it.
- [crm](crm/README.md): CRM data across b24 and memo — relationships, deal parts, money and group locks, end to end.
- [memory](memory/README.md): facts that change over time — whether search marks a replaced fact (design).
- [memo](memo/README.md): memo's own lists — paging past 500 rows, what a brief answer saves, and `people list` with kinds kept in the store.
- [funnel](funnel/README.md): wirecat-funnel, the tsnet helper for Tailscale Funnel: whether Tailscale's
  log upload stays off, and Funnel end to end.
- [beeline](beeline/README.md): Beeline Cloud PBX call recordings, starting with local transcription speed.
- [code](code/README.md): code history from GitHub — the `code_*` store design on synthetic data, and the gthb
  agent benchmark (design).
