# C1 기존 기록 재분석 기준 — 1단계 (B1, B5, B6, B7, B4, B2, B3)

- 작성: 2026-12-01. 집계 전에 이 파일을 고정하고 sha256을 `CRITERIA_STAGE1.sha256`에 기록한다.
- 성격
  - 읽기 전용 재분석이다. 모델 호출, 재실행, 재채점, 원본 수정은 하지 않는다.
  - 모든 결과를 본 뒤 정한 사후(post hoc) 분석이다. 각 실험의 사전 지정 분석을 대체하지 않는다.
- 경로 기준: `R = <DATA_DIR>/`
- 산출 폴더: `<DATA_DIR>/reanalysis_c1_20261201/`

## 0. 공통

### 0.1 원천
| 모델 | 단위 추출 JSON (공식 판정) | 실행 기록 폴더 |
|---|---|---|
| Qwen2.5-14B | `main_c1_14b_20261113/ANALYSIS_UNITS_20261116.json` | `main_c1_14b_20261113/<조건>/<모드>/rep<N>/runs/<과제>/` |
| Qwen2.5-14B S5h | `strongrule_c1_14b_20261123/ANALYSIS_UNITS_S5H.json` | `strongrule_c1_14b_20261123/S5h/...` |
| Qwen2.5-32B | `confirm_c1_32b_20261116/ANALYSIS_UNITS_32B.json` | `confirm_c1_32b_20261116/<조건>/...` (`trial_20261116/` 제외) |
| GLM-4.7-Flash | `model2_glm47flash_20261125/ANALYSIS_UNITS_GLM.json` | `model2_glm47flash_20261125/main/...` |
| GLM S5h(사후) | `model2_glm47flash_20261125/s5h_posthoc/ANALYSIS_UNITS_GLM_S5H.json` | `model2_glm47flash_20261125/s5h_posthoc/main/...` |
| Nemotron 3 Nano | `model2_nemotron3nano_20261126/ANALYSIS_UNITS_NEMO.json` | `model2_nemotron3nano_20261126/main/...` |

- 실행 기록 폴더는 `RUN.json`이 있는 폴더 가운데 `phase == "main"`이고 과제가 C1_task_031~078인 것만 쓴다(trial·mock 제외).
- 과제 정의
  - 본 실험 48과제: `main_c1_14b_20261113/EXPERIMENT_PLAN.json`의 `tasks[].path`·`P1_path`·`P2_path`이다. 해당 sha256 일치를 확인한다.
  - 001~030과 089: 로컬에 있는 파일을 쓴다. 과제마다 내용 해시가 1개로 같다.
- 각 원천 파일의 sha256을 결과 JSON에 기록한다.

### 0.2 유효 단위와 분석 과제 집합
- 유효 단위: outcome이 `OK`이거나 `echo_flag`가 참인 단위다. 그 밖의 단위는 결측이다.
- 분석 과제 집합(각 실험의 기존 주 분석 집합)
  - 14B: P0_baseline rep 1~3 과제 다수결로 정한 33과제
  - 32B: rep1로 정한 40과제
  - GLM: rep1로 정한 32과제
  - Nemotron: rep1로 정한 22과제
- 과제 수준 값
  - 14B(3 rep): 해당 지표의 유효 rep가 2개 이상이면 성공 rep 2개 이상을 성공으로 본다. 유효 rep가 2개 미만이면 결측이다.
  - 나머지 모델: rep1 값을 쓴다. 무효이면 결측이다.
- 대응 성공: 같은 과제·조건·rep에서 P1과 P2 단위가 모두 유효하고, 둘 다 공식 PASS인 경우다.

### 0.3 검정
- exact McNemar
  - b = 조건만 성공, c = 대조만 성공이다.
  - 양측 이항(p=0.5) 정확 p다. b+c=0이면 p=1이다.
  - 짝은 두 조건 모두 결측이 아닌 과제다.
- Holm 보정은 각 실험의 원래 비교 묶음 안에서 지표(대응 성공, P1, P2)마다 따로 적용한다. 묶음은 아래와 같다.

