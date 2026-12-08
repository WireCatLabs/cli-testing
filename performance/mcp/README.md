# MCP

What the WireCat CLIs' MCP servers send to an agent.

- [tools-search-size](tools-search-size/README.md) — `<cli>_tools_search` answers are 67,000 to 306,000
  characters, past Claude Code's limit for the messengers; the output schema for the first match only, deduplicated,
  brings max's "messages send" to 30,114 (2026-11-28).
- [terminal-parity](terminal-parity/README.md): whether an MCP call behaves as the same command in the terminal.
  About 7,400 cases over tg, max and whatsapp, plus a read of 22 CLIs, found 47 differences. The fixes shipped in
  cli-core 3.19.0 and the CLIs' next releases, and a probe of tg after them found no permission difference left
  (2026-12-08).
