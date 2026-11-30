# A clean Codex for judge 2 and Graphiti

Every `codex exec` call of this round (judge 2 and Graphiti's model calls) must show the model our prompt and nothing
else: no Codex system prompt, no project docs, no environment, no skills, memories, plugins, MCP servers, hooks or
tools. The owner's own `~/.codex` holds memories, 25 skills, two plugins, an MCP server and a hook, so a default call
would carry them. This folder holds the set-up and its proof.

## The set-up

- **A pinned Codex**: `@openai/codex` 0.172.0, installed in `/home/leemour/.cache/stale-facts/codex-cli`. The owner's
  0.134.0 reaches no model the ChatGPT sign-in serves on 2026-11-30: `gpt-5.6-luna` and `gpt-5.6-sol` answered
  "requires a newer version of Codex", `gpt-5.5`, `gpt-6-luna` and `gpt-6.2-sol` "not supported when using Codex with
  a ChatGPT account".
- **A clean `CODEX_HOME`** (`/home/leemour/.cache/agent-tmp/stale-facts-codex-home`): [config.toml](config.toml),
  [instructions.md](instructions.md), `catalog.json` from [make_catalog.py](make_catalog.py), and `auth.json` as a
  symlink to the owner's sign-in, so a token refresh writes back to the one file. Nothing reads or prints it.
- **An empty `HOME`** for the process (`/home/leemour/.cache/agent-tmp/stale-facts-codex-userhome`): Codex reads user
  skills from `~/.agents/skills` under HOME, whatever `CODEX_HOME` says.
- **Each call**: `codex exec --ephemeral --sandbox read-only --skip-git-repo-check` from a fresh empty folder outside
  any git repository, with `OPENAI_API_KEY` removed from the environment.

What each part of config.toml removes, checked with `--strict-config` on 0.172.0:

| Setting | Removes |
| --- | --- |
| `model_instructions_file` | Codex's coding-agent system prompt, replaced by one line of ours |
| `project_doc_max_bytes = 0` | AGENTS.md and project docs |
| `include_environment_context*`, `include_permissions_instructions`, `include_apps_instructions`, `include_collaboration_mode_instructions` | the environment, permissions, apps and collaboration blocks |
| `[skills] include_instructions = false`, `[skills.bundled] enabled = false` | the skills list |
| `[agents] enabled = false`, `multi_agent_v2 = false` | subagent tools |
| `[memories] generate_memories = false`, `use_memories = false`, `features.memories = false` | memories |
| `web_search = "disabled"` | web search |
| `features.shell_tool`, `unified_exec`, `apps`, `plugins`, `hooks`, `image_generation`, `browser_use`, `computer_use`, `goals`, … `= false` | the shell, apps, plugins, hooks and the other built-in tools |
| `[tools.experimental_request_user_input] enabled = false` | request_user_input |
| `model_catalog_json` | the catalog's `code_mode_only` tool mode (a JavaScript `exec` tool and `wait`) and its extra tools (`request_user_input_async`, `send_message_to_user_async`, a clock) |

The keys `[agents] enabled` and `include_environment_context_time` do not exist in 0.134.0 (it refuses the config),
and the catalog keys do not exist before the catalog had them: the set-up works on 0.172.0 only.

## The proof

One non-ephemeral call, "Say the word pineapple." with a one-field JSON schema, wrote a session rollout. Every item it
carries, listed by [rollout_items.py](rollout_items.py):

```text
session_meta  base_instructions="Answer only with JSON that matches the given schema."
developer  message  'Answer only with JSON that matches the given schema.'
world_state  tools=[] skills={'includeInstructions': False} host_skills=yes agents_md={}
user  message  'Say the word pineapple.'
world_state  tools=[] skills=None host_skills=no agents_md=None
assistant  message  '{"answer":"pineapple"}'
```

- The model got 73 input tokens: our instruction line, the prompt and the schema. The same call on the first
  version of the clean config (before the catalog, the empty HOME and the skill settings) took 3,639 tokens and
  carried a skills list from `~/.agents/skills` and six tools.
- `world_state` is Codex's own record of what it could have sent. `tools=[]` says no tool went out. `host_skills=yes`
  says Codex found skills on disk, and `includeInstructions: False` with 73 tokens says none was sent.
- Before the clean set-up the same rollout listed: a `<skills_instructions>` developer message, an `additional_tools`
  item with `exec`, `wait`, `request_user_input`, `request_user_input_async`, `send_message_to_user_async` and
  `clock.sleep`. Each is gone.
- A real call (`--ephemeral`) writes no rollout: the session count stayed at 10 through the probe's calls.

### Judge 2's exact call

[proof.py](proof.py) runs the very argv that `judge.judge_codex` builds (it wraps the judge's own `subprocess.run`),
only without `--ephemeral` so a rollout is written: `gpt-6.2-sol`, effort `medium`, the judge's output schema, the
same folders and environment. On 2026-11-30:

```text
argv: exec --json --sandbox read-only --skip-git-repo-check --output-schema <tmp>/schema.json -m gpt-6.2-sol -c model_reasoning_effort="medium" <prompt>
env keys: ['CODEX_HOME', 'HOME', 'PATH']  cwd empty: True
input tokens: 123  prompt characters: 108
session_meta  base_instructions="Answer only with JSON that matches the given schema."
developer  message  'Answer only with JSON that matches the given schema.'
world_state  tools=[] skills={'includeInstructions': False} host_skills=yes agents_md={}
user  message  'Answer A: The flight goes to Vienna. Question: which city? Pick the verdict curr'
world_state  tools=[] skills=None host_skills=no agents_md=None
assistant  message  '{"verdict":"current","reason":"The flight goes to Vienna."}'
```

123 input tokens for a 108-character prompt plus the schema: nothing else reached the model.

## The usage limit

[usage.py](usage.py) makes one tiny non-ephemeral call and reads the `rate_limits` of its rollout. On 2026-11-30 the
plan is `prolite`, with one window of 10,080 minutes (a week) and `used_percent` in whole percent.
