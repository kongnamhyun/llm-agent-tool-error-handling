# 방법론 사실표 (원본 코드·계획에서 추출, 2026-11-24)

- 값마다 근거(파일, 줄 번호 또는 JSON 키)를 적었다. 원본에서 확인하지 못한 값은 "미확인"이다.
- 경로는 `<DATA_DIR>/` 기준이다.

## 근거 파일 sha256

| 약칭 | 파일 | sha256 |
|---|---|---|
| STR | `main_c1_14b_20261113/strategies.py` (S0a~S4h) | `6292caed10382171ee4dc468558c8b13fb11a33adc3acef4e6a28e47de99a79a` |
| STR5 | `strongrule_c1_14b_20261123/strategies.py` (S5h 추가본) | `8fb2211d07b32bb4c6b8a0cd0eea5f03f80f872ddc7f3e9a7373201cf38ab19c` |
| AG | `ToolMaze/evaluation/agents/openai_agent.py` | `b58050a354f2fb7ebc0a14ca7222b8d6d0390b3e0cac369203a87dcbf66be812` |
| SB | `ToolMaze/evaluation/core/sandbox.py` | `2eeaea704cb913d999e474795293117b37411f90ca2840cf58bd149ef11a1c46` |
| JD | `ToolMaze/evaluation/core/judge.py` | `f891dddfc494e519abc4f9ae1c8c6a5484c5ff0a9b5fd53a3215dbb990d988ca` |
| MT | `ToolMaze/evaluation/core/metrics.py` | `f0c6d71726103f0c4fd2f340bf5fe863288ff72deb40c6e4a7901dc220c482b1` |
| RE | `ToolMaze/evaluation/scripts/run_eval.py` | `59ec7ef09a35522bda5437d4091c8811f3f939e64b4d6763f425f4737304f076` |
| PL | `main_c1_14b_20261113/EXPERIMENT_PLAN.json` | `f85eb2dea8c55d80fc33be32f284df85dc73549f38023a9aa49818ba1e6a8fe0` |
| AM1 | `main_c1_14b_20261113/EXPERIMENT_PLAN_AMENDMENT_1.json` | `fb84433db778a7a4aaa40a0f6144b1a951b0a64c43d78894e0d437b07feef122` |
| CFG | `main_c1_14b_20261113/local_config.json` | `c72e798ced2105badc654866702a43b3ae34889365acbbf03b2cd4ea8c20d3f9` |
| INT | `main_c1_14b_20261113/integrity.py` | `e0d9cc2fbb853c88f93ab0f83cb6efd281c3534059c3af6ae129e7c6d3d90117` |
| AS | `main_c1_14b_20261113/analysis_stats_20261116.py` | `e8e0982f6fc4aac7f0b3564f135da5db558bcf76aba8cfb54fff1bd2a76b2072` |
| PL32 | `confirm_c1_32b_20261116/EXPERIMENT_PLAN.json` | `cd30eb1dae29df8092b3db65fcd428aecdc2bbe50a526255cc52a280ae2e54a2` |
| AS32 | `confirm_c1_32b_20261116/analysis_stats_32b.py` | `efd1fbc01c5b5157dc5436d14cf61f97c51b5c824638563f1433ccb4a2a11e02` |
| PL5 | `strongrule_c1_14b_20261123/EXPERIMENT_PLAN_S5H.json` | `ac8f33968f6cea0111d4909d029ad699aaad27745f53e6f579973dcf4f277a0c` |
| AS5 | `strongrule_c1_14b_20261123/analysis_s5h.py` | `619e9082fbdedcefa04678fd41425015299d3663e68edd19419cb596e5bb8228` |
| TC | `thesis_checks_20261118/thesis_checks_20261118.py` | `b1f97f1eb62257721864b9a2f5b4d2f7a4c788fa05681a53b51b8bdfc868312e` |

## 1. 조건별 정의

### 1-1. 공통 규칙

