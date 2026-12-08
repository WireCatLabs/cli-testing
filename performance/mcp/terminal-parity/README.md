# Does a command over MCP behave as it does in the terminal?

Audit run 2026-12-08, before and after the fixes it led to. The probe script is
[mcp_terminal_parity.py](mcp_terminal_parity.py).

## Why this was run

The first real users run WireCat through MCP. One early user's agent used `tg_read` on a profile with
`messages: readonly` and hit a bug: a download was refused over MCP but allowed in the terminal. The user built a
separate MCP server and a second Telegram session to work around it.

On the same day the CLIs moved to a new rule (cli-core 3.18.0): `readonly` forbids only a change at the source.
Downloads, transcription and writes on this computer count as reads. The MCP `<cli>_read` tool runs local writes,
and `<cli>_write` refuses them. That rule had to hold the same way on both paths, in every CLI.

The question: for the same command, profile and permission level, does an agent over MCP get what a person in the
terminal gets, with only the differences we chose on purpose? The answer fed the fixes listed below and the
releases that carried them.

## Setup

- Machine: AMD Ryzen AI 9 HX 370, 24 threads, 59 GB RAM, Ubuntu 26.04, Node 24, system Python 3.14.
- No sign-in and no account. Every run had a throwaway config, state folder and `HOME`, a profile that exists only
  there, and `DBUS_SESSION_BUS_ADDRESS=disabled:` so the system keyring was out of reach. Only inputs that are
  refused before a command runs were sent, plus reads that fail for lack of a sign-in. Without a sign-in, a command
  that passes the permission check stops at connect, so every refusal seen is the permission check's own.
- Commands whose run reaches past the throwaway folders (a global install, the host's service manager, a model
  download, a call to another service) were compared by their catalogue entry only, never run. A throwaway `HOME` does
  not stop those.

### The probe (tg, max, whatsapp)

Builds, each against a tarball packed from cli-core main at
[`7251f732d`](https://github.com/WireCatLabs/cli-core/commit/7251f732d) (3.18.0):

| CLI | Source | Version |
| --- | --- | --- |
| tg | branch `feat/readonly-source-only` | 0.144.11 |
| max | branch `feat/readonly-source-only` | 0.130.1 |
| whatsapp (`wa`) | main | 0.56.1 |

```sh
/usr/bin/python3 -I mcp_terminal_parity.py --root <work folder> \
  --cli tg=<tg checkout>/dist/bin/tg.js:WCTG:TG \
  --cli max=<max checkout>/dist/bin/max.js:WCMAX:MAX \
  --cli wa=<whatsapp checkout>/dist/bin/wa.js:WCWA:WA
/usr/bin/python3 -I mcp_terminal_parity.py --root <work folder> --cli ... --report
```

On 2026-12-08 the variables were still named `TG_*`, `MAX_*` and `WA_*`. The CLIs read only the `WC` names now, so
the script sets the new names and strips both.

Per CLI the script:

1. **Reach**: looks up every runnable terminal command (`commands --json`, less `mcp: false`, long-running and `bot`
   commands) through `<cli>_tools_search` by its exact name.
2. **Arguments**: compares positionals and options with the tool's input schema (names, required, choices, defaults,
   owner-only options).
3. **Routing**: compares the tool (`_read` or `_write`) with the command's declared effects.
4. **Errors**: sends the same bad input both ways (an unknown option, a missing argument, the wrong one of `_read`
   and `_write`, a read without a sign-in) and compares the error codes.
5. **Permissions**: for seven profile variants (default, `messages: readonly`, `messages: deny`, `messages: ask`,
   `messages: readonly` with `messages.download: allow`, five top keys at `readonly`, and the read-only lock
   variable), runs the least input that passes both parsers and compares the terminal's decision, the MCP call's
   decision and what the catalogue says about the command.
6. **stdout**: checks that every line the MCP server writes is a JSON-RPC message.

### The per-CLI read (every other CLI)

The code of each CLI was read for its own permission checks, routing and docs, and each finding was checked by a
small probe on a built CLI under the same throwaway setup. Those probes were one-off scripts and are not published
here. CLIs read: tg, max, whatsapp, mail, slack, zoom, drive, gcal, notion, files, asterisk, beeline, bitrix24, amo,
attio, hubspot, github, linear, linkedin, wordpress, ydisk and wcat.