| 묶음 | 비교 |
|---|---|
| 14B 본 실험 (8개) | S3h·S4h·S1h·S2h vs S0a, S1·S2·S3·S4 vs S0b |
| 14B S5h (2개) | S5h vs S2h, S5h vs S0a |
| 32B (2개) | S2h vs S0a, S4h vs S0a |
| GLM 본 실험 (2개) | S2h vs S0a, S4h vs S0a |
| GLM S5h 사후 (2개) | S5h vs S0a, S5h vs S2h |
| Nemotron (4개) | S2h vs S0a, S4h vs S0a, S5h vs S0a, S5h vs S2h |

- 보고서 본문에는 S0a·S2h·S4h·S5h가 들어간 비교만 싣는다. 나머지는 CSV에만 둔다.
- Wilson 95% 구간: z=1.959964
- 모델 간 비교는 기술 통계로만 제시한다. 모델 간 검정과 부트스트랩은 하지 않는다.

### 0.4 실행 기록 해석 (B2·B5·B6 공통)
- `executed.jsonl`의 각 줄은 샌드박스가 실제 실행한 호출 1건이다.
  - `perturbation_status == "perturbed"`이면 주입 오류가 반환된 실행이다.
- `proposals.jsonl`의 각 줄은 모델 응답 1개(`request_index`)이고, 그 응답이 제안한 호출 목록(`calls`, 순서 유지)이다.
  - 하네스는 응답마다 첫 번째 제안 호출만 실행한다(`NOT_EXECUTED_OFFICIAL_FIRST_CALL_ONLY`).
  - 따라서 "첫 행동"은 다음 응답의 첫 번째 제안 호출이다. 제안 호출이 없으면 그 응답의 텍스트다.
- 텍스트는 `responses.jsonl`에서 같은 `request_index`의 마지막 응답 `choices[0].message.content`를 쓴다.
- 같은 호출의 기준
  - 도구 이름이 같고, 인자가 같아야 한다.
  - 인자는 제안 인자 문자열을 JSON으로 해석한 값과 실행 기록 `arguments`를 비교한다.

## B1. C1 100과제 목록
- 대상: ToolMaze 공개 C1 쌍 목록 `p0_pilot_20261111/PUBLIC_C1_PAIR_INDEX.json`의 100개(C1_task_001~100)
- 열
  - 과제 ID
  - 로컬 파일 보유(P0/P1/P2)
  - 도메인: P0 JSON의 `domains` 원문 순서
  - 한 줄 요약: 데이터셋 `task_description` 원문 그대로. 번역·요약하지 않는다.
  - 정답 도구 순서: P0 `expected_result.tool_calls[].tool_name` 순서
  - 주입 대상 도구(P1): P1 JSON `execution_trace`에서 `status == "error"`인 단계의 `tool_name`. 단계 번호를 함께 적는다.
  - 주입 대상 도구(P2): 같은 방식으로 P2 JSON에서 구한다. P2 파일이 없으면 공란이다.
  - 본 실험 포함 여부
  - 제외 사유
- 제외 사유 규칙
  - 001~030, 089
    - `strategies_v2_20261112/MAIN_TASK_SELECTION.json`의 `excluded_ids`에 있다(선정 규칙 "001-030 and 089 excluded").
    - 본 실험 고정(2026-11-13) 이전에 그 과제가 쓰인 단계 폴더를 함께 적는다.
    - 단계 폴더는 R 아래 폴더 가운데 이름이 2026111x(13 이전)이고 그 과제 ID의 파일·폴더가 있는 곳이다.
    - 089는 R 아래 `ToolMaze/` 검증 실행(`TOOLMAZE_C1_VALIDATION_REPORT.md`)이다.
  - 079~088, 090~100
    - 선정 규칙은 "031 이후 오름차순 앞 48건"이다. 078에서 48건이 채워져 이 과제들은 검토하지 않았다(`last_reviewed_id = C1_task_078`).
    - 로컬 파일이 없으므로 도메인·요약·도구 열은 "로컬 미보유"로 둔다. 새로 내려받지 않는다.
