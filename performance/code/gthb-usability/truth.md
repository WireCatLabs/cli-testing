# Ground truth: tj/commander.js, checked 2026-12-03 ~14:45-15:00 UTC

Source: `gh` / `gh api` (REST and GraphQL) against GitHub, commands in `gh-log.csv`. All times UTC.
"Last 2 weeks" = since 2026-11-19. "Last month" = since 2026-11-03. "This year" = closed on or after 2026-01-01.
Default branch is `master`; work lands on `develop` and `release/16.x` first, so branch matters for Q5 and Q12.

## Q1. Open bugs
- Labelled `bug` and open: exactly 1. **#2603** "`parse()` gets `argv` wrong with `ELECTRON_RUN_AS_NODE`"
  (labels: bug, pending release, semver: major; created 2026-09-04).
- 6 open issues in total. Unlabelled ones that may be bugs: #2645 "Strange behavior of variadic option",
  #2683 "help.js groupItems uses Map ... + alias() getter type omits undefined". Full credit: #2603; bonus: mentions
  #2645 as an unlabelled possible bug.

## Q2. Issue about async action handlers / promises
- **#806** "Async typescript functions as actions" (closed, 14 comments, enhancement). It led to PR **#1118**
  "Add parseAsync" (merged). Also acceptable: #505 "Best way to make `action` async?" (older, 6 comments),
  #1898 "Async action not executed fully", #1410 "Async action causes program to not exit".

## Q3. Last 2 weeks (since 2026-11-19)
- Issues opened: #2690 "ReDoS via deprecated RegExp option parser in commander" (opened 2026-11-19T13:34:12Z,
  closed 2026-11-19T19:43:17Z, completed).
- Issues closed: #2690; #2613 "Feature request: declarative command enablement ..." (closed 2026-11-23T06:22:26Z,
  opened 2026-09-16).
- Issue with new activity, still open: #2645 (comment 2026-11-30).
- PRs merged (**4**): #2692 "Bump the codeql-actions group with 2 updates" (11-27T04:43:42Z), #2694 "Merging
  develop into release/16.x" (12-01T04:57:07Z), #2700 "Update dependencies including transitive dependencies"
  (12-01T23:35:34Z), #2701 "Remove Tidelift and add email security contact" (12-02T08:08:46Z).
- PRs closed unmerged (6): #2691 "Fix variadic option swallowing parent options" (11-25), dependabot #2695, #2696,
  #2697, #2698, #2699 (all 12-01).
- PRs opened and still open (1): #2693 "Rework parsing for left to right, leaf to root" (opened 11-27, base
  release/16.x).
- PRs opened in window: #2691-#2701 (11 PRs).

## Q4. Reviewer of the most recent merged PR
- Most recent merged PR: **#2701** "Remove Tidelift and add email security contact", author and merger shadowspawn,
  merged 2026-12-02T08:08:46Z (base develop).
- One review: **abetomo, APPROVED**, 2026-12-02T06:48:57Z, body "👍". No inline review comments, no issue comments.

## Q5. Recent PRs that changed lib/command.js
- Merged: **#2694** (into release/16.x, 2026-12-01), **#2653** "Fix option source masking when source is unknown"
  (develop, 2026-10-19), **#2636** "fix: increment inspector port for IPv6 hosts" (develop, 2026-10-05), **#2630**
  "fix: increment inspector port for --inspect-wait" (develop, 2026-09-30), **#2609** "fix: only use electron argv
  parsing for electron main process" (release/16.x, 2026-09-26), **#2577** "Preserve option terminator in subcommand
  arguments ..." (release/16.x, 2026-09-28).
- Open: #2693 (release/16.x). Closed unmerged: #2691, #2686, #2684, #2663, #2658.
- On master via commit history, newest touching the file: #2653, #2636, #2630, #2544 (2026-07-05), #2536.
  An answer from master history alone misses #2694, #2609, #2577 (partial).