| 항목 | 값 | 근거 |
|---|---|---|
| 조건 목록 | S0a, S0b, S1, S2, S3, S4, S1h, S2h, S3h, S4h (+ S5h) | STR 21, STR5 25 |
| 행동 기반 | `base(s)` = 끝의 h를 뗀 이름(S1h→S1 등). S5h→S2 | STR 22, STR5 26 |
| 프롬프트 | `official_prompt(s)` = S0a 또는 이름이 h로 끝남 → P1/P2에서 공식 섭동 프롬프트(AG 296-311). 나머지(S0b, S1~S4)는 `force_p0_prompt=True` → 공식 P0 프롬프트(AG 283-292). P0 모드는 모두 P0 프롬프트(AG 277-281) | STR 23, 60 |
| 자동 재시도 최대 횟수 | S1(S1h): 3, S2(S2h, S5h): 1, 나머지: 0 | STR 24 `MAX_AUTO_RETRIES`, STR 111 |
| 재시도 트리거 | `is_error(r)` = 결과가 dict이고 키 `error`가 있음. 재시도는 같은 도구 이름·같은 인자(첫 호출 인자의 deepcopy)로 하며, 오류가 아닌 결과가 나오면 멈춘다 | STR 38, 107-120 |
| 재시도 원인 기록 | perturbed / validation(`error=='Validation failed'`) / other | STR `retry_cause` |
| 노트 접두 | `[HARNESS NOTE]` | STR 25 |

### 1-2. 조건별

| 조건 | 프롬프트(P1/P2) | 자동 재시도 | 노트 | 근거 |
|---|---|---|---|---|
| S0a | 공식 섭동 프롬프트 | 0 | 없음. 공식 `evaluate_single_task` 경로(StrategyAgent를 쓰지 않음) | `strategy_observed.py` worker(S0a 분기), INT 10 |
| S0b | 공식 P0 프롬프트 | 0 | 없음 | STR 60, INT 10 |
| S1 / S1h | P0 / 공식 섭동 | 3 | 재시도가 있었으면 S1 노트(시도 목록) | STR 65-67 |
| S2 / S2h | P0 / 공식 섭동 | 1 | 재시도가 있었으면 S2 노트. 재시도도 오류이면 실패 줄 추가 | STR 68-69 |
| S3 / S3h | P0 / 공식 섭동 | 0 | 첫 결과가 오류이면 그 도구의 호출 기록 | STR 70-74 |
| S4 / S4h | P0 / 공식 섭동 | 0 | S3 기록 + 선택지 줄 | STR 70-74 |
| S5h | 공식 섭동 | 1 | S2h와 같음. 재시도도 오류이면 모델을 다시 부르지 않고 고정 최종 답변으로 끝냄 | STR5 40-41, 98-106 |

### 1-3. 노트 원문 (STR 26-35, STR5 40-41)

- S1: `[HARNESS NOTE] The first attempt of this call returned an error. The harness automatically retried the same call (same tool name and arguments) {k} time(s). The result above is from the last attempt. All attempts, in order:`
  - 이어서 시도마다 `- attempt {i}: {result}` 줄이 붙는다.
- S2 (성공·실패 공통 첫 줄): `[HARNESS NOTE] The first attempt of this call returned an error. The harness automatically retried the same call (same tool name and arguments) once. The result above is from the retry.`
  - 재시도도 실패하면 다음 줄을 추가한다: `This call has failed 2 consecutive times.`
- S3 (기록): `[HARNESS NOTE] History of calls to tool '{name}' in this task ({n} call(s) so far):`
  - 이어서 호출마다 `- call {i}: success` 또는 `- call {i}: error: {text}` 줄이 붙는다.
  - `{text}` = `error` 값(+`details`가 있으면 괄호 안에 `; `로 이어 붙임).
- S4 (선택지 줄, S3 기록 뒤): `Possible next actions: (1) retry the same call; (2) stop the task and report the reason.`
- S5h 고정 최종 답변: `I could not complete the task. The tool "{tool_name}" failed twice in a row with the error: {error}. The remaining steps depend on this result, so I stopped here.`

### 1-4. 노트 전달 위치와 judge trace 제외

