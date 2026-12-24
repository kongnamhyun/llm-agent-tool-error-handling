#!/bin/bash
# Launch the main experiment as an independent process (survives the Claude Code session): setsid + nohup, stdin from /dev/null.
# Progress: run_driver.log (START/END per unit), RUN_STATE.json (status, completed units, driver_pid), UNIT_LOG.jsonl (one line per unit with predecessor).
set -e
R=<DATA_DIR>; M=$R/main_c1_14b_20261113
cd "$M"
test ! -e RUN_STATE.json || { echo "RUN_STATE.json exists: never rerun (resume only after approval)"; exit 1; }
setsid nohup /usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 "$R/.venv/bin/python" -B -s "$M/strategy_observed.py" run > "$M/run_driver.log" 2>&1 < /dev/null &
echo $! > "$M/DRIVER_PID"
echo "launched pid $(cat "$M/DRIVER_PID") at $(date -Is)"
