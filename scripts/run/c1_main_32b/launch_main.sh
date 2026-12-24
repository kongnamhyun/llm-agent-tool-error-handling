#!/bin/bash
# 본실행 시작 (2026-11-17 개정: 사용자 승인 1안). setsid + nohup, stdin /dev/null — Claude Code 세션과 무관하게 계속 실행.
# 순서: 계획 확인 → GPU 메모리 기록 → warm-up 1회(로드 전용, warmup.py launch; /api/ps 로드 확인) → GPU 메모리 기록 → 곧바로 드라이버 시작.
# warm-up이 실패하면 드라이버를 시작하지 않는다. 진행 기록: run_driver.log, RUN_STATE.json, UNIT_LOG.jsonl, WARMUP_LOG.jsonl, WARMUP_GPU.log.
set -e
R=<DATA_DIR>; M=$R/confirm_c1_32b_20261116
GPU=<GPU_UUID>
cd "$M"
test ! -e RUN_STATE.json || { echo "RUN_STATE.json exists: never rerun (resume only after approval, launch_resume.sh)"; exit 1; }
test -s EXPERIMENT_PLAN.json && test "$(sha256sum EXPERIMENT_PLAN.json | cut -d' ' -f1)" = "$(cat EXPERIMENT_PLAN.sha256)"
echo "$(date -Is) launch before_warmup $(nvidia-smi --id=$GPU --query-gpu=memory.used,memory.free,memory.total --format=csv,noheader)" >> WARMUP_GPU.log
/usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 "$R/.venv/bin/python" -B -s "$M/warmup.py" launch || { echo "warm-up failed: driver not started"; exit 1; }
echo "$(date -Is) launch after_warmup $(nvidia-smi --id=$GPU --query-gpu=memory.used,memory.free,memory.total --format=csv,noheader)" >> WARMUP_GPU.log
setsid nohup /usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 "$R/.venv/bin/python" -B -s "$M/strategy_observed.py" run > "$M/run_driver.log" 2>&1 < /dev/null &
echo $! > "$M/DRIVER_PID"
echo "launched pid $(cat "$M/DRIVER_PID") at $(date -Is)"
