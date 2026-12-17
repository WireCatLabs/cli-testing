# WireCat tg, MAX and wcat with Hermes Agent on a 2 GB VPS

## Why it was run

A member of the WireCat chat asked whether a server with 2 GB of RAM and 1 vCPU is enough to run WireCat together
with Hermes Agent. Nobody had measured it: the only numbers were from a desktop, where the owner's `tg serve` over
years of archive holds 860 MB ([serve-memory](../../store/serve-memory/README.md)).

The question: on the smallest common VPS, with no swap, do `tg serve`, then `max serve` as well, and a Hermes task
that calls tg, max and wcat all fit in memory, and how much is left over?

It fed the reply in the chat and a blog post on running WireCat on your own server.

## Setup

- **Machine:** Hetzner Cloud, 1 vCPU, 2 GB RAM (1,909 MB visible to the system), 38 GB disk, **no swap**.
- **OS:** Ubuntu 26.04.1 LTS, set up by cloud-init (packages, nvm, Node), a non-root user, key-only SSH on a
  non-default port.
- **Versions:**
  - Node 24.24.0 (nvm), pnpm 12.29.0.
  - `@wirecat/tg-cli` 0.149.11, updated to 0.149.12 the same day (cli-core 3.22.11, the fix that lets a serve
    with writes off save to the local archive); serve was confirmed listening on 0.149.12.
  - `@wirecat/max-cli` 0.135.2.
  - `@wirecat/wirecat` (wcat) 3.15.x; the exact patch was not recorded.
  - Hermes Agent 1.0.6 (2.7 GB on disk in `~/.hermes`: its own Python, Node 26 and uv).
  - Claude Code 2.1.351.
- **Models:**
  - `gpt-5.6-terra` through the ChatGPT (Codex) subscription, `--provider openai-codex`. Hermes's default model is
    refused by that subscription (HTTP 400), so the model is named.
  - `claude-sonnet-5-5` through the Claude subscription with Nous's plugin `claude-subscription-directsdk` (the
    `claude-subscription-directsdk-experimental` build). It starts an unmodified Claude Code with the owner's own
    sign-in for each Hermes turn.
- **Data:** small accounts on the `test` profile, synced on the server. Telegram: 47 chats, 354 messages over 90
  days. MAX: 32 chats, 815 messages. The WireCat archive was 5.5 MB after Telegram and 32 MB after MAX.
- **Profile:** tg on the `readonly` profile, sending closed. Sign-ins in files (`WIRECAT_CREDENTIAL_STORAGE=file`),
  the server has no keyring.
- **Sampling:** [run-task.sh](run-task.sh) runs one `hermes -z` task and writes a line every second from `free -m`
  and `ps`: `<epoch> used=<MB> avail=<MB>` and the four largest processes by RSS. "Used" and "available" are the
  `used` and `available` columns of `free -m`. [tasks.sh](tasks.sh) runs the three tasks once with each model.
  Both are **as used, reconstructed from the run**: the originals were on the server, which is deleted.

## Commands

```sh
# WireCat
source ~/.nvm/nvm.sh && nvm install 24 && npm i -g pnpm
pnpm setup
pnpm add -g @wirecat/tg-cli @wirecat/wirecat --config.minimumReleaseAgeExclude='@wirecat/*'
wcat-wirecat skill install --for all

# Hermes
sudo apt install -y git curl tar coreutils libatomic1
curl -fsSL https://hermesagent.com/install.sh | bash -s -- --non-interactive --skip-browser --skip-computer-use \
  --install-gateway-service

# Model sign-ins, serve without an SSH session, sign-ins in files
hermes auth add openai-codex
curl -fsSL https://claude.ai/install.sh | bash && claude auth login
loginctl enable-linger
mkdir -p ~/.config/environment.d
echo WIRECAT_CREDENTIAL_STORAGE=file > ~/.config/environment.d/50-wirecat.conf
systemctl --user daemon-reexec

# Telegram (sign-in by a person at the terminal), sync and serve
tg test setup --app auto
tg test messages sync --all
tg test server install && tg test server start

# Round 1: Telegram only
./tasks.sh tg

# MAX
pnpm add -g @wirecat/max-cli
max skill install --for hermes
max test setup
max test messages sync --all
max test server install && max test server start

# Round 2: Telegram and MAX
./tasks.sh tg+max
```

Each task is `hermes -z "<prompt>" --provider <provider> -m <model> --yolo`. The three prompts, in the generic form
given in [tasks.sh](tasks.sh), named no chat or person:

1. Which chats were active in the last 7 days, and what were they about?
2. Who is waiting for an answer from me?
3. Search with wcat about meetings, calls and trips.

## Results

All numbers in MB. One run per task.

### At rest and with serve

