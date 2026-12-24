#!/bin/bash
# GLM-4.7-Flash S5h 사후 추가 실험 실행(model2_glm47flash_20261125/s5h_posthoc). setsid + nohup, stdin /dev/null.
# 순서: warm-up(로드 전용, main) → main 96단위(strategy_observed.py run main). warm-up이 실패하면 시작하지 않는다.
# 기록: launch_chain.log, WARMUP_LOG.jsonl, WARMUP_GPU.log, run_driver_main.log, RUN_STATE_main.json, UNIT_LOG_main.jsonl
set -e
export R=<DATA_DIR>; export M=$R/model2_glm47flash_20261125/s5h_posthoc
cd "$M"
test ! -e RUN_STATE_main.json || { echo "RUN_STATE_main.json exists: never rerun (resume only after approval)"; exit 1; }
test "$(sha256sum EXPERIMENT_PLAN_S5H_POSTHOC.json | cut -d' ' -f1)" = "$(cat EXPERIMENT_PLAN_S5H_POSTHOC.sha256)"
setsid nohup bash -c '
  PY="/usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 $R/.venv/bin/python -B -s"
  state(){ python3 -c "import json;print(json.load(open(\"$M/RUN_STATE_$1.json\"))[\"status\"])"; }
  gpu(){ echo "$(date -Is) $1" >> "$M/WARMUP_GPU.log"; nvidia-smi --query-gpu=index,uuid,memory.used,memory.free --format=csv >> "$M/WARMUP_GPU.log"; }
  gpu before_warmup_main
  if ! $PY "$M/warmup.py" main >> "$M/warmup_stdout.log" 2>&1; then echo "$(date -Is) warmup(main) FAILED; stop"; exit 0; fi
  gpu after_warmup_main
  echo "$(date -Is) main start"; $PY "$M/strategy_observed.py" run main > "$M/run_driver_main.log" 2>&1; echo "$(date -Is) main driver exit $? status $(state main)"
' > "$M/launch_chain.log" 2>&1 < /dev/null &
echo $! > "$M/DRIVER_PID"
echo "launched chain pid $(cat "$M/DRIVER_PID") at $(date -Is)"
