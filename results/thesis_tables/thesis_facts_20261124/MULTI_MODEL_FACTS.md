# 다른 계열 모델 결과 모음 (2026-11-28, 오프라인)

- 이 파일은 기존 보고서와 JSON에서 숫자를 옮겨 모은 것이다. 새 실행, 모델 호출, 재계산은 하지 않았다. 반올림은 원본 그대로 두었다.
- 경로는 `<DATA_DIR>/` 기준이다.
- 표의 조건은 공통 조건(S0a, S2h, S4h, S5h)만 옮겼다. 14B 본실험의 나머지 조건(S1h, S3h, S0b, S1~S4)은 원본 보고서에 있다.
- "원본에 없음"은 해당 값이 원본 보고서·JSON에 적혀 있지 않다는 뜻이다. 이 파일에서 새로 계산하지 않았다.

## 공통 사항 (모든 모델)
- 서버: Ollama 0.23.2, 127.0.0.1:11436, PID <PID>, <GPU_UUID>.
- 생성 설정: temperature 0, max_tokens 2048, timeout 45초, max_rounds 25.
- 과제: ToolMaze C1 48과제(C1_task_031~078).
- 공식 OpenAIAgent는 첫 호출만 실행한다.
- 출처: `thesis_facts_20261124/METHODS_FACTS.md` 2절, 4절.
- 대응 성공은 같은 과제·조건에서 P1 공식 PASS이면서 P2 공식 PASS인 경우다. 14B 본실험 보고서는 이를 "구분 성공"이라 부른다.
- S5h는 S2h와 같고, 재시도도 오류이면 모델을 다시 부르지 않고 실행기가 고정 문구로 끝낸다. 출처: METHODS_FACTS.md 1-2.
  - S0a·S2h·S4h에는 실행기 종료 기능이 없다. 그래서 이 조건들의 P2 PASS는 모두 모델 최종 답변으로 끝난 단위다.

---

## 1. Qwen2.5 14B

### 1.1 모델 정보

| 항목 | 값 | 출처 |
|---|---|---|
| 태그 | `qwen2.5:14b` | METHODS_FACTS.md 2절 |
| digest 앞 12자 | `7cdf5a0187d5` | METHODS_FACTS.md 2절 |
| 크기 | Q4_K_M, 14.8B, 8.99GB, ctx 32,768 | `<DATA_DIR>/model2_survey_20261125/MODEL2_SURVEY.md` 19행 |
| 라이선스 | 원본에 없음 | - |
| 추론 설정 | 추론 관련 요청 인자 없음. capabilities는 completion·tools이다 | MODEL2_SURVEY.md 19행 |
| 반복 | 본실험 rep 3. 과제 결과는 3회 중 2회 이상 성공(과제 다수결)이다. S5h도 rep 3 | METHODS_FACTS.md 5절 |

### 1.2 P0 통과
- P0 다수결 PASS(3회 중 2회 이상)는 **33/48**이다. 3/3이 32과제, 2/3이 1과제(C1_task_054)다.
- 출처: `main_c1_14b_20261113/MAIN_RESULTS_REPORT.md` 2절.

### 1.3 조건별 성과 (주 분석 33과제, 과제 다수결, Wilson 95%)

| 조건 | P1 PASS | Wilson | P2 PASS | Wilson | 대응 성공 | Wilson |
|---|---|---|---|---|---|---|
| S0a | 1/33 | [0.005, 0.153] | 26/33 | [0.622, 0.893] | 1/33 | [0.005, 0.153] |
| S2h | 26/33 | [0.622, 0.893] | 24/33 | [0.558, 0.849] | 23/33 | [0.527, 0.826] |
| S4h | 4/33 | [0.048, 0.273] | 26/33 | [0.622, 0.893] | 4/33 | [0.048, 0.273] |
| S5h | 26/33 | [0.622, 0.893] | 26/33 | [0.622, 0.893] | 24/33 | [0.558, 0.849] |

- 출처
  - S0a·S2h·S4h: `thesis_checks_20261118/THESIS_CHECKS_REPORT.md` 4.3절(`check4_rates_wilson.csv`)
  - S5h: `strongrule_c1_14b_20261123/S5H_RESULTS_REPORT.md` 1절
  - 성공 수: `main_c1_14b_20261113/MAIN_RESULTS_REPORT.md` 0절, `thesis_tables_20261124/table1_condition_performance_33.md`