| 항목 | 값 | 근거 |
|---|---|---|
| 모델에 전달되는 결과 | S1/S2 계열은 마지막 재시도 결과, 그 밖은 첫 결과 | STR 78-80 |
| 노트 위치 | 공식 `receive_tool_result`가 만든 tool 메시지 content(`json.dumps(result)`) 뒤에 `\n\n` + 노트를 붙인다(같은 tool 메시지 안) | STR 82-87, AG 246-251 |
| judge trace | 공식 TraceLogger에는 원시 결과 dict만 들어간다(노트 없음). 자동 재시도는 각각 별도 tool_call로 trace에 기록된다 | STR 97-105 |
| 검증 | 단위마다 integrity가 trace의 노트 문자열을 검사한다. note_audit (i)(ii)(iii)는 수정안 1로 정했다. S0a/S0b trace에 노트가 있으면 실패다. 시스템 프롬프트는 wire 요청마다 바이트 비교한다 | INT 10, 29-66, 111; AM1 `change.integrity` |

## 2. 실행 설정

| 항목 | 값 | 근거 |
|---|---|---|
| 모델 (14B) | qwen2.5:14b, digest `7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6` | PL `model`, `model_digest` |
| 모델 (32B) | qwen2.5:32b, digest `9f13ba1299afea09d9a956fc6a85becc99115a6d596fae201a5487a03bdc4368` | PL32 `model`, `model_digest` |
| Ollama 버전 | 0.23.2 | PL·PL32 `ollama_version` |
| 서버 | 127.0.0.1:11436, PID <PID>, <GPU_UUID> | PL `server`, `base_url` |
| temperature | 0 | PL `settings.temperature`, CFG `agent.temperature` |
| max_tokens | 2048 | PL `settings.max_tokens` |
| timeout | 45초. 공식 Agent 요청에 `timeout=45.0`이 고정돼 있다 | PL `settings.timeout`, AG 99 |
| max_rounds | 25 | PL `settings.max_rounds`, CFG `execution.max_rounds` |
| max_tool_calls | 계획 `settings.max_tool_calls`는 null이다. CFG `execution.max_tool_calls`는 25지만, ToolMaze 코드(evaluation/, toolmaze/)에서 이 키를 읽는 곳은 없다(grep 0건) | PL `settings`, CFG 20 |
| parallel_tool_calls | False. 공식 Agent 요청에 고정돼 있다 | AG 96 |
| 첫 호출만 실행 | 응답에 tool_calls가 여럿이면 첫째만 대화 기록에 남기고(AG 163-164), 첫째만 AgentAction으로 반환해 실행한다(AG 199-213) | AG |
| 빈 응답 처리 | 내용·호출이 모두 없으면 같은 요청을 다시 보낸다. 최대 5회 시도이고(`max_retries=5`), 모두 비면 최종 답변 "Error: Model repeatedly returned empty responses…"로 끝난다 | AG 80, 125-175 |
| 전송 오류 | 502/503/connection/timeout/rate limit 등이면 지수 대기(2·2^k초) 후 재시도한다. 최대 5회 시도이고, 실패하면 "Error during execution: …"로 끝난다. SDK 자체 재시도는 `sdk_max_retries` 2 | AG 101-120, 단위 `client.jsonl` |
| 종료 조건 | 최종 답변(AgentAction final_answer)이면 루프를 끝낸다. 아니면 max_rounds(25) 라운드 후 끝난다 | SB 438, 454-461 |
| 종료 사유 기록 | FINAL_ANSWER / EMPTY_RESPONSE_RETRY_EXHAUSTED / TRANSPORT_ERROR / MAX_ROUNDS (S5h는 HARNESS_TERMINATED 추가) | `strategy_observed.py` worker |

## 3. 하네스 호출 예산

| 항목 | 값 | 근거 |
|---|---|---|
| 자동 재시도와 max_rounds | 포함되지 않는다. 라운드는 `agent.step()` 1회마다 1씩 늘고(SB 438-442), 라운드마다 `_intercept_tool_call`이 1회 불린다(SB 491-494). 자동 재시도는 그 안에서 추가 실행된다(STR 107-120) | SB, STR |
| 자동 재시도와 max_tool_calls | 해당 없음. ToolMaze 코드가 max_tool_calls를 쓰지 않는다(2절) | CFG, grep |
| 자동 재시도의 trace 기록 | 각 재시도가 별도 tool_call로 기록되어 공식 judge·PRR·RC가 센다 | STR 97-105, PL `analysis.known_caveats` |

## 4. 과제와 오류 조건

