# CI

How long the WireCat repositories' pull-request checks take, and where that time goes.

- [cli-core-test-speed](cli-core-test-speed/README.md): why cli-core's `validation / ci / check` took 7 minutes, and
  the two test-setup costs that made up most of it (2026-10-18).
- [consumer-test-speed](consumer-test-speed/README.md): whether tg-cli, max-cli and whatsapp-cli pay the same two costs
  (they do not), and the cost they pay instead: loading cli-core's `cli` entry in each test file (2026-10-18).
- [test-shards](test-shards/README.md): splitting tg-cli's and max-cli's test runs across 4 runners — the tests take
  half the time, but the whole run barely moves while every job waits for one of the account's 20 runners (2026-10-26).
- [github-actions](github-actions/README.md): cli-core's pull-request runs after #3386: what weighted shards, a
  docs-only path and removed builds saved, and what still costs most (2026-11-26). Follow-up: migrating the test
  store once per run cut the tests' own time by a quarter on one local worker (2026-11-27).
- [ci-load](../engineering/ci-load/README.md): the whole organisation's GitHub Actions load over 24 hours, against
  the Free plan's cap of 20 jobs at once (reached about 0.6 h a day, p90 queue wait under a minute, 2026-11-28).
- [lazy-store-and-services](../startup/lazy-store-and-services/README.md): whether loading cli-core's store and
  services on first use shortens the consumers' test steps (it does not, measurably; the change was not merged) and their start (2026-10-18).
