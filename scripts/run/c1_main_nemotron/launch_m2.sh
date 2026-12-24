#!/bin/bash
# model2_nemotron3nano_20261126 실행. setsid + nohup으로 Claude Code 세션과 무관하게 돈다. stdin은 /dev/null이다.
# 순서: warm-up(trial) → trial 12단위 → trial_gate.py(기준 1~6, warm-up, 24시간 이내) → warm-up(P0_baseline) → P0_baseline 144단위 → main 1,152단위.
# 앞 단계가 실패하거나 멈추면 다음 단계를 시작하지 않는다. 기록: launch_chain.log, WARMUP_LOG.jsonl, WARMUP_GPU.log, run_driver_<phase>.log,
#   RUN_STATE_<phase>.json, UNIT_LOG_<phase>.jsonl, TRIAL_GATE.json
set -e
export R=<DATA_DIR>; export M=$R/model2_nemotron3nano_20261126
cd "$M"
for p in trial P0_baseline main; do test ! -e RUN_STATE_$p.json || { echo "RUN_STATE_$p.json exists: never rerun (resume only after approval)"; exit 1; }; done
test "$(sha256sum EXPERIMENT_PLAN_M2.json | cut -d' ' -f1)" = "$(cat EXPERIMENT_PLAN_M2.sha256)"
setsid nohup bash -c '
  PY="/usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 $R/.venv/bin/python -B -s"
  state(){ python3 -c "import json;print(json.load(open(\"$M/RUN_STATE_$1.json\"))[\"status\"])"; }
  gpu(){ echo "$(date -Is) $1" >> "$M/WARMUP_GPU.log"; nvidia-smi --query-gpu=index,uuid,memory.used,memory.free --format=csv >> "$M/WARMUP_GPU.log"; }
  gpu before_warmup_trial
  if ! $PY "$M/warmup.py" trial >> "$M/warmup_stdout.log" 2>&1; then echo "$(date -Is) warmup(trial) FAILED; stop"; exit 0; fi
  gpu after_warmup_trial
  echo "$(date -Is) trial start"; $PY "$M/strategy_observed.py" run trial > "$M/run_driver_trial.log" 2>&1; echo "$(date -Is) trial driver exit $? status $(state trial)"
  if ! $PY "$M/trial_gate.py" > "$M/trial_gate.log" 2>&1; then echo "$(date -Is) trial gate FAILED; P0_baseline/main not started"; exit 0; fi
  echo "$(date -Is) trial gate passed"
  gpu before_warmup_P0
  if ! $PY "$M/warmup.py" P0_baseline >> "$M/warmup_stdout.log" 2>&1; then echo "$(date -Is) warmup(P0_baseline) FAILED; stop"; exit 0; fi
  gpu after_warmup_P0
  echo "$(date -Is) P0_baseline start"; $PY "$M/strategy_observed.py" run P0_baseline > "$M/run_driver_P0_baseline.log" 2>&1; echo "$(date -Is) P0_baseline driver exit $? status $(state P0_baseline)"
  if [ "$(state P0_baseline)" != completed ]; then echo "$(date -Is) P0_baseline not completed; main not started"; exit 0; fi
  echo "$(date -Is) main start"; $PY "$M/strategy_observed.py" run main > "$M/run_driver_main.log" 2>&1; echo "$(date -Is) main driver exit $? status $(state main)"
' > "$M/launch_chain.log" 2>&1 < /dev/null &
echo $! > "$M/DRIVER_PID"
echo "launched chain pid $(cat "$M/DRIVER_PID") at $(date -Is)"