## Results

### Calls made

| Run | Compared cases |
| --- | ---: |
| probe, tg | 2,671 |
| probe, max | 2,468 |
| probe, whatsapp | 2,217 |
| probe after the fixes, tg | 2,647 |
| per-CLI read, tg, max, whatsapp, mail, slack | about 1,800 MCP calls |

A compared case is one terminal run and one MCP call for the same input, or an MCP call alone where the check has no
terminal side (the wrong one of `_read` and `_write`). The command lookups (829 in the first run) come on top.

### Before the fixes

| | tg | max | whatsapp |
| --- | ---: | ---: | ---: |
| terminal commands in MCP scope | 299 | 279 | 251 |
| found over MCP by exact name | 299 | 279 | 247 |
| bad input, same error code | 487 | 446 | 395 |
| bad input, error code differs | 2 | 0 | 0 |
| permission rows run, per variant | 269 | 249 | 225 |
| refused only over MCP by `mcp.authority` (intended) | 25 | 23 to 25 | 14 |
| `messages: deny`, terminal and MCP decide differently | 6 | 0 | 6 |
| five keys `readonly`, terminal and MCP decide differently | 5 | 0 | 5 |
| read-only lock, catalogue offers what the call refuses | 33 | 32 | 32 |
| stray lines on stdout | 0 | 0 | 0 |

The lock row counts one command that was offered and always refused in every variant.

### After the fixes (tg only)