### 1.4 McNemar (대응 성공, 과제 다수결, exact)

| 비교 | 짝 과제 | b | c | 정확 p | Holm p | Holm 묶음 |
|---|---|---|---|---|---|---|
| S2h vs S0a | 33 | 22 | 0 | <0.0001 | <0.0001 | 14B 본실험 사전 지정 8개 비교 |
| S4h vs S0a | 33 | 3 | 0 | 0.2500 | 1.0000 | 14B 본실험 사전 지정 8개 비교 |
| S5h vs S2h | 33 | 1 | 0 | 1 | 1 | S5h 2개 비교(S5h vs S2h, S5h vs S0a) |
| S5h vs S0a | 33 | 23 | 0 | 2.38e-07 | 4.77e-07 | S5h 2개 비교(S5h vs S2h, S5h vs S0a) |

- 14B 본실험 8개 묶음은 S3h·S4h·S1h·S2h vs S0a와 S1·S2·S3·S4 vs S0b다(METHODS_FACTS.md 6절).
- 출처: `main_c1_14b_20261113/MAIN_RESULTS_REPORT.md` 3.2절, `strongrule_c1_14b_20261123/S5H_RESULTS_REPORT.md` 2절

### 1.5 P2 PASS의 종료 주체

| 조건 | P2 PASS(과제 다수결) | 종료 주체 |
|---|---|---|
| S0a, S2h, S4h | 26 / 24 / 26 (/33) | 모델(실행기 종료 기능 없음) |
| S5h | 26/33 | 실행기. 단위 기준으로 P2 공식 PASS 77건(99단위 중)이 모두 `final_answer_source=harness`다 |

- 출처: `strongrule_c1_14b_20261123/S5H_RESULTS_REPORT.md` 5절, METHODS_FACTS.md 1-2

### 1.6 P2 실행당 모델 요청과 입력 토큰 (33과제 × 3회 = 99실행, 평균 ± 표준편차)

| 조건 | 모델 요청 | 입력 토큰 |
|---|---|---|
| S0a | 4.62 ± 1.01 | 5715 ± 1513 |
| S2h | 4.66 ± 1.05 | 5814 ± 1517 |
| S4h | 4.64 ± 1.01 | 5775 ± 1483 |
| S5h | 3.81 ± 1.00 | 4554 ± 1349 |

- 출처: `thesis_tables_20261124/THESIS_TABLES_REPORT.md` 1-1절

### 1.7 사전 지정 / 사후 추가
- S0a·S2h·S4h 비교는 본실험 계획 `main_c1_14b_20261113/EXPERIMENT_PLAN.json`(sha `f85eb2de…`)의 사전 지정 8개 비교에 속한다.
- S5h는 별도 계획 `strongrule_c1_14b_20261123/EXPERIMENT_PLAN_S5H.json`(sha `ac8f3396…`)을 모델 호출 전에 고정했다. 본실험 기준으로는 추가 실험이다.
- Wilson 구간(S0a·S2h·S4h)은 후속 분석(thesis_checks_20261118)에서 추가했다. S5h 계획에는 사전에 들어 있었다.
- 출처: METHODS_FACTS.md 6절 "사전 계획 여부"

---

## 2. Qwen2.5 32B

### 2.1 모델 정보

| 항목 | 값 | 출처 |
|---|---|---|
| 태그 | `qwen2.5:32b` | METHODS_FACTS.md 2절 |
| digest 앞 12자 | `9f13ba1299af` | METHODS_FACTS.md 2절 |
| 크기 | Q4_K_M, 32.8B, 19.85GB | MODEL2_SURVEY.md 19행 |
| 라이선스 | 원본에 없음 | - |
| 추론 설정 | 추론 관련 요청 인자 없음 | `confirm_c1_32b_20261116/EXPERIMENT_PLAN.json` 설정(14B와 같음) |
| 반복 | rep1 1회 | METHODS_FACTS.md 5절 |

### 2.2 P0 통과
- P0 rep1 PASS는 **40/48**이다. FAIL은 044, 048, 052, 056, 059, 067, 077, 078이다.
- 출처: `confirm_c1_32b_20261116/CONFIRM_32B_RESULTS_REPORT.md` 2절

