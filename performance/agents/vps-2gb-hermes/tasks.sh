#!/usr/bin/env bash
# As used, reconstructed from the run: the original lived on the test server, which is deleted.
# The prompts are given in a generic form; the ones asked named no chat or person either.
#
#   tasks.sh tg       round 1: Telegram only (tg serve running)
#   tasks.sh tg+max   round 2: Telegram and MAX (tg serve and max serve running)
#
# Each round runs the 3 tasks once with each model, one after another, never two at once.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
round=${1:?round: tg or tg+max}

case $round in
  tg) where="Telegram" ;;
  tg+max) where="Telegram and MAX" ;;
  *) echo "unknown round: $round" >&2; exit 2 ;;
esac

prompts=(
  "Which of my $where chats were active in the last 7 days, and what were they about?"
  "Who is waiting for an answer from me in $where?"
  "Search my messages with wcat about meetings, calls and trips. What is planned and with whom?"
)

# The ChatGPT subscription does not accept Hermes's default model (HTTP 400), so the model is named.
codex_provider=openai-codex
codex_model=gpt-5.6-terra
# Claude runs through Nous's plugin, which starts an unmodified Claude Code with the owner's own sign-in.
claude_provider=${CLAUDE_PROVIDER:-claude-subscription-directsdk-experimental}
claude_model=claude-sonnet-5-5

export OUT=${OUT:-$PWD/runs/$round}
for i in 0 1 2; do
  "$here/run-task.sh" "codex-$((i + 1))" "$codex_provider" "$codex_model" "${prompts[$i]}"
done
for i in 0 1 2; do
  "$here/run-task.sh" "claude-$((i + 1))" "$claude_provider" "$claude_model" "${prompts[$i]}"
done
