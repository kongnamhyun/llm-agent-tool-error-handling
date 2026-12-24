# 논문 표 집계 기준 (집계 전 고정, 2026-11-24)

- 모델 호출은 없다. 기존 폴더는 읽기만 하고, 쓰기는 `thesis_tables_20261124/`에만 한다.
- 이 문서의 sha256은 `TABLE_CRITERIA.sha256`에 기록한다. 기준에 없는 경우가 생기면 보고서의 "기준 적용 중 정한 사항"에 적는다.

## 0. 원본과 유효 단위
- 14B 10조건: `main_c1_14b_20261113`의 main phase 단위.
  - 유효 = outcome OK 또는 echo 표시(본실험 규칙).
  - 단위 목록은 `ANALYSIS_UNITS_20261116.json`, 단위 파일은 `<조건>/<모드>/rep<k>/runs/<과제>/`.
- S5h: `strongrule_c1_14b_20261123`의 main phase 단위. 유효 = outcome OK. 단위 목록은 `ANALYSIS_UNITS_S5H.json`.
- 32B: `confirm_c1_32b_20261116`의 main phase 단위(S0a/S2h/S4h, rep1). 유효 = outcome OK. 단위 목록은 `ANALYSIS_UNITS_32B.json`.
- 과제 집합:
  - 14B·S5h 주 분석 33과제(14B P0 3회 중 2회 이상 PASS), 민감도 48과제.
  - 32B는 40과제(32B P0 rep1 PASS)다.
- 무효 단위는 모든 계산에서 뺀다. 뺀 수는 표에 적는다.

## 1. 추가 호출 비용 표 (RQ3)

단위별 값은 단위 디렉터리의 원시 기록에서 읽는다.

| 항목 | 정의 | 원천 |
|---|---|---|
| 모델 요청 수 | SDK `chat.completions.create` 호출 수 | `requests.jsonl` 줄 수 |
| 모델 제안 실행 호출 | origin=model_proposal이고 executed=true인 행 수 | `CALL_LEDGER.json` |
| 하네스 자동 재시도 | origin=harness_auto_retry인 행 수 | `CALL_LEDGER.json` |
| 폐기된 제안 호출 | origin=model_proposal이고 executed=false인 행 수(공식 Agent가 둘째 이후 호출을 실행하지 않음) | `CALL_LEDGER.json` |
| 도구 실행 합계 | 모델 제안 실행 + 하네스 자동 재시도 | 위 둘의 합. `executed.jsonl` 줄 수와 같아야 한다(다르면 보고) |
| 입력 토큰, 출력 토큰 | 오류 없는 응답의 `input_tokens`, `output_tokens` 합. 값이 null인 응답이 있으면 그 단위의 토큰은 "미기록" | `responses.jsonl` |
| 실행 시간(초) | `RUN.json` `elapsed_sec` | |

- **첫 주입 오류 이후 구간.**
  - 기준점 f: `executed.jsonl`에서 처음으로 `perturbation_status == "perturbed"`인 실행이다. 그 실행의 `request_index`를 r_f라 한다.
  - 이후 모델 요청 수: request_index > r_f인 SDK 요청 수다. 오류 호출을 만든 요청 자체는 넣지 않는다.
  - 이후 도구 실행 수: seq ≥ f.seq인 실행 수다. **최초 오류 호출을 포함한다.** 모델 제안 실행과 하네스 자동 재시도로 나눠 낸다(CALL_LEDGER origin으로 구분).
  - 섭동 실행이 없는 단위는 이 구간 값이 없다(평균 계산에서 뺀다).
- **범위.**
  1. 전체 실행: 유효 단위 전부.
  2. 주입 오류에 노출된 실행: 섭동 실행이 1개 이상인 단위.
  3. 공식 PASS 실행: 공식 판정 PASS인 단위.
- **통계.** 조건 × 모드(P1, P2) × 범위 × 과제 집합마다 단위 수, 평균, 표준편차(표본 표준편차, n−1)를 낸다. n<2이면 표준편차는 빈칸이다.
- **대응 성공 1건당 비용 (보조).**
  - 대응 성공 1건 = 같은 조건·과제·rep에서 P1 단위와 P2 단위가 둘 다 유효하고 둘 다 공식 PASS인 쌍(실행 단위 수준).
  - 분자: 그 조건·과제 집합의 유효 P1·P2 단위 전부(실패 포함)의 비용 합.
  - 분모: 대응 성공 쌍 수. 0이면 "계산 불가"로 적는다.
  - 항목: 모델 요청 수, 도구 실행 합계, 입력 토큰, 출력 토큰, 실행 시간.
- 기록이 없는 항목은 "미기록"으로 두고 추정하지 않는다.

## 2. Ⅴ장 핵심 표

값은 원본 JSON·CSV에서 읽는다. 단위 기록에서 다시 계산한 값과 비교해 다르면 차이를 보고한다.

1. **조건별 대응 성과 (14B 10조건 + S5h, 주 분석 33과제, 과제 다수결).**
   - 지표: P1 PASS, P2 PASS, 대응 성공률(성공 과제 수 / 유효 과제 수)과 Wilson 95% 구간(z=1.959964).
   - 원천: 10조건은 `MAIN_RESULTS_20261116.json` results.primary.rates(task_majority, task_majority_successes, task_majority_n), Wilson은 `thesis_checks_20261118/check4_rates_wilson.csv`. S5h는 `S5H_RESULTS.json` results.primary.rates(successes, n, wilson).
   - 재계산: 단위 목록의 official_pass로 과제 다수결(유효 rep 2개 이상, 그중 2개 이상 PASS)을 다시 계산해 비교한다. Wilson도 다시 계산해 비교한다.
2. **2×2 구성 요소 비교 (S0b, S2, S0a, S2h, 33과제).**
   - 대응 성공률, P1 PASS, P2 PASS: 표 1과 같은 원천.
   - 실패 위치: `thesis_checks_2_20261124/c_unit_table.csv`(14B, task_set 33)의 위치 1·2·3·판단 어려움 단위 수(모드별).
   - 평균 모델 요청 수: 1절 비용 표의 "전체 실행" 평균(모드별).
3. **실패 위치 표.**
   - 원천: `thesis_checks_2_20261124/c_unit_table.csv`와 `c_task_majority_table.csv`. 14B 11조건은 33과제, 32B는 40과제다.
   - 실행 단위 수준임을 표에 적는다(14B는 조건·모드별 33과제 × 3회 = 99실행, 32B는 40실행). 과제 다수결 표는 따로 둔다.
4. **32B 보조 표 (S0a, S2h, S4h, 40과제, rep1).**
   - 원천: `CONFIRM_32B_RESULTS.json` results.primary.rates(rate, successes, n, ci = 부트스트랩)와 `check4_rates_wilson.csv`의 Wilson.
   - 재계산: 단위 목록에서 다시 계산해 비교한다.

- 각 표는 CSV와 마크다운으로 만든다. 표마다 원본 파일 경로와 sha256을 적는다.

## 산출물
- `THESIS_TABLES_REPORT.md`, `STOPPED_WORK_STATUS.md`, `cost_*.csv`, `table_*.csv`, `THESIS_TABLES.json`, `thesis_tables_20261124.py`.