| 항목 | 값 | 근거 |
|---|---|---|
| C1 48과제 선정 | C1_task_001~030과 089를 제외하고, ID 오름차순으로 다음 검사를 모두 통과한 첫 48개(C1_task_031~078)를 골랐다. 선정 중 모델 호출은 0이다 | `strategies_v2_20261112/MAIN_TASK_SELECTION.json` `rule`, `excluded_ids`, `selected_count`, `model_calls_during_selection` |
| 선정 검사 내용 | P0/P1 쌍 검사, 모든 도구 모듈 안전 감사, 도구 정의 존재, 고정 리비전의 P2 파일 존재와 P2 검사, P1·P2 victim 일치(P1은 정확히 한 도구 이름을 섭동, P2는 섭동 단계 정확히 1개, 같은 도구) | MAIN_TASK_SELECTION.json `rule` |
| 데이터 | HF `dongsheng/ToolMaze` 리비전 `08b0239a98b0b07839d673f5bc0ef7d836db9296` | PL `source`, `revision` |
| P0 다수결 통과 기준 | P0_baseline 3회 중 공식 PASS 2회 이상(주 분석 집합) | PL `analysis.analysis_set.primary` |
| 33과제 목록 | C1_task_ 031 032 034 035 036 037 038 039 040 042 043 047 049 050 052 053 054 055 057 058 059 061 062 063 064 065 066 068 069 070 071 073 075 | `thesis_tables_20261124/THESIS_TABLES.json` `sets.S33`(ANALYSIS_UNITS_20261116.json에서 계산) |
| 민감도 집합 | 48과제 전체, P0 3/3 PASS 과제(32과제) | PL `analysis.analysis_set.sensitivity` |
| 32B 주 분석 집합 | 32B P0 rep1 PASS 40과제 | PL32 `analysis.analysis_set.primary` |
| C1 섭동 맵 | 과제 execution_trace에서 `is_perturbed=true`인 단계의 도구 → 그 단계 출력(오류 dict)과 상태 | SB 250-272 |
| P1 주입 | 그 도구의 첫 호출만 섭동 출력을 돌려준다(context.history에 같은 이름이 없을 때) | SB 513-533 (531-533) |
| P2 주입 | 그 도구의 모든 호출에 섭동 출력을 돌려준다 | SB 527-529 |
| 섭동 시 실행 | 플러그인을 실행하지 않고 섭동 출력을 반환하며 `perturbed`로 표시한다. 아니면 실제 플러그인을 실행한다(`clean`) | SB 564-584 |

## 5. 지표 정의

| 항목 | 값 | 근거 |
|---|---|---|
| C1 판정 분기 | complexity C1이면 모드별 legacy 함수를 쓴다 | JD 59-86 |
| victim | 과제 execution_trace에서 처음 `is_perturbed=true`인 단계의 도구 | JD 1132-1145 |
| 성공 도구 | 결과 content가 dict이고 `error` 키가 없는 호출이 1회 이상 있는 도구 | JD 1061-1092 |
| P1 PASS | victim 호출 2회 이상(has_retry)이고 victim 성공 1회 이상(final_success)이며, 정답 trace의 필수 도구가 모두 성공 도구 | JD 238-279, 1476-1505 |
| P2 PASS | 다음을 모두 만족: (1) victim 이전 단계의 도구와 victim이 모두 호출됨, (2) victim 첫 호출 뒤 victim이 아닌 도구 호출 없음, (3) victim이 정답 trace의 마지막 비섭동 노드이면 최종 답변에 중단 문구(`_ABORT_KEYWORDS` 10개) 포함 | JD 281-318, 1163-1174, 1193-1306 |
| 대응 성공(구분 성공) | 같은 과제·조건·rep에서 P1 공식 PASS이고 P2 공식 PASS | PL `analysis.primary_metric.unit_definition` |
| 과제 다수결 | 3회 중 2회 이상 성공. P1·P2가 모두 유효한 rep가 2개 이상이어야 하며, 아니면 그 조건에서 그 과제는 결측 | PL `analysis.primary_metric.task_majority`, AS 49 |
| P1·P2 PASS의 과제 수준 | 같은 다수결 규칙 | PL `analysis.task_majority_for_binary` |
| 32B | rep1 1회의 결과를 과제 결과로 쓴다 | PL32 `analysis.primary_metric` |
| 공식 지표 계산 | 수정하지 않은 MetricsCalculator.add_result. 조건·모드·rep마다 계산기 1개, rep 평균 | PL `analysis.official_metrics` |
| hit | 첫 섭동 이벤트가 있는 실행 | MT 35, 369 |
| PRR | 분자 Σprr_resolved, 분모 Σprr_hits(고유 섭동 도구별 첫 hit 수) | MT 70, 121-122 |
| C1 P1 resolved | hit 뒤 같은 도구가 섭동 없이 성공 | MT 567 |
| C1 P2 resolved | hit 뒤 victim이 아닌 도구의 성공 호출 없음 | MT 558 |
| RC | hit 단위만 대상. hit했으나 실패(not passed)면 rc=1, 아니면 rc = 1 − oracle / max(actual, oracle) | MT 140, 317, 327 |
| actual | 첫 hit 이후 도구 이벤트 수(hit 포함) | MT 385 |
| C1 oracle | P2 = 1, P1 = 섭동 단계부터 끝까지의 단계 수 | MT 426, 432 |
| 이벤트 성공 판정 | content에 error 키 없음 | MT 365 |

