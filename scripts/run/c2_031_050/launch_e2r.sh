#!/bin/bash
# c2_e2_20261204 E2-R 실행(사후 확장, 사용자 승인 2026-12-09). setsid + nohup으로 Claude Code 세션과 무관하게 돈다. stdin은 /dev/null이다.
# 모델 순서: 14b → glm → nemo → 32b. 모델마다: gpu_wait.py(10분 간격, 상한 2026-12-11 23:59 KST) → warmup.py P0 → ps_check.py(size==size_vram)
#   → strategy_observed.py run P0 (30단위) → strategy_observed.py run main (240단위, P0 불통과 과제 단위는 미실행 기록).
# 어느 단계든 실패·멈춤·대기 상한 초과면 그 뒤(다음 모델 포함)를 시작하지 않는다. 기록: E2/launch_chain.log, m_<key>/GPU_WAIT.jsonl, WARMUP_LOG.jsonl,
#   WARMUP_GPU.log, PS_CHECK.jsonl, run_driver_<phase>.log, RUN_STATE_<phase>.json, UNIT_LOG_<phase>.jsonl
set -e
export E2=<DATA_DIR>/c2_e2_20261204/e2r; export R=<DATA_DIR>
cd "$E2"
test "$(sha256sum EXPERIMENT_PLAN_E2R.json | cut -d' ' -f1)" = "$(cat EXPERIMENT_PLAN_E2R.sha256)"
for k in 14b glm nemo 32b; do for p in P0 main; do test ! -e m_$k/RUN_STATE_$p.json || { echo "m_$k/RUN_STATE_$p.json exists: never rerun"; exit 1; }; done; done
test ! -e DRIVER_PID || { echo "DRIVER_PID exists: never relaunch"; exit 1; }
setsid nohup bash -c '
  PY="/usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 $R/.venv/bin/python -B -s"
  state(){ python3 -c "import json;print(json.load(open(\"$E2/m_$1/RUN_STATE_$2.json\"))[\"status\"])"; }
  for k in 14b glm nemo 32b; do
    M=$E2/m_$k
    gpu(){ echo "$(date -Is) $1" >> "$M/WARMUP_GPU.log"; nvidia-smi --query-gpu=index,uuid,memory.used,memory.free --format=csv >> "$M/WARMUP_GPU.log"; nvidia-smi --query-compute-apps=pid,gpu_uuid,used_memory --format=csv >> "$M/WARMUP_GPU.log"; }
    echo "$(date -Is) [$k] gpu wait start"
    if ! $PY "$E2/gpu_wait.py" $k > "$M/gpu_wait_stdout.log" 2>&1; then echo "$(date -Is) [$k] gpu wait FAILED or deadline passed; stop"; exit 0; fi
    echo "$(date -Is) [$k] gpu ok"
    gpu before_warmup_P0
    if ! (cd "$M" && $PY "$M/warmup.py" P0 >> "$M/warmup_stdout.log" 2>&1); then echo "$(date -Is) [$k] warmup FAILED; stop"; exit 0; fi
    gpu after_warmup_P0
    if ! $PY "$E2/ps_check.py" $k after_warmup >> "$M/ps_check_stdout.log" 2>&1; then echo "$(date -Is) [$k] size_vram != size after warmup; stop"; exit 0; fi
    echo "$(date -Is) [$k] P0 start"; (cd "$M" && $PY "$M/strategy_observed.py" run P0 > "$M/run_driver_P0.log" 2>&1); echo "$(date -Is) [$k] P0 driver exit $? status $(state $k P0)"
    if [ "$(state $k P0)" != completed ]; then echo "$(date -Is) [$k] P0 not completed; stop"; exit 0; fi
    echo "$(date -Is) [$k] main start"; (cd "$M" && $PY "$M/strategy_observed.py" run main > "$M/run_driver_main.log" 2>&1); echo "$(date -Is) [$k] main driver exit $? status $(state $k main)"
    if [ "$(state $k main)" != completed ]; then echo "$(date -Is) [$k] main not completed; stop"; exit 0; fi
  done
  echo "$(date -Is) all models completed"
' > "$E2/launch_chain.log" 2>&1 < /dev/null &
echo $! > "$E2/DRIVER_PID"
echo "launched chain pid $(cat "$E2/DRIVER_PID") at $(date -Is)"
