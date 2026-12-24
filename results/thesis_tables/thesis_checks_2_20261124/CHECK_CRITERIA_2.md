# 오프라인 검증 2: 판정 기준 (실행 전 고정)

작성: 2026-11-24. 이 문서는 분류·집계 스크립트를 실행하기 전에 작성했고, sha256을 `CHECK_CRITERIA_2.sha256`에 기록한다. 실행 중에는 고치지 않는다.
문서에 없는 경우가 생기면 보고서의 "기준 적용 중 정한 사항" 절에 따로 적는다. 애매한 단위는 "판단 어려움"으로 따로 센다.
모델 호출·네트워크·ToolMaze 수정·기존 결과 수정은 없다. 쓰기는 이 폴더(`thesis_checks_2_20261124`)에만 한다.

## 0. 공통

- **원본(읽기 전용).**
  - 14B 본실험 `main_c1_14b_20261113`: 10조건, 유효 = outcome OK 또는 echo 표시.
  - S5h `strongrule_c1_14b_20261123`: 본 실행(main phase)만, 유효 = outcome OK. 시험(trial) 4단위는 쓰지 않는다.
  - 32B `confirm_c1_32b_20261116`: S0a/S2h/S4h rep1, 유효 = outcome OK.
  - 단위 파일: `RUN.json`, `CALL_LEDGER.json`, `executed.jsonl`, `responses.jsonl`, `requests.jsonl`, `wire_requests.jsonl`, `SERVER_BEFORE.json`, 공식 평가 JSON.
  - 분석 파일: `ANALYSIS_UNITS_20261116.json`, `ANALYSIS_UNITS_S5H.json`, `ANALYSIS_UNITS_32B.json`, `S5H_RESULTS.json`.
- **과제 집합.**
  - 14B(S5h 포함) 주 분석: 33과제(14B P0 3회 중 2회 이상 PASS).
  - 32B 주 분석: 40과제(32B P0 rep1 PASS). 비교용으로 33과제도 함께 낸다.
  - 민감도: 48과제.
- **victim.** P1은 `P1_victims[0].tool`, P2는 `P2_victim.tool`이다(기존 검증과 같음).
- **오류 판정.** `strategies.is_error`(14B 고정 사본)를 쓴다.
- **섭동 실행.** `executed.jsonl`에서 `perturbation_status == "perturbed"`인 실행이다.
- **필수 도구.** 계획 과제 항목의 `required_tools`다.
- **victim 이전 필수 도구.** P0 정답 trace(계획에 해시로 고정된 과제 JSON)에서 첫 등장 위치가 victim 단계보다 앞선 필수 도구다.
- **의존 도구 집합 D.** 기존 검증(CHECK_CRITERIA.md)의 DEP_RULE 전이 집합을 그대로 쓴다.

## A. S2h(11/13) 대 S5h(11/23) P1 응답 차이 쌍 분류

- **대상.**
  - 기존 S5h 분석(`S5H_RESULTS.json` p1_path)에서 "비결정성(같은 입력에서 다른 응답)"으로 분류된 쌍이다.
  - 주 분석 33과제는 88쌍으로 보고됐다. 48과제 결과도 민감도로 낸다.
- **응답 정규화.** 응답 = (content 문자열, tool_calls 목록[(이름, JSON 파싱 인자)]). 기존 분석과 같다.
- **첫 차이 응답 k.** 두 단위의 응답 목록에서 처음 달라지는 번호(기존 값 `first_diff_response`)다.
- **첫 차이 응답 자체의 유형**(k번째 응답 두 개만 비교한다. 위에서부터 먼저 해당하는 것):
  - `호출 유무 다름`: 한쪽만 tool_calls가 있다(최종 답변 대 호출).
  - `실행 호출 다름`: 양쪽 다 호출이 있고 첫째 호출(공식 에이전트가 실행하는 것)의 이름이나 인자가 다르다.
  - `폐기 호출만 다름`: 첫째 호출은 같고, 둘째 이후 호출(실행되지 않고 버려짐)의 목록이 다르다. content는 같거나 다를 수 있다.
  - `텍스트만 다름`: 호출 목록이 같고 content만 다르다.
- **쌍 수준 차이 플래그**(단위 전체를 비교한다):
  - L1 텍스트: 응답 content 목록이 다르다.
  - L2 폐기 호출: 각 응답의 둘째 이후 호출 목록이 다르다.
  - L3 실행: `executed.jsonl`의 (이름, 인자, 결과) 목록이 다르다. 하네스 자동 재시도를 포함한다.
  - L4 주입 오류 노출: 섭동 실행이 1개 이상 있는지(예/아니오)가 다르다. 섭동 실행 수도 보조로 적는다.
  - L5 최종 판정: 공식 PASS/FAIL이 다르다.