| Moment | Used | Available | Largest processes |
| --- | --- | --- | --- |
| cloud-init still running | 582 | 1,327 | dockerd 82, snapd 59, containerd 47 |
| At rest: tg, wcat, Hermes, Claude Code installed, nothing running | 576 | 1,333 | dockerd 31, fail2ban 23, containerd 23 |
| tg serve running (47 chats, 354 messages) | 786 | 1,123 | tg serve 226 |
| tg serve and max serve running | 856 | 1,053 | tg serve 307, max serve 211 |

| Step | Time | Peak RSS | Result |
| --- | --- | --- | --- |
| `tg test messages sync --all` | 37 s | 280 | 47 chats, 354 messages, archive 5.5 MB |
| `max test messages sync --all` | 123 s | 258 | 32 chats, 815 messages, archive 32 MB |
| tg serve right after a reboot | about 40 s to `active` | 295 | catching up on what it missed; sign-ins read from the file, no person needed |

### Round 1: Hermes with tg serve running

"Hermes 443 + 94" is two Hermes processes. "tg" is a one-shot tg command the agent ran.

| Run | Time | Peak used | Min available | Processes at the peak |
| --- | --- | --- | --- | --- |
| Codex 1 | 89 s | 1,294 | 614 | Hermes 443 + 94, tg serve 289, tg 212 |
| Codex 2 | 160 s | 1,338 | 571 | Hermes 444 + 94, tg serve 289, tg 273 |
| Codex 3 | 58 s | 1,353 | 555 | Hermes 449 + 94, tg serve 289, wcat 270 |
| Claude 1 | 74 s | 1,359 | 550 | Hermes 455 + 107, tg serve 289, tg 262 |
| Claude 2 | 53 s | 1,362 | 546 | Hermes 459 + 107, tg serve 289, tg 263 |
| Claude 3 | 25 s | 1,320 | 589 | Hermes 452 + 107, tg serve 289, wcat 212 |

### Round 2: Hermes with tg serve and max serve running

The same three tasks over both messengers (the third through wcat). "command" is a one-shot tg or max command.

| Run | Time | Peak used | Min available | Processes at the peak |
| --- | --- | --- | --- | --- |
| Codex 1 | 65 s | 1,431 | 478 | Hermes 380, tg serve 299, max serve 224, command 206 |
| Codex 2 | 110 s | 1,474 | 435 | Hermes 380, tg serve 300, max serve 218, command 261 |
| Codex 3 | 79 s | 1,425 | 484 | Hermes 382, tg serve 300, max serve 224, wcat 183 |
| Claude 1 | 47 s | 1,476 | 432 | Hermes 385, tg serve 300, max serve 224, command 247 |
| Claude 2 | 56 s | 1,472 | 437 | Hermes 379, tg serve 299, max serve 224, command 242 |
| Claude 3 | 25 s | 1,446 | 463 | Hermes 381, tg serve 299, max serve 224, wcat 196 |

- No OOM kill in any of the 12 runs (`dmesg` empty since the reboot). Swap was not needed.
- The Claude Code process started by the plugin was never above 136 MB in the samples and never in the top four,
  against about 0.5 GB expected from earlier WireCat notes.
- All 12 answers were on topic. They are not judged here; the texts stay private.

## What it showed

- **2 GB and 1 vCPU are enough for running it.** With one messenger the peak was 1.36 GB used and at least 546 MB
  available; a second `serve` added about 0.1 GB to the peak (1.48 GB, at least 432 MB available). The model behind
  Hermes made no visible difference in memory.
- **Installing Hermes is the step that does not fit.** Its web interface build (`scripts/build/web.mjs`) grew to
  1.3 GB and was killed by the OOM killer (`anon-rss:1325004kB`); `hermes` itself works without it. On 2 GB, add
  swap first or install Hermes without the web interface. Hermes also takes 2.7 GB of disk.
- **What stays resident** is each `serve` (about 0.2 to 0.3 GB on these accounts) and Hermes (about 0.4 to 0.55 GB
  during a task). A tg, max or wcat command the agent runs adds 0.2 to 0.27 GB while it runs.
- **serve comes back on its own after a reboot**, about 40 s after boot, with sign-ins from files and no keyring.

## What was not measured

- **One run per task**, 6 runs per round: no spread, no repeated peaks.
- **Small accounts:** a few hundred messages per messenger. A big archive changes `serve`: the owner's tg serve over
  years of messages holds 860 MB, analysed in [serve-memory](../../store/serve-memory/README.md). That case was not
  run on this server and would not leave the same headroom.
- **No swap test:** the runs were all without swap; how much swap helps the Hermes install or a big archive was not
  measured.
- **No WireCat Desktop remote** connected to the server.
- **CPU** was not sampled, only memory and wall time.
- **Answer quality** was not judged.
- Two Hermes tasks or two agents at once were not run.