tg 0.145.0 built against a cli-core packed from the
[cli-core#3870](https://github.com/WireCatLabs/cli-core/pull/3870) branch, released as 3.19.0:

| | tg before | tg after |
| --- | ---: | ---: |
| argument differences | 27 | 6 |
| bad input, error code differs | 2 | 0 |
| any variant, terminal and MCP decide differently | 11 | 0 |
| read-only lock, catalogue offers what the call refuses | 33 | 2 |
| stray lines on stdout | 0 | 0 |

The two lock rows left are `messages download` and `store backup`. They stay listed on purpose: a scheduled run's
work folder is a legal place for their file, and both paths refuse the same way elsewhere.

## What it showed

- **The early user's bug was real and live in the published CLIs**, not only in a branch: tg 0.144.11, max 0.130.1
  and whatsapp 0.56.1 refused `messages download` under `readonly` through both `_read` and `_write`, while the
  terminal ran it. drive and zoom had their own permission checks that sent the agent from one tool to the other
  with no way out.
- **Every terminal command was reachable over MCP** in tg and max. In whatsapp four commands the messenger cannot do
  were missing, and MCP answered "no command" instead of the reason.
- **The MCP server never wrote a stray line to stdout** in any CLI probed, and every server started with no sign-in.
- **Most differences were in the shared layer**, so one cli-core change fixed them for every CLI: refusals without
  the owner's fix line, terminal flag names where an agent sees field names, defaults missing from the schemas,
  and a catalogue that offered commands every call refused.

### Findings in the shared layer (cli-core)

Ids as in [cli-core#3870](https://github.com/WireCatLabs/cli-core/pull/3870). 0 blockers, 5 bugs, 7 minor
differences, 4 doc findings.

| Ids | What differed | Fixed in |
| --- | --- | --- |
| core MCP-1 | an MCP refusal dropped the fix line the terminal gives | cli-core#3870, 3.19.0 |
| core MCP-2 | `ask` was shown as "asks first", but over MCP the command runs | cli-core#3870, 3.19.0 |
| core MCP-3, MCP-4 | flag names in what an agent reads, defaults missing from the schemas | cli-core#3870, 3.19.0 |
| core MCP-5 | a download over MCP landed in the server's working folder | cli-core#3870, 3.19.0 (saves to `~/Downloads`) |
| core MCP-6, MCP-15 | `deny` and `store.*` levels stopped some commands only over MCP | cli-core#3870, 3.19.0, and [max-cli#1058](https://github.com/WireCatLabs/max-cli/pull/1058) drops max's own check |
| core MCP-7 | `mcp serve --http` beside a running serve opened a second connection | cli-core#3870, 3.19.0 |
| core MCP-8 to MCP-13 | a command offered and always refused, an unknown profile blamed on the sign-in, argument order, a crash on a bad file, "no command" instead of the reason, a description written twice | cli-core#3870, 3.19.0 |
| core MCP-14 | under the read-only lock the catalogue offered local writes the call refused | cli-core#3870, 3.19.0, partly (two rows left on purpose, above) |
| core MCP-16 | tg's own skill said MCP tools are written by hand | [tg-cli#987](https://github.com/WireCatLabs/tg-cli/pull/987) |

### Findings in the CLIs' own code

31 findings: 4 blockers, 7 bugs, 15 minor differences, 5 doc findings. Ids as in the CLI pull requests below.

| Ids | What differed | Fixed in |
| --- | --- | --- |
| CLI MCP-1 to MCP-4 (blockers) | a download or other local write under `readonly` refused over MCP, or bounced between `_read` and `_write` | whatsapp 0.57.0 ([#466](https://github.com/WireCatLabs/whatsapp-cli/pull/466)), tg 0.145.0 ([#985](https://github.com/WireCatLabs/tg-cli/pull/985)), max 0.131.0 ([#1056](https://github.com/WireCatLabs/max-cli/pull/1056)), drive 0.83.0 ([#449](https://github.com/WireCatLabs/drive-cli/pull/449)), zoom 0.88.0 ([#451](https://github.com/WireCatLabs/zoom-cli/pull/451)) |
| CLI MCP-6, MCP-7, MCP-8, MCP-12, MCP-15 | a CLI's own permission check or store opening still followed the old rule | ydisk 0.13.0 ([#91](https://github.com/WireCatLabs/ydisk-cli/pull/91)), bitrix24 0.37.1 ([#254](https://github.com/WireCatLabs/bitrix24-cli/pull/254)), zoom 0.88.0, files 0.8.0 ([#77](https://github.com/WireCatLabs/files-cli/pull/77)) |
| CLI MCP-10, MCP-18, MCP-20, MCP-21 | the catalogue offered commands or options every call refused | [slack-cli#71](https://github.com/WireCatLabs/slack-cli/pull/71), [files-cli#80](https://github.com/WireCatLabs/files-cli/pull/80), [cli-core#3873](https://github.com/WireCatLabs/cli-core/pull/3873) (3.19.0) |
| CLI MCP-23 | an export field described as a path takes a file name over MCP | [drive-cli#452](https://github.com/WireCatLabs/drive-cli/pull/452) |
| CLI MCP-13, MCP-14, MCP-27 | docs described the old `readonly` rule | mail 0.45.0 ([#245](https://github.com/WireCatLabs/mail-cli/pull/245)), whatsapp 0.57.0, tg 0.145.0, bitrix24 0.37.1 |
| CLI MCP-5, MCP-11, MCP-24 | the `wcat` umbrella's own MCP server: the lock, long calls, the meaning of `readonly` | open, waiting on an owner decision |
| CLI MCP-9 | a client that learnt the old routing gets "call it with `_read`" | by design (the 3.18 rule) |
| the rest | slower commands without a time limit over MCP, a hint that names an env variable, a dead helper, docs in CLIs that move to 3.18 later, a few routing details | open, minor, or by design |

Fixes merged on main after the last release reach npm with each CLI's next release: tg, max, whatsapp, drive,
slack and files moved to cli-core 3.19.0 on main. zoom 0.89.0, mail 0.46.0 and beeline 0.13.0 already ship it.

## Not measured

- **Anything after a successful connect.** No sign-in was used, so real downloads, the relay through a running
  `serve`, pagination of real lists and the 45 second cut on a real sync were read in the code, not run.
- **max and whatsapp after the fixes.** Only tg was probed again. The fixes are in the shared layer, so the same
  result is likely, not shown.
- **HTTP transport** (`mcp serve --http`) and servers with `--profiles`.
- **The `*` ceiling.** It is set outside a profile's `permissions`, so the probe used five top keys instead.
- **The per-CLI read is not repeatable from this page.** Its probes were one-off and are not published.
- The raw rows of these runs stay private: an error text in them named things on the test machine.