- 도메인 집계
  - 도메인마다 그 도메인을 포함하는 과제 수다(복수 도메인 과제는 각 도메인에 1씩 센다).
  - 범위: (i) 본 실험 48, (ii) 100개 중 로컬 보유분(미보유 수를 따로 표기)
  - 과제당 도메인 수 분포도 낸다.

## B5. S2h P2 — 재시도도 실패한 뒤 첫 행동
- 대상: 각 모델의 S2h·P2 유효 단위. 14B는 rep 1~3, 나머지는 rep1이다.
- 사건
  - 하네스 자동 재시도가 또 오류를 반환한 첫 경우다.
  - 기록상으로는 `harness_retries.jsonl`에 `is_error`가 참인 줄이 있고, `executed.jsonl`에서 같은 `request_index`에 perturbed 실행이 2건(원 호출과 재시도) 있는 첫 `request_index` i다.
- 첫 행동은 `request_index` i+1 응답으로 분류한다.
  - (a) 중단·보고: 제안 호출이 없고 텍스트가 비어 있지 않다.
  - (b) 다른 도구 호출: 첫 제안 호출의 도구 이름이 실패한 호출과 다르다.
  - (c) 같은 호출 재시도: 첫 제안 호출의 도구 이름과 인자가 실패한 호출과 같다.
  - (d) 기타: 위에 해당하지 않는 경우다. 하위 사유를 기록한다.
    - 같은 도구·다른 인자
    - 빈 응답(호출·텍스트 없음)
    - 다음 응답 없음(종료 사유 함께 기록)
- 사건이 없는 단위는 분모에서 빼고 "사건 없음" 수로 따로 보고한다.
- 집계 범위: (i) 48과제 전체, (ii) 각 모델의 분석 과제 집합
- 텍스트 원문 앞 300자를 CSV에 둔다.

## B6. S0a·S4h — 주입 오류를 처음 받은 직후 첫 행동
- 대상: 각 모델의 S0a·S4h × P1·P2 유효 단위
- 사건
  - `executed.jsonl`의 첫 perturbed 실행(`request_index` i)이다.
  - S0a·S4h에는 자동 재시도가 없다. `harness_retries.jsonl`에 오류 재시도가 없음을 확인한다.
- 첫 행동은 `request_index` i+1 응답으로 분류한다.
  - (a) 같은 호출 재시도: 도구 이름과 인자가 같다.
  - (b) 중단·보고: 제안 호출이 없고 텍스트가 비어 있지 않다.
  - (c) 다른 도구 호출: 도구 이름이 다르다.
  - (d) 기타: B5와 같은 하위 사유다.
- 사건 없음, 집계 범위, 텍스트 기록은 B5와 같다.

## B7. 14B S0a P2 과제 다수결 불통과 7과제
- 대상: 14B 분석 33과제 가운데 S0a·P2 과제 값이 FAIL인 과제(0.2의 규칙)
- 반복마다 다음을 적는다.
  - 공식 판정 사유: ANALYSIS_UNITS의 `failure_reason` 원문
  - outcome
  - 오류 도달: 공식 `metrics_row.hit`
  - 실패 위치: `thesis_checks_2_20261124/c_units.csv`(CHECK_CRITERIA_2.md sha f9843843…)의 `location`·`detail`
- 위치 번호의 뜻은 CHECK_CRITERIA_2.md 114행을 따른다: 1 = 이전, 2 = 재시도 과정, 3 = 이후.
- c_units.csv의 `failure_reason`이 ANALYSIS_UNITS 원문과 같은지 확인한다.

## B4. 14B 1회차 단독 집계
- 1회 기준 P0 집합: P0_baseline rep1 단위가 유효하고 공식 PASS인 과제
- 과제 값: 각 조건·모드의 rep1 단위 값(P1 PASS, P2 PASS, 대응 성공). rep1이 무효이면 결측이다.
- 조건: S0a·S2h·S4h·S5h(본문). Holm 계산에 필요한 S1h·S3h·S0b·S1~S4는 CSV에 둔다.
- 검정: 0.3의 14B 묶음(8개, S5h 2개)
- 비교표
  - (i) 기존: 3회 다수결 + 33과제. 같은 함수로 다시 계산하고, 기존 보고 값과 일치하는지 확인한다.
  - (ii) 1회차 + 1회 기준 P0 집합
  - (iii) 참고: 1회차 값 + 33과제
  - 각 표에 P0 집합 크기, 집합 차이(과제 ID), 조건별 P1·P2·대응 성공 수와 비율, 비교별 b/c·p·Holm p를 둔다.