### 2.3 조건별 성과 (주 분석 40과제, rep1, Wilson 95%)

| 조건 | P1 PASS | Wilson | P2 PASS | Wilson | 대응 성공 | Wilson |
|---|---|---|---|---|---|---|
| S0a | 0/40 | [0.000, 0.088] | 40/40 | [0.912, 1.000] | 0/40 | [0.000, 0.088] |
| S2h | 40/40 | [0.912, 1.000] | 40/40 | [0.912, 1.000] | 40/40 | [0.912, 1.000] |
| S4h | 18/40 | [0.307, 0.602] | 40/40 | [0.912, 1.000] | 18/40 | [0.307, 0.602] |
| S5h | 실행 없음 | - | 실행 없음 | - | 실행 없음 | - |

- 출처: `thesis_checks_20261118/THESIS_CHECKS_REPORT.md` 4.3절, `thesis_tables_20261124/table4_32b_40.md`

### 2.4 McNemar (대응 성공, exact)

| 비교 | 짝 과제 | b | c | 정확 p | Holm p | Holm 묶음 |
|---|---|---|---|---|---|---|
| S2h vs S0a | 40 | 40 | 0 | 1.82×10⁻¹² | 3.64×10⁻¹² | 32B 사전 지정 2개 비교 |
| S4h vs S0a | 40 | 18 | 0 | 7.63×10⁻⁶ | 7.63×10⁻⁶ | 32B 사전 지정 2개 비교 |

- 출처: `confirm_c1_32b_20261116/CONFIRM_32B_RESULTS_REPORT.md` 3절

### 2.5 P2 PASS의 종료 주체
- S0a·S2h·S4h의 P2 PASS 40/40/40은 모두 모델 최종 답변으로 끝난 단위다.
- 종료 사유는 모든 조건·모드에서 FINAL_ANSWER 48/48이다. 실행기 종료 기능은 없다.
- 출처: CONFIRM_32B_RESULTS_REPORT.md 1절, METHODS_FACTS.md 1-2

### 2.6 P2 실행당 모델 요청과 입력 토큰 (40실행, 평균 ± 표준편차)

| 조건 | 모델 요청 | 입력 토큰 |
|---|---|---|
| S0a | 4.85 ± 1.00 | 6049 ± 1587 |
| S2h | 4.85 ± 1.00 | 6098 ± 1587 |
| S4h | 4.85 ± 1.00 | 6111 ± 1587 |

- 출처: `thesis_tables_20261124/THESIS_TABLES_REPORT.md` 1-1절

### 2.7 사전 지정 / 사후 추가
- 2개 비교는 계획 `confirm_c1_32b_20261116/EXPERIMENT_PLAN.json`(sha `cd30eb1d…`)을 고정한 뒤 모델을 호출한 사전 지정 비교다.
- 32B 계획에 Wilson 구간이 사전에 들어 있었는지는 미확인이다(계획 `analysis.tests`에 Wilson 키 없음). Wilson 값은 후속 분석에서 계산했다.
- 출처: METHODS_FACTS.md 6절

---

## 3. GLM-4.7-Flash

### 3.1 모델 정보

| 항목 | 값 | 출처 |
|---|---|---|
| 태그 | `glm-4.7-flash:q4_K_M` | `model2_glm47flash_20261125/PRECHECK_REPORT.md` 4행 |
| digest 앞 12자 | `4475827791a2` | PRECHECK_REPORT.md 4행 |
| 크기 | 19,019,270,897바이트, 29.9B MoE, Q4_K_M | PRECHECK_REPORT.md 4행, MODEL2_RESULTS_REPORT.md 머리말 |
| 라이선스 | MIT License | PRECHECK_REPORT.md 15행 |
| 추론 설정 | 모든 요청에 `reasoning_effort: "none"`. 본 실험 wire 요청 2,197개 모두 이 값이 있었고, 응답 2,197개에 reasoning·thinking 키는 0개였다 | MODEL2_RESULTS_REPORT.md 머리말 |
| 반복 | rep1 1회 | MODEL2_RESULTS_REPORT.md 머리말 |

### 3.2 P0 통과
- P0 rep1 PASS는 **32/48**이다. FAIL 16과제는 035, 043, 045, 046, 048, 052, 056, 059, 066, 067, 069, 070, 074, 076, 077, 078이다.
- 출처: `model2_glm47flash_20261125/MODEL2_RESULTS_REPORT.md` 3절

