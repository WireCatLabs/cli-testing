# Output size: what `--json=<fields>`, `--brief` and `--jsonl` save an agent

Measured 2026-10-15 with tg 0.56.0 and memo 0.32.0, for the "Search efficiently" page of the CLI docs.

## Why we ran it

The owner wants agents to spend fewer tokens reading the CLIs' answers. The docs page "Search efficiently"
recommends trimming output (`--json=<fields>`, `--brief`, `--jsonl`) but gave no numbers, and nobody had checked
that each option does what the page says on every command. The owner decided (NEED-1099 A, NEED-1122 A) to
measure first and let the page and a blog post quote the result.

The question: how much does each option cut from the answer, compared with a full `--json`?

## Setup

- AMD Ryzen AI 9 HX 470, Linux 7.0, Node v24.19.0. tg 0.56.0 and memo 0.32.0, installed from npm into a scratch
  folder (`npm i --prefix <dir> @wirecat/tg-cli@0.56.0 @wirecat/cli-memo`).
- Synthetic store, made by [`seed.ts`](seed.ts): 5,000 invented messages in five chats (one private, four
  groups), 1,000 each, about 110 characters per message. Every 25th message has an invented phone number and
  address (`example.test`), so `mentions` has something to list. No real account, name or message is used.
  HOME, XDG_*, `MESSAGING_STORE`, `TG_STATE_DIR` and `WIRECAT_STATE_DIR` point at a throwaway folder.
- Read only, from the store, `--offline` for tg. No network.
- Each answer is measured in bytes of stdout. Tokens are bytes / 4. No tokenizer is installed here, so these are
  estimates, not counts.
- "Human" is what a terminal shows, captured through a pty with colour off and 120 columns. A pipe gives JSON from
  tg, so the human text needs the pty.
- 3 rounds per command and option. Every round gave the same bytes.
- Run: `node seed.ts <cli-core dir> <store.db> <tg state dir>`, then `bash run.sh 3`
  ([`seed.ts`](seed.ts), [`run.sh`](run.sh)). The header of `run.sh` lists the variables.

## Results

Bytes of one answer, tokens in brackets. "Trimmed" is `--json=<three useful fields>`: `ref,timestamp,excerpt` for
searches, `ref,timestamp,text` for `messages list`, `ref,title` for `chats list`, `at,locator` for
`contacts timeline`, `kind,value,locator` for `mentions list`.

| Command | `--json` | trimmed | saved | `--jsonl` | human text |
|---|---|---|---|---|---|
| `tg search messages heron --limit 20` | 6,669 (1,667) | 4,628 (1,157) | 31% | 6,529 | 17,500 |
| `tg messages list 1 --limit 50` | 21,122 (5,280) | 10,271 (2,567) | 51% | 22,024 | 8,171 |
| `tg chats list` (5 chats) | 976 (244) | 414 (103) | 58% | 1,026 | 260 |
| `tg contacts timeline Alice --limit 20` | 4,638 (1,159) | 1,778 (444) | 62% | 4,825 | 2,730 |
| `tg mentions list --limit 20` | 5,774 (1,443) | 2,065 (516) | 64% | 5,999 | 1,988 |
| `memo search all heron --limit 20` | 7,194 (1,798) | 4,313 (1,078) | 40% | not accepted | 2,934 |
| `memo search messages heron --limit 20` | 6,149 (1,537) | 4,108 (1,027) | 33% | not accepted | 3,835 |

`--brief` and `--full`:

| Command | `--json --brief` | `--json --full` | human `--brief` |
|---|---|---|---|
| every tg command above | same as `--json` | same as `--json` | same as human |
| `memo search all` | same as `--json` | same as `--json` | same as human (2,934) |
| `memo search messages` | 5,749 (7% less) | same as `--json` | 3,555 (7% less) |

## What it showed

- `--json=<fields>` is the option that works everywhere. It cut 31% to 64% on these commands. The saving is
  bigger where the full row carries many fields an agent rarely needs (`mentions`, `contacts timeline`,
  `chats list`) and smaller where the one useful field is long text (searches: the excerpt is most of the bytes).
- `messages list` is its best use: `ref,timestamp,text` drops sender ids, provider, account, chat id,
  `edited_at`, `attachments`, `reply_to`, `forwarded_from` and `reactions` from every row, and halves the answer.
- `--jsonl` does not shrink anything. It is 2% smaller on a search and 4% to 5% larger on lists, because each row
  repeats its own envelope. It is for streaming and `jq`, not for saving tokens. memo does not accept it.
- `--brief` did nothing to tg's answers, in JSON or in text. On `memo search messages` it saved 7% of the text
  and of the JSON; on `memo search all` it changed nothing, because the default text is already the brief shape.
  The tg help says `--brief` is for found messages and mail, so a docs page should not offer it as a general trim.
- Against the human text, JSON is bigger on most lists (`messages list` 2.6 times, `mentions` 2.9 times), and
  smaller on tg searches, where the terminal shows surrounding messages next to each hit (17,500 bytes for 20
  hits). An agent that reads a terminal pays for that context whether it wants it or not.