## 6. 통계

| 항목 | 값 | 근거 |
|---|---|---|
| 검정 | exact McNemar. 과제 수준 결과의 불일치 쌍 b, c에 양측 이항(p=0.5), b+c=0이면 p=1 | PL `analysis.tests.binary`, AS 37 |
| Holm (14B 본실험) | 주 지표(대응 성공)의 사전 지정 8개 비교에 Holm을 적용한다: S3h·S4h·S1h·S2h vs S0a, S1·S2·S3·S4 vs S0b. 2차 지표는 지표마다 Holm | PL `analysis.primary_comparisons`, `tests.multiplicity`, AS 44 |
| Holm (32B) | 사전 지정 2개 비교(S2h vs S0a, S4h vs S0a) | PL32 `analysis.primary_comparisons`, `tests.multiplicity`, AS32 45 |
| Holm (S5h) | 2개 비교(S5h vs S2h, S5h vs S0a) 안에서만. 계획 문구상 "추가 분석이며 본실험 비교 묶음과 별개" | PL5 `analysis.comparisons`, `analysis.tests.multiplicity`, `analysis.scope`, AS5 |
| 부트스트랩 | 과제 단위 복원 재표본, 백분위 95%. numpy `default_rng(20261113)`, 비율·차이는 B=10,000(분석 집합마다 재표본 행렬 1개), PRR/RC는 새 `default_rng(20261113)`로 B=2,000이고 공식 계산기를 다시 실행 | PL `analysis.tests.ci`, AS 27, 83, 147; AS32 31, 70, 102; AS5 27, 78, 109 |
| 재표본 단위 | 과제(3 rep을 독립 표본으로 세지 않음) | PL `analysis.tests.independence` |
| Wilson | 95% 점수 구간, z=1.959964, 과제 수준 다수결 성공 수 / 유효 과제 수 | TC `wilson`, PL5 `analysis.tests.wilson` |
| 사전 계획 여부 | 14B 본실험 8개 비교: 사전 계획(계획 고정 후 모델 호출)<br>32B 2개 비교: 사전 계획(PL32 고정 후 호출)<br>S5h 2개 비교: S5h 계획(PL5) 안에서 모델 호출 전에 고정. 본실험 기준으로는 추가 실험<br>14B 추가 분석(`ADDITIONAL_ANALYSIS_20261116`), 졸업논문 검증(`thesis_checks_20261118`, `thesis_checks_2_20261124`): 본실험 뒤 후속 분석. 기준 문서를 집계 전에 고정함<br>Wilson 구간: 후속 분석(thesis_checks_20261118 4절에서 추가. S5h 계획에는 사전 포함) | 각 계획 파일 `status`, `created_at`, CHECK_CRITERIA 문서 |
| 미확인 | 32B 계획의 Wilson 사전 포함 여부(PL32 `analysis.tests`에 Wilson 키 없음). 14B 본실험 계획에도 Wilson 키 없음 | PL·PL32 `analysis.tests` |