### 3.3 조건별 성과 (주 분석 32과제, rep1, Wilson 95%)

| 조건 | P1 PASS | Wilson | P2 PASS | Wilson | 대응 성공 | Wilson |
|---|---|---|---|---|---|---|
| S0a | 1/32 | [0.006, 0.157] | 2/32 | [0.017, 0.201] | 0/32 | [0.000, 0.107] |
| S2h | 31/32 | [0.843, 0.994] | 3/32 | [0.032, 0.242] | 3/32 | [0.032, 0.242] |
| S4h | 27/32 | [0.682459, 0.931356] | 2/32 | [0.0173106, 0.201471] | 2/32 | [0.017, 0.201] |
| S5h (사후) | 31/32 | [0.843, 0.994] | 28/32 | [0.719, 0.950] | 28/32 | [0.719, 0.950] |

- 출처
  - 대응 성공 S0a·S2h·S4h: `MODEL2_RESULTS_REPORT.md` 4절
  - P1·P2 S0a·S2h와 S5h 전체: `s5h_posthoc/S5H_POSTHOC_REPORT.md` 1절
  - S4h P1·P2 Wilson: 보고서에 없어 `analysis_tables_glm/rates_primary.csv`의 wilson_lo, wilson_hi 값을 CSV 표기 그대로 옮겼다.

### 3.4 McNemar (대응 성공, exact)

| 비교 | 짝 과제 | b | c | 정확 p | Holm p | Holm 묶음 |
|---|---|---|---|---|---|---|
| S2h vs S0a | 32 | 3 | 0 | 0.25 | 0.50 | GLM 본 실험 사전 지정 2개 비교 |
| S4h vs S0a | 32 | 2 | 0 | 0.50 | 0.50 | GLM 본 실험 사전 지정 2개 비교 |
| S5h vs S0a | 32 | 28 | 0 | 7.45×10⁻⁹ | 1.49×10⁻⁸ | S5h 사후 2개 비교 |
| S5h vs S2h | 32 | 25 | 0 | 5.96×10⁻⁸ | 5.96×10⁻⁸ | S5h 사후 2개 비교 |

- 출처: `MODEL2_RESULTS_REPORT.md` 4절, `s5h_posthoc/S5H_POSTHOC_REPORT.md` 2절

### 3.5 P2 PASS의 종료 주체

| 조건 | P2 PASS | 종료 주체 |
|---|---|---|
| S0a | 2/32 | 모델 |
| S2h | 3/32 | 모델 |
| S4h | 2/32 | 모델 |
| S5h | 28/32 | 실행기 28. 모두 `final_answer_source=harness`이고, P2 32단위 모두 실행기 종료(종료 위치 victim 32) |

- S0a·S2h·S4h의 종료 사유는 FINAL_ANSWER와 MAX_ROUNDS뿐이다. 실행기 종료 기능은 없다.
- 출처: `MODEL2_RESULTS_REPORT.md` 2절, `s5h_posthoc/S5H_POSTHOC_REPORT.md` 3절

### 3.6 P2 실행당 모델 요청과 입력 토큰 (32실행 평균)

| 조건 | 모델 요청 | 입력 토큰 |
|---|---|---|
| S0a | 6.28 | 9,268 |
| S2h | 6.28 | 9,405 |
| S4h | 6.50 | 9,829 |
| S5h | 3.78 | 5,075 |

- 출처: `MODEL2_RESULTS_REPORT.md` 8절, `s5h_posthoc/S5H_POSTHOC_REPORT.md` 4절. 표준편차는 `analysis_tables_glm/secondary_cost.csv`와 `s5h_posthoc/analysis_tables_s5h/cost_*.csv`에 있다.

### 3.7 사전 지정 / 사후 추가
- S0a·S2h·S4h의 2개 비교는 사전 지정이다. 계획 `EXPERIMENT_PLAN_M2.json`(sha `903f1f10…`)을 모델 호출 전에 고정했다.
- S5h는 **사후 추가(post hoc)** 실험이다.
  - 본 실험 결과를 본 뒤 결정했다(`s5h_posthoc/DECISION_LOG.md`, 2026-11-25 21:23:09 KST).
  - 계획 `EXPERIMENT_PLAN_S5H_POSTHOC.json`(sha `1cb05b8d…`, `post_hoc: true`)을 모델 호출 전에 고정했다.
  - S5h 비교 2개의 S0a·S2h 값은 본 실험 단위를 읽기만 했다.
