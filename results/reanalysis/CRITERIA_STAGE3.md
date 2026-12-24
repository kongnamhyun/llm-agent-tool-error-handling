# C1 재분석 — A1 분석과 3단계 통합 기준 (32B S5h 추가)

- 작성: 2026-12-01. 32B S5h 실행 중, 결과를 보기 전에 고정한다. sha256은 `CRITERIA_STAGE3.sha256`에 적는다.
- 상위 문서
  - `CRITERIA_STAGE1.md`(sha `c0bf9619…`): 0절의 공통 정의를 그대로 쓴다.
  - 32B S5h 계획 `s5h_posthoc_c1_32b_20261201/EXPERIMENT_PLAN_S5H.json`(sha `db1c100f…`)의 `analysis` 절: 여기 적은 것은 그 절을 구체화한 것이다.
- 성격: 사후 추가 실험의 분석이며, 읽기 전용이다. 모델 호출은 하지 않는다.

## 1. 32B S5h 단위 추출 (실행 폴더 안, 실행 뒤 1회)
- 스크립트: `s5h_posthoc_c1_32b_20261201/analysis_extract_s5h_32b.py`
  - GLM S5h 사후 실험 `analysis_extract_s5h_posthoc.py`와 같은 정의를 쓴다. 단위 경로에 phase가 없는 것만 다르다.
- 전제: `RUN_STATE_main.json` status completed, 96단위
- 단위마다 사후 무결성 재검사를 한다.
  - `integrity.check`
  - echo 표시(`integrity.echo_flags`)
  - 원천 코드 해시 대조
- 단위마다 기록하는 값
  - 공식 판정(평가 JSON `pass` = RUN.json `official_pass` 확인), `failure_reason`
  - 공식 `MetricsCalculator` 행(`hit` 포함)
  - `cost`(`aux_metrics_reference.cost`: responses, executed, auto_retries, elapsed, input_tokens, output_tokens)
  - 시간 초과 표시(`timeout_flags.unit_flags`)
  - 실행기 종료 기록
- 출력: `ANALYSIS_UNITS_S5H_32B.json`, `POST_RUN_INTEGRITY.json`
- 무결성 재검사 실패나 원천 해시 불일치가 있으면 추출을 멈추고 보고한다.

## 2. A1 결과 (32B 분석 40과제)
- 유효 단위
  - S5h는 outcome OK만 유효하다(계획).
  - 기존 32B S0a·S2h·S4h 단위는 outcome OK 또는 echo 표시면 유효하다.
- 지표: P1 PASS, P2 PASS, 대응 성공(rep1). 성공 수 / 결측 아닌 과제 수, Wilson 95%
- 검정
  - S5h vs S0a, S5h vs S2h에 exact McNemar를 쓴다.
  - Holm 보정은 이 2개 묶음 안에서 지표마다 한다.
  - 48과제 전체를 민감도 분석으로 같은 방식으로 낸다.
- 비용 (검정 없이 기술 통계만)
  - 대상: S0a·S2h·S4h·S5h × P1·P2, 유효 단위
  - 값
    - 모델 요청 수(`cost.responses`)
    - 입력 토큰(`cost.input_tokens`)
    - 출력 토큰(`cost.output_tokens`)
    - 시간(`cost.elapsed`, 초)
    - 실행 도구 호출(`cost.executed`)
  - 각 값의 합계, 단위 평균, 중앙값을 낸다.
  - 범위는 40과제(본문)와 48과제(CSV)다.
  - S5h − S2h 차이(합계 기준)도 적는다.
- S5h 고유 기록
  - 실행기 종료 단위 수(모드별)와 그 단위의 공식 PASS 수
  - P2 PASS 가운데 실행기 종료 단위 수
- 실행 무결성
  - 사후 무결성 재검사 실패 수, echo 표시 수, 시간 초과 표시 수
  - 모든 단위 RUN.json의 `model`, `model_digest`, `plan_sha256` 일치
  - warm-up 기록
  - **첫 요청 동일성(보고만)**
    - 각 S5h 단위의 첫 wire 요청 본문(`wire_requests.jsonl`의 request_index 최소 줄)을, 32B 확인 실험의 같은 과제·모드 S2h rep1 단위 첫 wire 요청 본문과 비교한다.
    - 본문은 JSON으로 해석해서 비교한다. 바이트 비교도 함께 적는다.
    - 일치 수 / 96을 낸다.

## 3. 3단계 통합 (B2·B3에 32B S5h 추가)
- 원천 추가: 32B S5h 단위 `s5h_posthoc_c1_32b_20261201/ANALYSIS_UNITS_S5H_32B.json`과 실행 폴더 `s5h_posthoc_c1_32b_20261201/S5h/...`
- Holm 묶음 추가: **32B S5h 사후 (2개)** = S5h vs S0a, S5h vs S2h. 기존 32B (2개) 묶음은 그대로 둔다.
- B2 오류 도달 기준
  - 1단계 B2와 같은 정의다.
  - 32B S5h 단위의 `hit`과 실행 기록의 일치 여부를 다시 확인한다.
  - 단위 표, 과제 표, 비교 표에 32B S5h 행을 더한다.
- B3 공통 과제
  - 공통 18과제(1단계 C1r)에 32B S5h의 P1·P2·대응 성공을 더한다.
  - 32B S5h 사후 묶음의 McNemar + Holm을 더한다.
- 나머지 수치는 1단계 결과와 같아야 한다. 이 일치를 확인해 적는다.
- 스크립트: `reanalysis_stage3.py`. 1단계 스크립트의 함수를 그대로 쓰고, 32B 원천과 묶음만 더한다.
- 산출
  - `STAGE3_RESULTS.json`
  - `tables/B2_*_with32BS5h.csv`, `tables/B3_*_with32BS5h.csv`, `tables/A1_*.csv`
  - `FINAL_REPORT.md`(B1~B7, A1 핵심 숫자와 파일 경로)