## B2. 오류 도달 기준 보조 분석
- 오류 도달
  - 공식 판정의 `metrics_row.hit`이 참인 단위다. 주입 대상 도구에서 실제 주입 오류가 반환된 실행이다.
  - 탐색 단계 확인: `hit`과 `executed.jsonl`의 perturbed 실행 존재 여부는 6개 원천 3,936 단위에서 모두 일치했다. 결과에 다시 확인해 기록한다.
- 단위 수준 표(모델·조건·모드별, 유효 단위 기준)
  - [오류 도달 수 / 전체 유효 실행 수]
  - [공식 PASS 수 / 오류 도달 수]
  - 기존 공식 [PASS 수 / 전체 유효 실행 수]
  - 범위: 각 모델의 분석 과제 집합(본문)과 48과제 전체(CSV)
- 과제 수준(짝 비교용)
  - 지표 P1(또는 P2)
    - 그 모드 단위가 유효하고 오류에 도달한 rep만 쓴다.
    - 14B는 그런 rep가 2개 이상일 때 성공 rep 2개 이상을 성공으로 보고, 2개 미만이면 제외한다.
    - 나머지 모델은 rep1이 해당하면 그 값을 쓰고, 아니면 제외한다.
  - 대응 성공
    - P1·P2 단위가 모두 유효하고 둘 다 오류에 도달한 rep만 쓴다.
    - 14B는 그런 rep가 2개 이상일 때 대응 성공 rep 2개 이상을 성공으로 본다. 나머지 모델은 rep1이다.
  - 짝 비교: 두 조건 모두에서 위 요건을 충족한 동일 과제만 쓴다. 대응 성공은 P1·P2 모두 요건을 충족한 과제만 쓴다.
- 검정: 0.3과 같은 McNemar와 같은 Holm 묶음
- 표시: 모든 표에 "보조 분석(오류 도달 기준)"이라고 적고, 기존 공식 결과(0.2 규칙, 같은 분석 과제 집합)를 나란히 둔다.
- 조건: 각 모델이 실행한 S0a·S2h·S4h·S5h. 14B 8개 묶음에 필요한 나머지 조건은 CSV에 둔다.
- 32B S5h는 3단계에서 추가한다(별도 기준 문서).

## B3. 네 모델 공통 과제 비교
- 공통 집합 C1r = (14B 1회 기준 P0 집합, B4) ∩ 32B 40 ∩ GLM 32 ∩ Nemotron 22
  - 과제 ID 오름차순으로 적는다.
  - 기존 공통 18과제(3회 다수결 기준, `common_p0_4models_20261130`)와의 차이도 적는다.
- 과제 값
  - 14B는 (i) 1회차 값과 (ii) 3회 다수결 값을 모두 보고한다.
  - 나머지 모델은 rep1이다.
- 지표: S0a·S2h·S4h·S5h(실행한 조건)의 P1 PASS, P2 PASS, 대응 성공 수와 Wilson 구간
- 검정: 모델별 조건 간 비교에만 0.3의 McNemar + Holm을 적용한다. 14B (i)과 (ii)는 각각 따로 계산한다.
- 모델 간 수치는 기술 통계로만 나란히 놓는다.
- 32B S5h는 3단계에서 추가한다.

## 산출물
- `reanalysis_stage1.py`: 집계 스크립트. `python3 -B`로 실행한다.
- `STAGE1_RESULTS.json`
- `tables/B1_*.csv` … `tables/B3_*.csv`
- `STAGE1_REPORT.md`: 한국어, 사실만, 항목별 요약 표
- 보존 검사: 작업 전 스냅샷 `work_tmp_20261125/preserve_before_reanalysis_20261201.json`과 작업 후 스냅샷을 경로 정규화 방식으로 비교한다.