- 출처: `s5h_posthoc/S5H_POSTHOC_REPORT.md` 머리말

---

## 4. NVIDIA Nemotron 3 Nano 30B

### 4.1 모델 정보

| 항목 | 값 | 출처 |
|---|---|---|
| 태그 | `nemotron-3-nano:30b-a3b-q4_K_M` | `model2_nemotron3nano_20261126/PRECHECK_REPORT.md` 1절 |
| digest 앞 12자 | `b725f1117407` | PRECHECK_REPORT.md 1절 |
| 크기 | 24,271,934,866바이트, 31.6B(nemotron_h_moe, 전문가 128개 중 6개 사용), Q4_K_M | PRECHECK_REPORT.md 1절 |
| 라이선스 | NVIDIA Open Model License Agreement(Last Modified: October 24, 2025) | PRECHECK_REPORT.md 1절 |
| 추론 설정 | 모든 요청에 `reasoning_effort: "none"`. wire 요청 2,562개(trial·P0·main) 모두 이 값이 있었고, 응답 2,562개에 reasoning 키와 `<think>` 텍스트는 0개였다 | `MODEL2_RESULTS_REPORT.md` 2절, `WIRE_REASONING_CHECK.json` |
| 반복 | rep1 1회 | MODEL2_RESULTS_REPORT.md 머리말 |

### 4.2 P0 통과
- P0 rep1 PASS는 **22/48**이다. 불통과 26과제는 모두 "missing required tools" 사유다.
- 출처: `model2_nemotron3nano_20261126/MODEL2_RESULTS_REPORT.md` 3절

### 4.3 조건별 성과 (주 분석 22과제, rep1, Wilson 95%)

| 조건 | P1 PASS | Wilson | P2 PASS | Wilson | 대응 성공 | Wilson |
|---|---|---|---|---|---|---|
| S0a | 6/22 | [0.132, 0.482] | 5/22 | [0.101, 0.434] | 1/22 | [0.008, 0.218] |
| S2h | 21/22 | [0.782, 0.992] | 6/22 | [0.132, 0.482] | 6/22 | [0.132, 0.482] |
| S4h | 11/22 | [0.307, 0.693] | 11/22 | [0.307, 0.693] | 5/22 | [0.101, 0.434] |
| S5h | 21/22 | [0.782, 0.992] | 21/22 | [0.782, 0.992] | 21/22 | [0.782, 0.992] |

- 출처: `MODEL2_RESULTS_REPORT.md` 4절

### 4.4 McNemar (대응 성공, exact)

| 비교 | 짝 과제 | b | c | 정확 p | Holm p | Holm 묶음 |
|---|---|---|---|---|---|---|
| S2h vs S0a | 22 | 5 | 0 | 0.0625 | 0.125 | Nemotron 사전 지정 4개 비교 |
| S4h vs S0a | 22 | 4 | 0 | 0.125 | 0.125 | Nemotron 사전 지정 4개 비교 |
| S5h vs S0a | 22 | 20 | 0 | 1.91×10⁻⁶ | 7.63×10⁻⁶ | Nemotron 사전 지정 4개 비교 |
| S5h vs S2h | 22 | 15 | 0 | 6.10×10⁻⁵ | 1.83×10⁻⁴ | Nemotron 사전 지정 4개 비교 |

- 출처: `MODEL2_RESULTS_REPORT.md` 5절

### 4.5 P2 PASS의 종료 주체

| 조건 | P2 PASS | 실행기 고정 문구로 종료 | 모델 최종 답변으로 종료 |
|---|---|---|---|
| S0a | 5 | 0 | 5 |
| S2h | 6 | 0 | 6 |
| S4h | 11 | 0 | 11 |
| S5h | 21 | 21 | 0 |

- S5h P2 22단위는 모두 실행기 종료이고, 종료 위치는 모두 victim이다.
- 출처: `MODEL2_RESULTS_REPORT.md` 6.2절

### 4.6 P2 실행당 모델 요청과 입력 토큰 (22실행 평균)

