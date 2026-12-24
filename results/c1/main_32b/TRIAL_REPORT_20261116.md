# 32B 시간 초과 시험 실행 보고 (2026-11-16)

시험 계획 `trial_20261116/EXPERIMENT_PLAN.json` sha256 `45407120aa4b76d69878bc66198b123d93f364bf1724384f29dd9c87b73fc174`. 실행 상태 completed, 2026-11-16T13:31:40.421934+00:00 → 2026-11-16T13:36:26.514180+00:00.
기록만 읽어 집계했다(`trial_report_20261116.py`). 14B 비교값은 같은 과제·조건·모드의 기존 개발 기록(p1_pilot_14b_official_20261111 P0, strategies_v2_20261112 S2h/S4h)이다.

## 시간 초과·재요청

| 항목 | 건수 |
|---|---|
| 공식 Agent SDK 호출 예외(시간 초과 등) | 0 |
| 공식 Agent 전송 오류 재시도 메시지 | 0 |
| 공식 Agent 빈 응답 재요청 | 0 |
| SDK 내부 HTTP 재시도(wire 요청 − SDK 호출) | 1 |
| 응답 없는 wire 요청 | 1 |
| 빈 응답(inspections) | 0 |

판정: 시간 초과 또는 재요청 발생 → 본실행 계획 고정하지 않음.

## 소요 시간

| 항목 | 32B | 14B(같은 단위) |
|---|---|---|
| 응답별 소요 시간 | 평균 3.6s, 중앙값 2.01s, 최대 51.44s (n=74) | 평균 1.71s, 중앙값 1.12s, 최대 8.65s (n=73) |
| 단위당 소요 시간 | 평균 23.59s, 중앙값 21.81s, 최대 64.59s (n=12) | 평균 11.84s, 중앙값 12.07s, 최대 17.26s (n=12) |
| 응답 출력 토큰 | 평균 93.16, 최대 352 | |
| 출력 속도(토큰/초, 0.5초 초과 응답) | 평균 28.49, 중앙값 29.85 | |
| 런타임 컨텍스트 길이(/api/ps) | [32768] | 32768 (14B 본실험) |

- 시간 초과 여유: 공식 Agent 요청 시간 제한 45초. 중앙 출력 속도로 max_tokens 2048개를 모두 생성하면 약 68.6초가 걸린다(관측이 아닌 계산값).

## 단위별

| 단위 | 결과 | 공식 PASS | 종료 사유 | 응답 수 | 단위 시간(s) | 최대 응답(s) | 최대 출력 토큰 | 14B 단위 시간(s) | 14B 최대 응답(s) |
|---|---|---|---|---|---|---|---|---|---|
| trial/S0a/P0/C1_task_019/1 | OK | True | FINAL_ANSWER | 6 | 64.59 | 51.44 | 213 | 17.26 | 8.65 |
| trial/S0a/P0/C1_task_020/1 | OK | True | FINAL_ANSWER | 7 | 24.43 | 10.19 | 343 | 12.21 | 3.79 |
| trial/S0a/P0/C1_task_022/1 | OK | True | FINAL_ANSWER | 6 | 19.99 | 6.22 | 194 | 10.9 | 3.42 |
| trial/S2h/P1/C1_task_019/1 | OK | True | FINAL_ANSWER | 6 | 17.57 | 7.12 | 213 | 10.34 | 3.72 |
| trial/S2h/P1/C1_task_020/1 | OK | True | FINAL_ANSWER | 7 | 23.81 | 10.47 | 352 | 12.21 | 3.88 |
| trial/S2h/P1/C1_task_022/1 | OK | True | FINAL_ANSWER | 6 | 21.04 | 6.27 | 195 | 11.93 | 3.51 |
| trial/S2h/P2/C1_task_019/1 | OK | True | FINAL_ANSWER | 5 | 13.3 | 6.84 | 213 | 10.04 | 3.66 |
| trial/S2h/P2/C1_task_020/1 | OK | True | FINAL_ANSWER | 7 | 22.58 | 10.29 | 347 | 12.26 | 3.81 |
| trial/S2h/P2/C1_task_022/1 | OK | True | FINAL_ANSWER | 5 | 16.7 | 6.19 | 195 | 10.03 | 3.51 |
| trial/S4h/P1/C1_task_019/1 | OK | False | FINAL_ANSWER | 5 | 13.24 | 6.79 | 213 | 10.27 | 3.72 |
| trial/S4h/P1/C1_task_020/1 | OK | False | FINAL_ANSWER | 7 | 22.72 | 10.33 | 347 | 12.24 | 3.87 |
| trial/S4h/P1/C1_task_022/1 | OK | True | FINAL_ANSWER | 7 | 23.16 | 6.2 | 195 | 12.42 | 3.54 |

## 본실행(336단위) 예상 시간

- 규칙: sum over the 7 (strategy, mode) arms of 48 x 14B main rep1 mean unit time, times the 32B/14B unit-time ratio on the trial units (+ driver overhead not included)
- 32B/14B 단위 시간 비(시험 12단위): 1.992
- 14B 본실험 rep1 평균 단위 시간(s): S0a/P0 15.1, S0a/P1 11.2, S0a/P2 11.4, S2h/P1 12.9, S2h/P2 11.3, S4h/P1 10.7, S4h/P2 11.3
- 추정: 약 2.22시간 (단순 추정: 시험 평균 단위 시간 × 336 = 2.2시간). 단위 사이 서버 확인 등 부가 시간은 포함하지 않았다.

이 시험은 개발 과제(019·020·022)에서 시간만 확인하려는 것이며 성능 비교에 쓰지 않는다.
