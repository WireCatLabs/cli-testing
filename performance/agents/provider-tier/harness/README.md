# Provider-tier round: helper scripts

Small helpers the [provider-tier](../README.md) round ran beside wcatbench's `scripts/provider-tier/` runner
([wcatbench #60](https://github.com/WireCatLabs/wcatbench/pull/60)). They read the round's run folder and print
counts or move refused sessions aside. They call no model.

| Script | What it does |
|---|---|
| `env.sh` | The round's environment. Set `PT_DIR` (the round folder) and `WT` (a wcatbench checkout), then source it |
| `set_aside.py` | Renames sessions a provider refused for quota, so the next window runs them again |
| `gates.py` | Gate scan: invalid sessions, leaks, web use, other tools, owner strings (`PT_OWNER_MARKERS`, comma list), hosts |
| `usage.py` | Sessions and token totals per cell |
| `strata.py` | Right answers per question type per cell, from a joint `tables.json` and [selection.json](../selection.json) |
| `render.py` | A joint `tables.json` as the README's Markdown tables |
| `cellq.py` | One cell's answers and both judges' verdicts for given questions (needs `WT`) |
| `skill_table.py` | Per arm: wcat skill in the recorded skill index, loaded, loaded before the first wcat call |
| `pooled.py` | Top minus small tier pooled over Claude and Codex, Kimi, and all 3, from a joint `tables.json` (needs `WT`) |
| `thirds_effect.py` | Right runs the third reads added per cell, on answerable and no-answer questions (needs `WT`, `PT_DIR`) |
| `agy-signin` | Signs the Antigravity CLI into a file inside `PT_DIR`, never the keyring; prints only yes or no |

```sh
export PT_DIR=<round folder> WT=<wcatbench checkout> PT_OWNER_MARKERS=<comma list>
. ./env.sh
python3 -I usage.py
python3 -I gates.py heldout-1 heldout-2
```

The data is memory-r3's synthetic archive. Its held-out sets are sealed, so the round's judge sheets, interim
verdicts, logs, design and pilot reviews and the post's fact list are kept in the private `cli-private` repository,
`reports/wcat-provider-tier/`. The run folders (sessions and transcripts) and the stores stay on the machine that ran
the round; the stores rebuild with wcatbench's memory-r3 builder.