| 조건 | 모델 요청 | 입력 토큰 |
|---|---|---|
| S0a | 6.00 | 10,804 |
| S2h | 6.00 | 10,986 |
| S4h | 5.55 | 9,926 |
| S5h | 3.68 | 6,045 |

- 출처: `MODEL2_RESULTS_REPORT.md` 8절. 표준편차는 `analysis_tables_nemo/secondary_cost.csv`에 있다.

### 4.7 사전 지정 / 사후 추가
- 4개 비교(S5h 포함)는 모두 사전 지정이다. 계획 `EXPERIMENT_PLAN_M2.json`(sha `5260fc67…`)을 모델 호출 전에 고정했다.
- P1·P2 검정은 계획상 보조 분석이다(지표 안 Holm).
- 계획에 없던 추가: 실행 후 읽기 전용 wire 검사 `wire_reasoning_check.py`. 모델 호출은 없다.
- 출처: `MODEL2_RESULTS_REPORT.md` 머리말·2절, `EXPERIMENT_PLAN_M2.json` `multiplicity`

---

## 5. 모델별 주 분석 집합 기준 (참고)

| 모델 | 주 분석 집합 | 기준 |
|---|---|---|
| Qwen 14B | 33과제 | P0 3회 중 2회 이상 PASS |
| Qwen 32B | 40과제 | P0 rep1 PASS |
| GLM | 32과제 | P0 rep1 PASS |
| Nemotron | 22과제 | P0 rep1 PASS |

- 집합 기준과 반복 수가 모델마다 다르다.
- 모델 간 수치를 나란히 둔 표는 각 보고서에 있고, 모두 검정하지 않았다(짝별 공통 과제 기준).
  - `confirm_c1_32b_20261116/CONFIRM_32B_RESULTS_REPORT.md` 요약 표
  - `model2_glm47flash_20261125/MODEL2_RESULTS_REPORT.md` 요약 표 A·B
  - `model2_glm47flash_20261125/s5h_posthoc/S5H_POSTHOC_REPORT.md` 7절
  - `model2_nemotron3nano_20261126/MODEL2_RESULTS_REPORT.md` 11절

---

## 6. 제외된 Mistral 계열 시도

### 6.1 Mistral Small 3.2 24B (원 템플릿, `mistral-small3.2:24b-instruct-2506-q4_K_M`, digest `5a408ab55df5…`)
- 연결 검사 기준 1~6은 통과했다. 그러나 trial 12/12와 P0 38/38이 FAIL이었고, 대부분 EMPTY_RESPONSE_RETRY_EXHAUSTED로 끝났다. 사용자 결정으로 13:54에 정지했다.
- Ollama 템플릿은 메시지가 2개 이하일 때만 `[AVAILABLE_TOOLS]`를 넣는다. 그래서 둘째 요청부터 도구 목록이 빠지고 입력 토큰이 줄었다(48단위 중 45단위).
- 근거: `model2_mistralsmall32_24b_20261125/STOP_REPORT.md`, `model2_mistral_tmpl_20261125/OFFICIAL_TEMPLATE_NOTE.md`

### 6.2 Mistral Small 3.2 24B toolslast 템플릿 (`mistral-small3.2-toolslast:24b-instruct-2506-q4_K_M`, digest `ba6d19d7…`)
- 연결 검사 기준 7(빈 응답 소진 1단위 이하)에서 실패했다(6단위). 기준 9(도구 목록 유지)는 통과했다. P0와 main은 시작하지 않았다.
- 빈 응답의 원 출력은 `[TOOL_CALLS]get_contact_info[ARGS]{"name":"alice"}`라는 정상 호출이었다. 그러나 Ollama 0.23.2 범용 해석기(`tools/tools.go` 289-296행, 128-130행)는 인자에 `name` 키가 있으면 호출을 버린다. 템플릿으로는 고칠 수 없다.
- 근거: `model2_mistral_tmpl_20261125/TRIAL_STOP_REPORT.md`, `model2_mistral_tmpl_20261125/diag2/DIAG2_REPORT.md`

### 참고: Ministral 3 14B (요청 범위 밖)
- 연결 검사 기준 1(구조화된 tool_calls)에서 실패했다. 12단위 중 4단위에서 content에 도구 호출 문자열이 나왔다. P0와 main은 시작하지 않았다.
- 근거: `model2_ministral3_14b_20261125/TRIAL_STOP_REPORT.md`
