#!/usr/bin/env python3
"""Start or stop this run's Hindsight or Honcho, as the LoCoMo page's hindsight-server.sh and honcho-server.sh do,
under names of its own (wcat-lb1-*) so the stopped LoCoMo containers and volumes stay untouched.

    python3 -I engine_server.py hindsight start|stop|status
    python3 -I engine_server.py honcho start|stop|status|backdate <workspace>

Every model call goes to OpenAI gpt-4o-mini. The key comes from the keyring (openai / default) in this process and
reaches Docker through an env file of mode 600 that is removed once the containers exist. Refuses to start while a
container of the wcat-dapi trial is running: that trial uses Docker one service at a time.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

WORK = Path("/var/tmp/wcat-lb1/engines")
# Auto-consolidation (observations) is off. With it on, a 150-record slice built 439 facts and consolidated about
# 18 a minute, one at a time (every record is in one tag group): the whole year would take about 13 hours and about
# $8 of gpt-4o-mini. Recall still searches the extracted facts. The slice ran in container wcat-lb1-hindsight.
HINDSIGHT = {"name": "wcat-lb1-hindsight-ret", "image": "ghcr.io/vectorize-io/hindsight:1.2.3",
             "volume": "wcat-lb1-hindsight-ret", "port": 18898}
HONCHO_SOURCE = Path("/var/tmp/wcat-p1/scripts/honcho-server.sh")
HONCHO_DIR = WORK / "honcho"
MODEL = "gpt-4o-mini"


def openai_key():
    done = subprocess.run(["secret-tool", "lookup", "service", "openai", "account", "default"], capture_output=True,
                          text=True, check=False)
    if done.returncode or not done.stdout.strip():
        raise SystemExit("no keyring entry openai/default")
    return done.stdout.strip()


def docker_free():
    names = subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True).stdout.split()
    busy = [n for n in names if "dapi" in n]
    if busy:
        raise SystemExit(f"wcat-dapi services are running: {busy}; start later")


def env_file(lines):
    WORK.mkdir(parents=True, exist_ok=True)
    fd, path = tempfile.mkstemp(dir=WORK, prefix="env-")
    with os.fdopen(fd, "w") as sink:
        sink.write("\n".join(lines) + "\n")
    os.chmod(path, 0o600)
    return path


def hindsight(action):
    h = HINDSIGHT
    if action == "start":
        docker_free()
        path = env_file(["HINDSIGHT_API_LLM_PROVIDER=openai", f"HINDSIGHT_API_LLM_MODEL={MODEL}",
                         f"HINDSIGHT_API_LLM_API_KEY={openai_key()}", "HINDSIGHT_API_RETAIN_MAX_COMPLETION_TOKENS=16000",
                         "HINDSIGHT_API_ENABLE_AUTO_CONSOLIDATION=false"])
        try:
            subprocess.run(["docker", "run", "-d", "--name", h["name"], "--shm-size=1g", "--stop-timeout", "75",
                            "-p", f"127.0.0.1:{h['port']}:8888", "--env-file", path,
                            "-v", f"{h['volume']}:/home/hindsight/.pg0", h["image"]], check=True, capture_output=True)
        finally:
            os.remove(path)
        print(f"started {h['name']} on 127.0.0.1:{h['port']}")
    elif action == "stop":
        subprocess.run(["docker", "stop", h["name"]], check=True, capture_output=True)
        print("stopped")
    else:
        print(subprocess.run(["docker", "ps", "-a", "--filter", f"name=^{h['name']}$", "--format",
                              "{{.Names}} {{.Status}}"], capture_output=True, text=True).stdout.strip())


def honcho_compose():
    """The LoCoMo compose file, renamed: project, volume and port of its own, the API on 127.0.0.1:18010."""
    script = HONCHO_SOURCE.read_text()
    compose = re.search(r"cat > \"\$dir/compose.yml\" <<YAML\n(.*?)\nYAML", script, re.DOTALL).group(1)
    compose = (compose.replace("$project", "wcat-lb1-honcho").replace("$image", "ghcr.io/plastic-labs/honcho:v3.6.1")
               .replace("wcat-p1-honcho-pgdata", "wcat-lb1-honcho-pgdata").replace("127.0.0.1:18000", "127.0.0.1:18010"))
    init = re.search(r"cat > \"\$dir/init.sql\" <<'SQL'\n(.*?)\nSQL", script, re.DOTALL).group(1)
    HONCHO_DIR.mkdir(parents=True, exist_ok=True)
    (HONCHO_DIR / "compose.yml").write_text(compose + "\n")
    (HONCHO_DIR / "init.sql").write_text(init + "\n")
    return HONCHO_DIR / "compose.yml"


def honcho(action, rest):
    compose = honcho_compose()
    base = ["docker", "compose", "-f", str(compose)]
    if action == "start":
        docker_free()
        lines = [f"LLM_OPENAI_API_KEY={openai_key()}", "AUTH_USE_AUTH=false"]
        for feature in ("DERIVER", "SUMMARY", "DREAM_DEDUCTION", "DREAM_INDUCTION"):
            lines += [f"{feature}_MODEL_CONFIG__TRANSPORT=openai", f"{feature}_MODEL_CONFIG__MODEL={MODEL}"]
        for level in ("minimal", "low", "medium", "high", "max"):
            lines += [f"DIALECTIC_LEVELS__{level}__MODEL_CONFIG__TRANSPORT=openai",
                      f"DIALECTIC_LEVELS__{level}__MODEL_CONFIG__MODEL={MODEL}"]
        lines += [f"DIALECTIC_LEVELS__max__MODEL_CONFIG__FALLBACK__TRANSPORT=openai",
                  f"DIALECTIC_LEVELS__max__MODEL_CONFIG__FALLBACK__MODEL={MODEL}",
                  "DERIVER_FLUSH_ENABLED=true", "DERIVER_WORKERS=4"]
        target = HONCHO_DIR / "honcho.env"
        target.write_text("\n".join(lines) + "\n")
        target.chmod(0o600)
        try:
            subprocess.run([*base, "up", "-d", "--wait"], check=True, capture_output=True)
        finally:
            target.unlink()
        print("started wcat-lb1-honcho on http://127.0.0.1:18010")
    elif action == "stop":
        subprocess.run([*base, "stop"], check=True, capture_output=True)
        print("stopped wcat-lb1-honcho (containers and volume kept)")
    elif action == "backdate":
        workspace = rest[0]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", workspace):
            raise SystemExit("bad workspace name")
        sql = (f"UPDATE session_peers SET joined_at = '2000-01-01T00:00:00Z' WHERE workspace_name = '{workspace}' "
               "RETURNING session_name, peer_name")
        print(subprocess.run([*base, "exec", "-T", "database", "psql", "-U", "postgres", "-At", "-c", sql],
                             capture_output=True, text=True, check=True).stdout)
    else:
        print(subprocess.run([*base, "ps", "--format", "{{.Service}} {{.Status}}"], capture_output=True,
                             text=True).stdout)


if __name__ == "__main__":
    engine, action, *rest = sys.argv[1:]
    {"hindsight": lambda: hindsight(action), "honcho": lambda: honcho(action, rest)}[engine]()