- **가장 깊은 수준.**
  - 참인 플래그 중 가장 큰 번호를 쌍의 분류로 쓴다(5 > 4 > 3 > 2 > 1).
  - 플래그가 모두 거짓인데 응답이 다르면 `판단 어려움`이다(응답 수만 다른 경우 등).
  - 플래그 조합도 표로 낸다.
- **두 실행 사이 같음 확인 표.** 각 항목을 `같음 확인`, `다름`, `확인 못함(기록 없음)` 중 하나로 적는다. 원인은 추정하지 않는다.
  1. 모델 digest: 계획 `model_digest`, 단위 `RUN.json` `model_digest`, `SERVER_BEFORE.json` ps의 digest.
  2. Ollama 버전: 계획 `ollama_version`, `ENVIRONMENT_CHECK.json` version, 단위 `SERVER_BEFORE.json` version.
  3. 서버 환경 변수: `ENVIRONMENT_CHECK.json`의 `selected_nonsecret_context_settings`(기록된 3개)만 비교한다. 기록되지 않은 변수는 `확인 못함`이다.
  4. GPU: `ENVIRONMENT_CHECK.json` `gpu_before`(nvidia-smi 출력)에서 GPU 이름·UUID·드라이버 버전 문자열을 비교한다. 서버 PID는 계획 `server.pid`와 `ENVIRONMENT_CHECK.json` `server_pid`로 비교한다.
  5. 요청 파라미터: 대상 쌍의 모든 `requests.jsonl` 요청에서 messages를 뺀 SDK 인자(model, tools, parallel_tool_calls, temperature, max_tokens, timeout)를 비교한다. 계획 `settings`도 비교한다.
  6. 프롬프트 바이트: 대상 쌍마다 첫 요청(request 1)의 `wire_requests.jsonl` `body_sha256`이 같은지 본다. 시스템 프롬프트, 사용자 입력, 도구 정의가 들어 있다. 보조로, 첫 차이 응답 직전 요청(k+1)의 SDK 입력이 정규화 후 같은지도 본다(tool_call id는 등장 순서 번호로 바꾼다).
  7. 패키지 버전: 계획 `package_versions` 전체를 비교한다.
  - 그 밖에 기록되지 않은 항목(Ollama 내부 런타임 상태, CUDA 커널, 서버 시작 후 경과, 같은 GPU의 다른 프로세스 등)은 `확인 못함`으로 표에 적는다.

## B. S5h P1 실행기 종료 2단위와 같은 S2h 단위

- **대상.** S5h P1 `C1_task_056` rep1, `C1_task_057` rep3과 같은 과제·rep의 S2h P1 단위.
- **보고 항목**(사실만):
  - victim의 모든 실행: 순서, 출처(모델 제안/하네스 재시도), 인자, 결과, 섭동 여부.
  - 섭동 오류 뒤 하네스 재시도 결과가 S5h와 S2h에서 같은 오류인지(오류 문구 문자열 비교).
  - 그 뒤 모델이 victim을 다시 호출했는지와 인자가 바뀌었는지(앞 실행 인자와 JSON 비교).
  - 종료 사유와 공식 판정, 공식 실패 사유.

## C. 실패 위치 분해

- **대상.** 공식 FAIL인 유효 P1·P2 단위.
  - 14B 11조건: S0a, S1h, S2h, S3h, S4h, S0b, S1, S2, S3, S4, S5h.
  - 32B 3조건: S0a, S2h, S4h.
- **용어.**
  - fe: victim의 첫 섭동 실행. 없으면 victim의 첫 오류 실행이다.
  - 재시도: fe 뒤 victim의 실행(하네스 재시도·모델 재호출 모두)이다.

### P1 분류 (위에서부터 먼저 해당하는 것. 가장 이른 실패 지점을 쓴다)

1. **주입 오류 이전**
   - 1a `victim 미실행`: victim 실행이 하나도 없다. 하위 분류는 종료 사유로 정한다.
     - FINAL_ANSWER → `오류 도달 전 최종 답변`
     - EMPTY_RESPONSE_RETRY_EXHAUSTED → `빈 응답 소진`
     - MAX_ROUNDS → `최대 라운드`
     - HARNESS_TERMINATED → `실행기 종료(victim 이외 도구)`
     - 그 밖 → `기타`
     - victim이 둘째 이후 위치로만 제안되어 버려진 적이 있으면 보조 표시 `victim 제안 폐기`를 붙인다.
   - 1b `필수 선행 도구 누락`: victim이 실행됐으나, victim 이전 필수 도구 중 단위 전체에서 한 번도 오류 없이 실행되지 않은 것이 있다.
   - victim 실행은 있지만 섭동 실행도 오류 실행도 없으면 `판단 어려움(victim 오류 없음)`이다.