- On a 20-hit search the trimmed JSON is about 500 tokens fewer than the full JSON. The bigger lever is `--limit`,
  which was not varied here.

## Not measured

- Real tokenizer counts. Tokens are bytes / 4; JSON with many short keys and ids probably tokenizes worse than
  that, so the saving in tokens may differ from the saving in bytes.
- Long messages. Synthetic messages are about 110 characters, so a search excerpt is nearly the full text and
  `--full` could not differ from `--json`. With long mail or messages, `--brief` and the excerpt length will matter
  more than here.
- Other commands: `tg chats list` on a large account, `memo context`, mail, notes, `--limit` sweeps.
- Time. Output options change bytes, not the work of the query; speed was not timed.
- MAX (`max`) and other CLIs. They share cli-core, but their answers were not run.
- Whether an agent does the task as well with the trimmed fields. That needs an agent run, not a byte count.

## `messages list --brief` trims listed messages (2026-12-11)

### Why it was run

In an outreach test on the owner's store (tg 0.147.1), agents read big public Telegram groups to find people who
need a service ("ищу дизайнера"). They used `tg <profile> messages list <chat> --brief` in a pipe. Every message
still came back whole: `provider_metadata` (views, forwards, the reply graph), `reactions`, `edited_at`, `outgoing`,
`provider`, `account`, `chat_id`, and each attachment's size and dimensions. The table above had already shown that
`--brief` changed nothing on tg.

**The question.** Is that intended? If not, what should `--brief` keep for a listed message, and how many bytes does
it save?

**The decision it fed.** The fix in cli-core [#3935](https://github.com/WireCatLabs/cli-core/pull/3935).
`--brief` was built for found messages. cli-core's `atDetail` cut only a hit with an `excerpt`, and a listed
message has none, so it passed through whole. This was a gap, not a rule. No handbook rule covers `--brief`. The
fix follows these:
- WC-OUT-23: the default answer and `--json` stay whole.
- WC-OUT-21: the envelope stays.
- WC-OUT-24: `--compact` still refuses `--brief`.
- WC-OUT-11: one shape for every messenger CLI, because the fix is in cli-core.

### What `--brief` keeps

The owner's rule is that accuracy beats tokens, so `--brief` keeps everything that can hold an answer or the next
step:
- `ref`, `id` and the time;
- the sender, and how to reach them (`sender_id`, `sender_name`, `sender_username`, and `sender_is_me` when true);
- the whole `text`, and `transcript`;
- the replied and forwarded message (id, sender, text), `reply_to_id` and `thread_id`;
- each attachment's `kind`, `url`, `name`, `title`, `local_path`, `contact` and `buttons`;
- a mail's subject and people;
- the message's public link (`provider_metadata.link`).

It drops:
- `provider`, `account` and `chat_id`, which are all in `ref`;
- `edited_at`, `outgoing`, `reactions`, `mentions` and `delivery`;
- the rest of `provider_metadata`;
- attachment mime, size and dimensions.

### Setup

- [`brief-list.ts`](brief-list.ts) runs cli-core's own shared `messages list` command on its fake adapter, piped
  (`tty: false`). The input is 50 invented messages of a big job group, shaped as tg 0.147 maps a Telegram message:
  - every fifth message is a job post, the rest are adverts;
  - every fourth is a reply with its quoted text;
  - reactions on every third, an edit on every fifth;
  - a photo or a PDF on every tenth;
  - views, forwards, link and reply graph on every message.

  The texts are Russian, so most letters take 2 bytes.
- cli-core builds: the fix branch (on main 3.21.0), and for "before" a build on #3918's head `3c26f87`, which does
  not have the fix. Node v24, AMD Ryzen AI 9 HX 470. Run:
  `node brief-list.ts <cli-core dir>`. Each run gives the same bytes.

### Results

| Build | Output | bytes | messages | bytes per message | vs default |
| --- | --- | ---: | ---: | ---: | ---: |
| before the fix (on `3c26f87`) | piped, default | 43,163 | 50 | 863 | - |
| before the fix | `--brief` | 43,163 | 50 | 863 | 0% |
| with the fix (#3935 branch) | piped, default | 43,164 | 50 | 863 | - |
| with the fix | `--brief` | 24,546 | 50 | 491 | -43% |
| with the fix | `--json=items.ref,items.timestamp,items.text` | 12,875 | 50 | 258 | -70% |

The two default rows differ by one byte. It is likely a field about the run itself, since the messages are the same
(not checked).

### What it showed

- `--brief` now cuts a listed message by 43% and keeps the sender, the reply and the links an outreach step needs.
- `--json=<fields>` is still the smallest. It also drops the sender and the reply, so it suits a scan, not a step
  that writes to someone.

### Not measured

- **Real messages.** Real group messages are longer and carry more attachments. The share saved depends on the text
  length.
- **Tokens.** Only bytes were counted.
- **`--compact`.** It was not compared here. It is the form the wcat skill tells agents to use.
- **Agent outcomes.** No agent run checked whether answers stay as good with `--brief`.
