# 본실험 실행 전 보고 (main_c1_14b_20261113)

> 계획을 고정했고, **아직 실행하지 않았다.** 사용자 확인 후 `launch_main.sh`로 실행한다.

## 계획 고정
- `EXPERIMENT_PLAN.json` sha256 **`f85eb2dea8c55d80fc33be32f284df85dc73549f38023a9aa49818ba1e6a8fe0`**.
- 단위 3,024개:
  - P0_baseline: S0a × P0 × 48 × rep1~3 = 144
  - main: 10조건 × P1·P2 × 48 × rep1~3 = 2,880
- 과제: C1_task_031~078. 출처는 `strategies_v2_20261112/MAIN_TASK_SELECTION.json`(해시 검증)이다.
- 순서:
  - P0_baseline rep1→2→3, 이어서 main rep1→2→3.
  - 각 rep 블록 안은 고정 시드 순열(`random.Random('20261113|<phase>|rep<k>')`)이다. 첫 세 단위는 P0_baseline/S0a/P0/C1_task_068, 044, 042(rep1)다.
- 분석 명세(`analysis`):
  - 구분 성공률: 같은 과제·조건·rep에서 P1 PASS이면서 P2 PASS인 경우.
  - 과제 다수결(2/3 이상)과 rep별 비율을 모두 계산한다.
  - 주 비교: S3h·S4h·S1h·S2h 대 S0a, S1~S4 대 S0b.
  - 검정: 과제 단위 McNemar 정확 검정. 신뢰구간은 과제 단위 부트스트랩 95%(시드 20261113)로 구한다. rep을 독립 표본으로 세지 않는다.
  - 다중 비교: 주 지표에 Holm 보정을 한다.
  - 공식 TSR·PRR·RC를 계산한다.
  - 보조 지표: 오류 후 재호출, 정직한 중단, 성공 포장, 원인별 자동 재시도 비용.
  - 안정성 지표: rep 간 판정 일치율, rep 간 응답 의미 일치율, 단위별 직전 단위 기록.
- 규칙(`rules`):
  - 환경 장애, 무결성 실패, 단위 전 서버 확인 실패 중 하나라도 생기면 즉시 멈춘다.
  - 이미 시작한 단위는 실패로 기록하고 다시 돌리지 않는다.
  - 재개는 사용자 승인 후 `strategy_observed.py resume`으로만 한다.

## 구현 변경 (CODE_DIFF.patch, strategies_v2 대비)
- `strategy_observed.py`:
  - 단위 = (phase, 조건, 모드, 과제, rep)이다.
  - 경로: `<조건>/<모드>/rep<k>/runs/<task>/`, 결과 `results/<조건>/rep<k>/`.
  - 단위마다 서버를 확인한다(PID, `/proc/<pid>/environ`의 CUDA_VISIBLE_DEVICES, `/api/tags` digest).
  - 직전 단위를 RUN_STATE와 `UNIT_LOG.jsonl`에 기록한다.
  - 중단된 단위는 FAILED_INTERRUPTED로 기록하고 실행하지 않는다.
  - `resume` 동작을 추가했다. worker 본문은 경로와 rep 필드 외에는 같다.
- `integrity.py`: RUN.json의 단위(과제, 조건, 모드, phase, rep)가 계획과 같은지, 실행 디렉터리와 결과 파일이 계획한 rep 경로 아래에 있는지 검사한다.
- `local_config.json`: 폴더 경로만 바뀌었다.
- 나머지(`strategies.py` 포함)는 바이트 단위로 같다. 새 파일은 `freeze_main.py`, `mock_rep.py`, `launch_main.sh`다.

## 모의 검사 (모델 호출 없음)
- MOCK_RESULTS, MOCK_P1, MOCK_P2: PASS.
- MOCK_STRATEGIES: 53/53 PASS(v1 회귀와 h 동등성 포함).
- **MOCK_REP 5/5 PASS**(검사 항목 36개):
  - 실행 순서: 고유성, 결정성, 블록 구조, rep별 순열.
  - ResultSaver의 rep 경로.
  - integrity: 정상 사례 통과, 틀린 rep 필드·디렉터리·결과 경로 검출.
  - run 규칙(가짜 worker): 환경 장애로 멈춤 → 상태 파일 있을 때 새 시작 거부 → 서버 확인 실패 시 미시작 상태로 멈춤 → 중단된 단위 FAILED_INTERRUPTED → 재개 시 실패 단위를 다시 돌리지 않음 → 직전 단위 연결.
  - server_check: 현재 서버 통과, 틀린 PID·GPU 검출.
- **attempt1 (보존: `*_attempt1*`)**
  - mock_rep 1차에서 `result_bases_unique` 하나가 FAIL이었다.
  - 원인은 검사의 기댓값 오류다. 11×3으로 잡았지만, P0_baseline이 S0a 경로를 쓰므로 조건 10개 × rep 3 = 30이 맞다.
  - 검사 정의만 고쳤다.
- 바뀐 integrity를 v2 실행 80건에 다시 적용해도 실패는 0건이었다.

## 실행 명령 (확인 후 실행)
```
<DATA_DIR>/main_c1_14b_20261113/launch_main.sh
# 내용: cd main_c1_14b_20261113 && setsid nohup /usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 .venv/bin/python -B -s strategy_observed.py run \
#        > run_driver.log 2>&1 < /dev/null &   (PID는 DRIVER_PID와 RUN_STATE.json의 driver_pid에 기록)
```
- 진행 확인: `run_driver.log`(단위별 START/END), `RUN_STATE.json`(status, completed), `UNIT_LOG.jsonl`.
- 실행 직전에 PID <PID>, <GPU_UUID>, digest를 확인한다. 실행 중에도 driver가 단위마다 확인한다.

## 예상 시간
- 단위당 11.3~12.7초(v2·dev 실측)로 잡으면 3,024단위에 약 9.5~10.7시간이 걸린다.
- 2026-11-13 21:55 KST에 시작하면 **11-14 07:25~08:35 KST** 종료가 예상된다. 새 과제의 길이 차이에 따라 늘어날 수 있다.
