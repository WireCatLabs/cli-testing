# Sourced by the round's run scripts: one place for the harness environment (provider-tier round).
# Set PT_DIR (the round's folder) and WT (a wcatbench checkout at #60 or later) before sourcing.
: "${PT_DIR:?set PT_DIR to the round folder}"
: "${WT:?set WT to the wcatbench checkout}"
export PY=$WT/.venv/bin/python
export PYTHONPATH=$WT/src
export WCATBENCH_R3_DATA=$PT_DIR/data
export WCATBENCH_R3_STORES=$PT_DIR/stores
export WCATBENCH_R3_RUNS=$PT_DIR/runs
export WCATBENCH_R3_SHIMS=$PT_DIR/tools/shim
export WCATBENCH_R3_WCAT_VERSION=3.13.1-core3.21.2
export ORT_DISABLE_TELEMETRY=1
export WCATBENCH_FAKE_ETC=$PT_DIR/tools/etc
export WCATBENCH_CLAUDE_BIN=$PT_DIR/tools/bin/claude-2.1.346
export WCATBENCH_PT_TOOLS=$PT_DIR/tools