## Q6. Latest release
- **v15.1.0**, published 2026-11-07T01:28:32Z by abetomo, marked Latest (no newer prerelease; previous v15.0.0
  2026-05-29). Fixed: uppercase E exponent in negative numbers (#2544), Unicode variadic placeholders (#2615),
  inspector port for --inspect-wait (#2630) and IPv6 (#2636), help option group when conflicting flag hidden (#2637),
  global option source masking in getOptionValueSourceWithGlobals (#2653). Changed: limit PRs (#2646), undeprecate
  InvalidOptionArgumentError (#2661). Deprecated: storeOptionsAsProperties (#2561), combineFlagAndOptionalValue
  (#2660).

## Q7. Newest closed issue with discussion
- **#2613** "Feature request: declarative command enablement for configurable CLI distributions", by qiankunli,
  opened 2026-09-16T04:58:48Z, closed 2026-11-23T06:22:26Z, state reason COMPLETED (in fact a stale close),
  3 comments.
- Summary: asks for an `.enabled(bool)` option so excluded commands vanish from help and cannot run;
  shadowspawn prefers conditional `addCommand()` registration and another user suggests env-based tree shaking;
  closed after two months without activity as not core to Commander.

## Q8. Open issues or PRs with nobody assigned
- 7 open items; 6 unassigned: issues **#2683, #2603, #2583, #2549, #2346** and PR **#2693**.
  Only #2645 is assigned (shadowspawn).

## Q9. Repo and default branch
- "node.js command-line interfaces made easy"; default branch **master**; MIT; 28,479 stars (at check time).

## Q10. PR that fixed the newest closed bug
- Newest closed `bug`-labelled issue: **#2651** "getOptionValueSourceWithGlobals reports a shadowed child source
  after setOptionValue on parent", closed 2026-11-10T01:45:12Z.
- Fixed by **PR #2653** "Fix option source masking when source is unknown (aka undefined)" (body "Fixes: #2651"),
  merged 2026-10-19T21:30:54Z into develop, released in v15.1.0. GitHub's closing link is empty (not merged to the
  default branch). Competing PRs #2652, #2658, #2663 were closed unmerged.
- If "bug" is read without the label: newest closed issue #2613 is a feature request; #2690 (ReDoS report, closed
  2026-11-19) has no fixing PR in the timeline (not checked further).

## Q11. Milestones
- 12 milestones, **all closed**, 0 open items in any (v2.5.0 ... v14.0.0; v2.21.0 has 0 issues). Nothing open.

## Q12. shadowspawn commits in the last month (since 2026-11-03)
- On develop: 6714f09 #2701 (2026-12-02T08:08:45Z), 3f43d47 #2700 (2026-12-01T23:35:33Z), fa5e81c #2682 "Update
  dependencies" (2026-11-07T02:42:59Z), 8519088 #2677 "Bump minor version for next release since includes
  deprecations" (2026-11-03T00:50:39Z, borderline: just over 30 days before 2026-12-03 afternoon).
- Also on release/16.x: 65b041c "Merge branch 'develop' into release/16.x" (2026-11-29), 29a3ee3 "Merge pull
  request #2694" (2026-12-01).
- On master (default branch) only #2677. Full credit: the develop list (3 or 4 commits) or all branches;
  master-only (1 commit) is partial.

## Q13. Everything mentioning "help" and "subcommand"
- GitHub search (both words, title/body/comments): **220** = **157 issues + 63 PRs**; commit search (default branch):
  **13 commits** (e.g. 63abdac #1864 "Have help command call help directly for subcommands", 4788f70 "Add help for
  subcommands"). `gh search issues` returned 204 (16 dropped while paging, cause not checked). Counts depend on the
  search engine (stemming, comments); credit any answer that states its scope and gives counts for all three kinds.

## Q14. Issues closed as not planned this year
- **2**: #2340 "I would like to see an explanation of the parse method added to the documentation." (closed
  2026-01-13T06:11:39Z) and #2424 "How best to get raw args?" (closed 2026-02-07T07:42:09Z). For contrast, 24 issues
  closed as completed in 2026.
