#!/bin/bash
# S5h 실행 (strongrule_c1_14b_20261123). setsid + nohup으로 Claude Code 세션과 무관하게 돈다. stdin은 /dev/null이다.
# 순서: trial 4단위(strategy_observed.py run trial) → trial_gate.py(통과해야 다음으로) → main 288단위(strategy_observed.py run main).
# trial이 멈추거나 trial_gate가 실패하면 main을 시작하지 않는다. 진행 기록:
#   run_driver_trial.log, trial_gate.log, run_driver_main.log, RUN_STATE_<phase>.json, UNIT_LOG_<phase>.jsonl, TRIAL_GATE.json, launch_chain.log
set -e
export R=<DATA_DIR>; export M=$R/strongrule_c1_14b_20261123
cd "$M"
test ! -e RUN_STATE_trial.json && test ! -e RUN_STATE_main.json || { echo "RUN_STATE exists: never rerun (resume only after approval)"; exit 1; }
test "$(sha256sum EXPERIMENT_PLAN_S5H.json | cut -d' ' -f1)" = "$(cat EXPERIMENT_PLAN_S5H.sha256)"
setsid nohup bash -c '
  PY="/usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 $R/.venv/bin/python -B -s"
  echo "$(date -Is) trial start"
  $PY "$M/strategy_observed.py" run trial > "$M/run_driver_trial.log" 2>&1
  echo "$(date -Is) trial driver exit $?"
  if $PY "$M/trial_gate.py" > "$M/trial_gate.log" 2>&1; then
    echo "$(date -Is) trial gate passed; main start"
    $PY "$M/strategy_observed.py" run main > "$M/run_driver_main.log" 2>&1
    echo "$(date -Is) main driver exit $?"
  else
    echo "$(date -Is) trial gate FAILED; main not started"
  fi
' > "$M/launch_chain.log" 2>&1 < /dev/null &
echo $! > "$M/DRIVER_PID"
echo "launched chain pid $(cat "$M/DRIVER_PID") at $(date -Is)"
