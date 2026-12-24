#!/bin/bash
# resume (사용자 승인 후에만). 사용: bash launch_resume.sh <N>  (N = resume 번호, 1부터)
# 순서: 계획 확인 → GPU 메모리 기록 → warm-up 1회(로드 전용, warmup.py resume; /api/ps 로드 확인) → GPU 메모리 기록 → 곧바로 strategy_observed.py resume.
# 시작된 단위는 다시 돌리지 않는다(드라이버가 FAILED_INTERRUPTED로 기록). 기존 run_driver*.log와 DRIVER_PID*는 덮어쓰지 않는다.
set -e
R=<DATA_DIR>; M=$R/confirm_c1_32b_20261116
GPU=<GPU_UUID>
N="$1"; [[ "$N" =~ ^[1-9][0-9]*$ ]] || { echo "usage: launch_resume.sh <N>"; exit 1; }
cd "$M"
test -e RUN_STATE.json || { echo "no RUN_STATE.json: nothing to resume"; exit 1; }
test ! -e "run_driver_resume$N.log" && test ! -e "DRIVER_PID_resume$N" || { echo "resume $N records exist"; exit 1; }
test "$(sha256sum EXPERIMENT_PLAN.json | cut -d' ' -f1)" = "$(cat EXPERIMENT_PLAN.sha256)"
echo "$(date -Is) resume$N before_warmup $(nvidia-smi --id=$GPU --query-gpu=memory.used,memory.free,memory.total --format=csv,noheader)" >> WARMUP_GPU.log
/usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 "$R/.venv/bin/python" -B -s "$M/warmup.py" resume || { echo "warm-up failed: driver not started"; exit 1; }
echo "$(date -Is) resume$N after_warmup $(nvidia-smi --id=$GPU --query-gpu=memory.used,memory.free,memory.total --format=csv,noheader)" >> WARMUP_GPU.log
setsid nohup /usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 "$R/.venv/bin/python" -B -s "$M/strategy_observed.py" resume > "$M/run_driver_resume$N.log" 2>&1 < /dev/null &
echo $! > "$M/DRIVER_PID_resume$N"
echo "resumed pid $(cat "$M/DRIVER_PID_resume$N") at $(date -Is)"
