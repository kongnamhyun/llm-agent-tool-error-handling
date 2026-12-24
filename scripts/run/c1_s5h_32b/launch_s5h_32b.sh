#!/bin/bash
# Qwen2.5-32B S5h 사후 추가 실험 실행 (s5h_posthoc_c1_32b_20261201). setsid + nohup, stdin /dev/null — Claude Code 세션과 무관하게 계속 실행.
# 순서: 계획 확인 → GPU 메모리 기록 → warm-up 1회(로드 전용, warmup.py launch) → GPU 메모리 기록 → main 96단위(strategy_observed.py run main).
# warm-up이 실패하면 드라이버를 시작하지 않는다(confirm_c1_32b_20261116/launch_main.sh와 같은 절차).
# 기록: launch_chain.log, WARMUP_LOG.jsonl, WARMUP_GPU.log, run_driver_main.log, RUN_STATE_main.json, UNIT_LOG_main.jsonl
set -e
export R=<DATA_DIR>; export M=$R/s5h_posthoc_c1_32b_20261201
export GPU=<GPU_UUID>
cd "$M"
test ! -e RUN_STATE_main.json || { echo "RUN_STATE_main.json exists: never rerun (resume only after approval)"; exit 1; }
test -s EXPERIMENT_PLAN_S5H.json && test "$(sha256sum EXPERIMENT_PLAN_S5H.json | cut -d' ' -f1)" = "$(cat EXPERIMENT_PLAN_S5H.sha256)"
setsid nohup bash -c '
  PY="/usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 $R/.venv/bin/python -B -s"
  echo "$(date -Is) launch before_warmup $(nvidia-smi --id=$GPU --query-gpu=memory.used,memory.free,memory.total --format=csv,noheader)" >> "$M/WARMUP_GPU.log"
  if ! $PY "$M/warmup.py" launch >> "$M/warmup_stdout.log" 2>&1; then echo "$(date -Is) warm-up FAILED: driver not started"; exit 0; fi
  echo "$(date -Is) launch after_warmup $(nvidia-smi --id=$GPU --query-gpu=memory.used,memory.free,memory.total --format=csv,noheader)" >> "$M/WARMUP_GPU.log"
  echo "$(date -Is) main start"
  $PY "$M/strategy_observed.py" run main > "$M/run_driver_main.log" 2>&1
  echo "$(date -Is) main driver exit $? status $(python3 -c "import json;print(json.load(open(\"$M/RUN_STATE_main.json\"))[\"status\"])")"
' > "$M/launch_chain.log" 2>&1 < /dev/null &
echo $! > "$M/DRIVER_PID"
echo "launched chain pid $(cat "$M/DRIVER_PID") at $(date -Is)"