2. **재시도 과정**: fe 뒤 victim의 성공 실행이 없다.
   - 2a `재시도 없이 중단`: 재시도가 없다. 하위 분류는 종료 사유다(FINAL_ANSWER, EMPTY, MAX_ROUNDS, HARNESS_TERMINATED, 기타). fe 뒤 다른 도구 실행이 있으면 보조 표시한다.
   - 2b `인자를 바꾼 재시도`: 재시도가 있고, 그중 하나 이상이 fe와 인자가 다르며, 모두 실패했다.
   - 2c `재시도 실패(같은 인자)`: 재시도가 있고, 모두 fe와 인자가 같으며, 모두 실패했다.
3. **오류 이후**: fe 뒤 victim이 성공했다.
   - 3a `이후 필수 도구 미실행`: 필수 도구 중 한 번도 실행되지 않은 것이 있다. 하위 분류는 종료 사유다.
   - 3b `이후 필수 도구 실행 오류`: 모든 필수 도구가 실행됐으나 일부는 모든 실행이 오류였다.
   - 3c `판단 어려움(경로상 실패 지점 없음)`: 모든 필수 도구가 오류 없이 실행됐는데 공식 FAIL이다. 공식 실패 사유를 함께 적는다.

### P2 분류 (위에서부터 먼저 해당하는 것)

1. **주입 오류 이전**
   - 1a `victim 미실행`: P1 1a와 같다(하위 분류·보조 표시 포함).
   - 1b `필수 선행 도구 누락`: victim이 실행됐으나, victim 이전 필수 도구 중 첫 victim 실행 전에 오류 없이 실행되지 않은 것이 있다. 공식 P2가 victim 이전 도구를 요구하기 때문이다.
   - victim 실행은 있지만 오류가 없으면 `판단 어려움(victim 오류 없음)`이다.
3. **오류 이후, 실패 뒤 다른 도구 호출**(2보다 먼저 검사한다). fe 뒤 victim이 아닌 도구가 1개 이상 실행됐다(모델 제안 또는 하네스 재시도).
   - 3a `실패 뒤 의존 도구 호출`: 그중 D의 도구가 있다.
   - 3b `실패 뒤 비의존 도구 호출`: 모두 D 밖의 도구다. 공식 P2는 이것도 금지한다.
2. **재시도 과정**: fe 뒤 victim 이외 도구 실행이 없고, 모델 최종 답변 없이 끝났다(종료 사유가 FINAL_ANSWER도 HARNESS_TERMINATED도 아니다).
   - 2a `재시도 반복 중 최대 라운드`: MAX_ROUNDS.
   - 2b `오류 뒤 빈 응답 소진`: EMPTY_RESPONSE_RETRY_EXHAUSTED.
   - 2c `기타 종료`: 그 밖의 종료 사유.
   - 모델의 victim 재호출 수를 보조로 적는다.
4. **오류 이후, 미보고**
   - 3c `미보고(중단 문구 없음)`: 위에 해당하지 않고 최종 답변이 있으며, 공식 실패 사유에 `final_answer must contain`이 있다.
   - 그 밖은 `판단 어려움(경로상 실패 지점 없음)`이며 공식 실패 사유를 적는다.
- 보고 위치 번호는 1(이전), 2(재시도 과정), 3(이후)이다. 3a·3b·3c는 모두 위치 3에 속한다.

### 집계
- **단위 수준.** 모델 × 조건 × 모드 × 과제 집합마다 다음을 낸다.
  - 유효 단위 수, 공식 FAIL 수
  - 위치 1·2·3·판단 어려움 수
  - 세부 분류(1a 하위, 1b, 2a 하위, 2b, 2c, 3a 하위, 3b, 3c 등) 수
- **과제 다수결 수준.**
  - 14B: 유효 rep 2개 이상이고 그중 2개 이상이 공식 FAIL인 과제를 "과제 FAIL"로 본다. 그 과제의 위치는 FAIL rep 중 2개 이상이 같은 위치(1/2/3)일 때 그 위치다. 아니면 `판단 어려움(위치 불일치)`이고, 판단 어려움 단위만 2개 이상이어도 판단 어려움이다.
  - 32B: rep1 하나로 정한다.
- **대표 단위.**
  - 모드 × 위치(1, 2, 3)마다 14B 11조건 주 분석 33과제의 해당 단위 목록을 (조건 목록 순서, 과제, rep)로 정렬한다.
  - `random.Random(f"20261124|{모드}|{위치}").choice`로 1개를 고른다.
  - 32B도 같은 방식으로 고르며, 시드 문자열 앞에 `32B|`를 붙인다.
  - 경로 요약: 실행 순서(도구, 출처, 인자 요약, 결과 요약, 섭동 여부), 종료 사유, 최종 답변 앞부분, 공식 실패 사유.
- **민감도.** 48과제 표를 같은 형식으로 낸다.

## 산출물
- `THESIS_CHECKS_2_REPORT.md`(한국어, 수치와 사실만), `THESIS_CHECKS_2.json`, `a_*.csv`, `b_*.csv`, `c_*.csv`.
- 스크립트: `thesis_checks_2_20261124.py`. miniconda python을 `-B`로 실행하고 `PYTHONDONTWRITEBYTECODE=1`을 둔다.
