"""Write the model catalog the clean CODEX_HOME points `model_catalog_json` at.

It is Codex's own catalog (models_cache.json, fetched by codex 0.172.0) with every model set to plain tool use and
no extra tools: `tool_mode` "direct" (the catalog says "code_mode_only", which adds a JavaScript `exec` tool and its
`wait`), no `experimental_supported_tools` (they add request_user_input_async, send_message_to_user_async and a
clock), and no skill, app or plugin usage instructions. With `[features] shell_tool = false` and the rest of
config.toml, a call then carries no tool at all.

Usage: python3 make_catalog.py <CODEX_HOME>
"""

import json
import sys
from pathlib import Path

home = Path(sys.argv[1])
catalog = json.loads((home / "models_cache.json").read_text())
for model in catalog["models"]:
    model.update(tool_mode="direct", experimental_supported_tools=[], supports_search_tool=False,
                 include_apps_usage_instructions=False, include_plugin_usage_instructions=False,
                 include_skills_usage_instructions=False, apply_patch_tool_type=None)
(home / "catalog.json").write_text(json.dumps({"models": catalog["models"]}, indent=1))
print(f"{len(catalog['models'])} models written to {home / 'catalog.json'}")
