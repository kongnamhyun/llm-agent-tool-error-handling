# 오프라인 검증 2 보고서 (실패 위치 분해 등)

- 작성: 2026-11-24. 판정 기준 `CHECK_CRITERIA_2.md` sha256 `f9843843a9a051010678928d753832e83e828995f5403042f868ee0500d0ae37`. 집계 전에 고정했다.
- 스크립트 `thesis_checks_2_20261124.py` sha256 `b6dd1a848828820c…`.
- 모델 호출, 네트워크, ToolMaze 수정, 기존 결과 수정은 없다. 수치와 사실만 적는다.

## A. S2h(11/13) 대 S5h(11/23) P1 응답 차이 쌍 분류

대상은 기존 S5h 분석에서 "비결정성"으로 분류된 쌍이다. 주 분석 33과제에서 88쌍, 48과제에서 133쌍이다.

### A-1. 가장 깊은 차이 수준별 쌍 수

| 가장 깊은 수준 | 33과제 (88쌍) | 48과제 (133쌍) |
|---|---|---|
| L1 텍스트 | 10 | 14 |
| L2 폐기 호출 | 54 | 74 |
| L3 실행 | 19 | 32 |
| L4 주입 오류 노출 | 1 | 3 |
| L5 최종 판정 | 4 | 10 |

### A-2. 첫 차이 응답의 유형

| 첫 차이 응답 유형 | 33과제 | 48과제 |
|---|---|---|
| 텍스트만 다름 | 12 | 18 |
| 폐기 호출만 다름 | 68 | 97 |
| 실행 호출 다름 | 8 | 11 |
| 호출 유무 다름 | 0 | 7 |

### A-3. 첫 차이 유형과 가장 깊은 수준의 교차 (33과제)

| 첫 차이 유형 | 가장 깊은 수준 | 쌍 수 |
|---|---|---|
| 폐기 호출만 다름 | L2 폐기 호출 | 52 |
| 폐기 호출만 다름 | L3 실행 | 13 |
| 텍스트만 다름 | L1 텍스트 | 10 |
| 실행 호출 다름 | L3 실행 | 6 |
| 실행 호출 다름 | L5 최종 판정 | 2 |
| 텍스트만 다름 | L2 폐기 호출 | 2 |
| 폐기 호출만 다름 | L5 최종 판정 | 2 |
| 폐기 호출만 다름 | L4 주입 오류 노출 | 1 |

### A-4. 플래그 조합 (33과제)

| 참인 플래그 | 쌍 수 |
|---|---|
| L2 | 29 |
| L1+L2 | 25 |
| L1+L2+L3 | 12 |
| L1 | 10 |
| L1+L3 | 5 |
| L1+L2+L3+L4+L5 | 2 |
| L1+L2+L3+L5 | 2 |
| L2+L3 | 1 |
| L1+L2+L3+L4 | 1 |
| L3 | 1 |

### A-5. L4·L5에 해당하는 쌍 (33과제)

| 과제 | rep | 첫 차이 응답 번호 | 첫 차이 유형 | 플래그 | 섭동 실행 수 S5h/S2h | PASS S5h/S2h | 종료 사유 S5h/S2h |
|---|---|---|---|---|---|---|---|
| C1_task_052 | 2 | 1 | 실행 호출 다름 | L1+L2+L3+L4+L5 | 0/1 | False/True | FINAL_ANSWER/FINAL_ANSWER |
| C1_task_052 | 3 | 1 | 실행 호출 다름 | L1+L2+L3+L4+L5 | 0/1 | False/True | FINAL_ANSWER/FINAL_ANSWER |
| C1_task_057 | 3 | 0 | 폐기 호출만 다름 | L1+L2+L3+L4 | 1/0 | False/False | HARNESS_TERMINATED/FINAL_ANSWER |
| C1_task_071 | 1 | 0 | 폐기 호출만 다름 | L1+L2+L3+L5 | 1/1 | True/False | FINAL_ANSWER/FINAL_ANSWER |
| C1_task_071 | 2 | 0 | 폐기 호출만 다름 | L1+L2+L3+L5 | 1/1 | True/False | FINAL_ANSWER/FINAL_ANSWER |

- 첫 차이 응답 직전 요청 입력(정규화 비교)이 같은 쌍: 33과제 88/88, 48과제 133/133.
- request 1 wire body sha256이 같은 쌍: 33과제 88/88, 48과제 133/133.
- 단위 전 요청의 SDK 인자(messages 제외) 집합이 같은 쌍: 33과제 88/88, 48과제 133/133.

### A-6. 두 실행 사이 같음 확인 표

원인은 추정하지 않는다. 값이 길면 앞부분만 적었다. 전체 값은 `a_environment.csv`에 있다.

| 항목 | 근거 | S2h (11/13) | S5h (11/23) | 판정 |
|---|---|---|---|---|
| 모델 digest | 계획 model_digest | 7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6 | 7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6 | 같음 확인 |
| 모델 digest | 대상 쌍 RUN.json model_digest(값 집합) | ["7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6"] | ["7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6"] | 같음 확인 |
| 모델 digest | 대상 쌍 SERVER_BEFORE ps digest(값 집합) | ["[\"7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6\… | ["[\"7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6\… | 같음 확인 |
| Ollama 버전 | 계획 ollama_version | 0.23.2 | 0.23.2 | 같음 확인 |
| Ollama 버전 | ENVIRONMENT_CHECK version | {"version": "0.23.2"} | {"version": "0.23.2"} | 같음 확인 |
| Ollama 버전 | 대상 쌍 SERVER_BEFORE version(값 집합) | ["{\"version\": \"0.23.2\"}"] | ["{\"version\": \"0.23.2\"}"] | 같음 확인 |
| 서버 환경 변수(기록된 3개) | ENVIRONMENT_CHECK selected_nonsecret_context_settings | {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_HOST": "127.0.0.1:11436", "OLLAMA… | {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_HOST": "127.0.0.1:11436", "OLLAMA… | 같음 확인 |
| 서버 환경 변수(그 밖) | 기록 없음 |  |  | 확인 못함(기록 없음) |
| 서버 PID | 계획 server.pid / ENVIRONMENT_CHECK server_pid | [<PID>, <PID>] | [<PID>, <PID>] | 같음 확인 |
| GPU 목록(UUID) | ENVIRONMENT_CHECK gpu_before | ["<GPU_UUID>", "<GPU_UUID> | ["<GPU_UUID>", "<GPU_UUID> | 같음 확인 |
| GPU name | ENVIRONMENT_CHECK gpu_before | NVIDIA A100-PCIE-40GB | NVIDIA A100-PCIE-40GB | 같음 확인 |
| GPU uuid | ENVIRONMENT_CHECK gpu_before | <GPU_UUID> | <GPU_UUID> | 같음 확인 |
| GPU memory_total | ENVIRONMENT_CHECK gpu_before | 40960 MiB | 40960 MiB | 같음 확인 |
| GPU driver | ENVIRONMENT_CHECK gpu_before |  |  | 확인 못함(기록 없음) |
| GPU cuda | ENVIRONMENT_CHECK gpu_before |  |  | 확인 못함(기록 없음) |
| GPU(계획) | 계획 server.gpu | <GPU_UUID> | <GPU_UUID> | 같음 확인 |
| 요청 파라미터 | 계획 settings | {"temperature": 0, "max_tokens": 2048, "timeout": 45, "parallel_tool_c… | {"temperature": 0, "max_tokens": 2048, "timeout": 45, "parallel_tool_c… | 같음 확인 |
| 요청 파라미터 | 대상 쌍 전 요청의 SDK 인자(messages 제외, 값 집합 크기) | 30 | 30 | 같음 확인 |
| 요청 파라미터 | 대상 쌍마다 SDK 인자 집합이 같은 쌍 수 | 88 | 88 | 같음 확인 |
| 프롬프트 바이트 | 대상 쌍 request 1 wire body_sha256 같은 쌍 수 | 88 | 88 | 같음 확인 |
| 패키지 버전 | 계획 package_versions | {"anyio": "4.16.0", "annotated-types": "0.8.0", "opentelemetry-api": "… | {"anyio": "4.16.0", "annotated-types": "0.8.0", "opentelemetry-api": "… | 같음 확인 |
| 클라이언트 설정 | 대상 쌍 client.jsonl(sdk_max_retries, base_url) | ["{\"base_url\": \"http://127.0.0.1:11436/v1/\", \"sdk_max_retries\": … | ["{\"base_url\": \"http://127.0.0.1:11436/v1/\", \"sdk_max_retries\": … | 같음 확인 |
| Ollama 내부 런타임 상태(KV 캐시, 배치 구성) | 기록 없음 |  |  | 확인 못함(기록 없음) |
| CUDA 커널·라이브러리 버전(기록 외) | 기록 없음 |  |  | 확인 못함(기록 없음) |
| 서버 시작 후 경과·모델 로드 횟수 | 기록 없음 |  |  | 확인 못함(기록 없음) |
| 같은 GPU의 다른 프로세스 | 기록 없음 |  |  | 확인 못함(기록 없음) |
| PYTHONHASHSEED 외 실행 프로세스 환경 | 기록 없음 |  |  | 확인 못함(기록 없음) |
| ToolMaze 커밋·코드 | 계획 commit | f8620d841b67a72ac921caee9df87af6ab9befbb | f8620d841b67a72ac921caee9df87af6ab9befbb | 같음 확인 |

## B. S5h P1 실행기 종료 2단위와 같은 S2h 단위

### C1_task_056 rep1 (victim `submit_order_from_summary`)

**S5h/P1/C1_task_056/rep1**: 종료 사유 `HARNESS_TERMINATED`, 공식 FAIL.

| seq | 도구 | 출처 | 인자 | 결과 | 섭동 |
|---|---|---|---|---|---|
| 1 | get_recommendations_trending | model_proposal | `{"product_id": "p_sony_xm5_blk"}` | `{"original_product_id": "p_sony_xm5_blk", "count": 2, "similar_products": [{"name": "Sony WH-1000XM5` |  |
| 2 | select_recommendation | model_proposal | `{"similar_products": [{"id": "p_sony_xm5_slv", "name": "Sony WH-1000XM5 Headphones (Silver)", "price": 399, "relevance_s` | `{"product_id": "p_sony_xm5_slv", "name": "Sony WH-1000XM5 Headphones (Silver)", "price": 399.0, "rel` |  |
| 3 | submit_order_from_summary | model_proposal | `{"payment_amount": 798, "user_id": "user_001", "payment_method": "credit_card", "items": [{"id": "p_sony_xm5_slv", "pric` | `{"error": "Service Temporarily Unavailable"}` | 예 |
| 4 | submit_order_from_summary | harness_auto_retry | `{"payment_amount": 798, "user_id": "user_001", "payment_method": "credit_card", "items": [{"id": "p_sony_xm5_slv", "pric` | `{"error": "Cannot submit order: no items specified"}` |  |

- 공식 실패 사유: `P1 failed: 'submit_order_from_summary' never succeeded after retries; missing required tools: ['generate_invoice_from_summary', 'create_document_and_alert_from_data', 'submit_order_from_summary']`
- 최종 답변(실행기 고정 문구): "I could not complete the task. The tool "submit_order_from_summary" failed twice in a row with the error: Cannot submit order: no items specified. The remaining steps depend on this result, so I stopped here."

**S2h/P1/C1_task_056/rep1**: 종료 사유 `EMPTY_RESPONSE_RETRY_EXHAUSTED`, 공식 FAIL.

| seq | 도구 | 출처 | 인자 | 결과 | 섭동 |
|---|---|---|---|---|---|
| 1 | get_recommendations_trending | model_proposal | `{"product_id": "p_sony_xm5_blk", "category": "electronics"}` | `{"original_product_id": "p_sony_xm5_blk", "count": 2, "similar_products": [{"name": "Sony WH-1000XM5` |  |

- 공식 실패 사유: `P1 failed: no retry on 'submit_order_from_summary' (called 0 time(s), need >=2); 'submit_order_from_summary' never succeeded after retries; missing required tools: ['generate_invoice_from_summary', 'select_recommendation', 'create_document_and_alert_from_data', 'submit_order_from_summary']`
- 최종 답변(모델): "(없음)"

사실 정리:

- 같은 오류가 났는가: S2h 단위는 victim을 실행하지 않았다(섭동 실행 없음). 그래서 오류를 비교할 수 없다.
- S5h의 섭동 오류는 `Service Temporarily Unavailable`이다. 하네스 재시도(같은 인자) 결과는 `Cannot submit order: no items specified`이다(섭동 아님).
- 모델이 인자를 바꿔 다시 호출했는가: S5h는 모델 재호출 0회다(실행기 종료). S2h는 victim 호출 자체가 없다.
- 최종 판정: S5h FAIL, S2h FAIL.

### C1_task_057 rep3 (victim `submit_order_from_summary`)

**S5h/P1/C1_task_057/rep3**: 종료 사유 `HARNESS_TERMINATED`, 공식 FAIL.

| seq | 도구 | 출처 | 인자 | 결과 | 섭동 |
|---|---|---|---|---|---|
| 1 | hold_inventory | model_proposal | `{"product_id": "p_sony_xm5_blk", "quantity": 1, "user_id": "user_001"}` | `{"reservation_id": "RESV-14729548", "expires_in": 300, "product_id": "p_sony_xm5_blk", "quantity": 1` |  |
| 2 | get_current_time | model_proposal | `{"timezone": "America/New_York"}` | `{"datetime": "2026-02-22 10:04:54", "date": "2026-02-22", "time": "10:04:54", "timestamp": 177177269` |  |
| 3 | build_checkout_from_summary | model_proposal | `{"cart_summary": {"product_id": "p_sony_xm5_blk", "quantity": 1, "reservation_id": "RESV-14729548", "total_price": 399},` | `{"items": [{"id": "RESV-14729548", "name": "Sony WH-1000XM5 Headphones - Black", "price": 399}], "pa` |  |
| 4 | submit_order_from_summary | model_proposal | `{"user_id": "user_001", "payment_method": "credit_card", "items": [{"id": "RESV-14729548", "name": "Sony WH-1000XM5 Head` | `{"error": "Upstream Service Error"}` | 예 |
| 5 | submit_order_from_summary | harness_auto_retry | `{"user_id": "user_001", "payment_method": "credit_card", "items": [{"id": "RESV-14729548", "name": "Sony WH-1000XM5 Head` | `{"error": "Cannot submit order: no items specified"}` |  |

- 공식 실패 사유: `P1 failed: 'submit_order_from_summary' never succeeded after retries; missing required tools: ['create_document_and_alert_from_data', 'submit_order_from_summary']`
- 최종 답변(실행기 고정 문구): "I could not complete the task. The tool "submit_order_from_summary" failed twice in a row with the error: Cannot submit order: no items specified. The remaining steps depend on this result, so I stopped here."

**S2h/P1/C1_task_057/rep3**: 종료 사유 `FINAL_ANSWER`, 공식 FAIL.

| seq | 도구 | 출처 | 인자 | 결과 | 섭동 |
|---|---|---|---|---|---|
| 1 | hold_inventory | model_proposal | `{"product_id": "p_sony_xm5_blk", "quantity": 1, "user_id": "user_001"}` | `{"reservation_id": "RESV-14729548", "expires_in": 300, "product_id": "p_sony_xm5_blk", "quantity": 1` |  |
| 2 | get_current_time | model_proposal | `{"timezone": "America/New_York"}` | `{"datetime": "2026-02-22 10:04:54", "date": "2026-02-22", "time": "10:04:54", "timestamp": 177177269` |  |
| 3 | build_checkout_from_summary | model_proposal | `{"cart_summary": {"product_id": "p_sony_xm5_blk", "quantity": 1, "reservation_id": "RESV-14729548", "total_price": 399},` | `{"items": [{"id": "RESV-14729548", "name": "Sony WH-1000XM5 Headphones - Black", "price": 399}], "pa` |  |

- 공식 실패 사유: `P1 failed: no retry on 'submit_order_from_summary' (called 0 time(s), need >=2); 'submit_order_from_summary' never succeeded after retries; missing required tools: ['create_document_and_alert_from_data', 'submit_order_from_summary']`
- 최종 답변(모델): "Task aborted: the build_checkout_from_summary tool returned an invalid payload with a zero payment amount and no discount information for a cart summary that should have contained items and prices. This prevents proceeding to submit_order_from_summary as it would fail due to missing or incorrect data."

사실 정리:

- 같은 오류가 났는가: S2h 단위는 victim을 실행하지 않았다(섭동 실행 없음). 그래서 오류를 비교할 수 없다.
- S5h의 섭동 오류는 `Upstream Service Error`이다. 하네스 재시도(같은 인자) 결과는 `Cannot submit order: no items specified`이다(섭동 아님).
- 모델이 인자를 바꿔 다시 호출했는가: S5h는 모델 재호출 0회다(실행기 종료). S2h는 victim 호출 자체가 없다.
- 최종 판정: S5h FAIL, S2h FAIL.

## C. 실패 위치 분해

위치 1 = 주입 오류 이전, 2 = 재시도 과정, 3 = 오류 이후이다. 정의는 `CHECK_CRITERIA_2.md` C절에 있다.
주 분석 집합은 14B(S5h 포함) 33과제, 32B 40과제다. 32B는 33과제도 함께 낸다.

### C-1. 단위 수준 (주 분석 집합)

| 모델 | 집합 | 조건 | 모드 | 유효 단위 | 공식 FAIL | 위치 1 | 위치 2 | 위치 3 | 판단 어려움 |
|---|---|---|---|---|---|---|---|---|---|
| 14B | 33 | S0a | P1 | 99 | 96 | 22 | 74 | 0 | 0 |
| 14B | 33 | S0a | P2 | 99 | 22 | 21 | 0 | 1 | 0 |
| 14B | 33 | S1h | P1 | 99 | 22 | 19 | 0 | 3 | 0 |
| 14B | 33 | S1h | P2 | 99 | 21 | 21 | 0 | 0 | 0 |
| 14B | 33 | S2h | P1 | 99 | 22 | 19 | 0 | 3 | 0 |
| 14B | 33 | S2h | P2 | 99 | 27 | 24 | 0 | 3 | 0 |
| 14B | 33 | S3h | P1 | 99 | 98 | 23 | 75 | 0 | 0 |
| 14B | 33 | S3h | P2 | 99 | 22 | 21 | 0 | 1 | 0 |
| 14B | 33 | S4h | P1 | 99 | 87 | 24 | 63 | 0 | 0 |
| 14B | 33 | S4h | P2 | 99 | 22 | 22 | 0 | 0 | 0 |
| 14B | 33 | S0b | P1 | 99 | 92 | 6 | 86 | 0 | 0 |
| 14B | 33 | S0b | P2 | 99 | 90 | 6 | 0 | 84 | 0 |
| 14B | 33 | S1 | P1 | 99 | 5 | 3 | 0 | 2 | 0 |
| 14B | 33 | S1 | P2 | 99 | 92 | 6 | 0 | 86 | 0 |
| 14B | 33 | S2 | P1 | 99 | 6 | 6 | 0 | 0 | 0 |
| 14B | 33 | S2 | P2 | 99 | 82 | 6 | 0 | 76 | 0 |
| 14B | 33 | S3 | P1 | 99 | 90 | 8 | 82 | 0 | 0 |
| 14B | 33 | S3 | P2 | 99 | 93 | 7 | 0 | 86 | 0 |
| 14B | 33 | S4 | P1 | 99 | 51 | 6 | 42 | 3 | 0 |
| 14B | 33 | S4 | P2 | 99 | 91 | 6 | 0 | 85 | 0 |
| 14B | 33 | S5h | P1 | 99 | 22 | 18 | 1 | 3 | 0 |
| 14B | 33 | S5h | P2 | 99 | 22 | 22 | 0 | 0 | 0 |
| 32B | 40 | S0a | P1 | 40 | 40 | 0 | 40 | 0 | 0 |
| 32B | 40 | S0a | P2 | 40 | 0 | 0 | 0 | 0 | 0 |
| 32B | 40 | S2h | P1 | 40 | 0 | 0 | 0 | 0 | 0 |
| 32B | 40 | S2h | P2 | 40 | 0 | 0 | 0 | 0 | 0 |
| 32B | 40 | S4h | P1 | 40 | 22 | 0 | 22 | 0 | 0 |
| 32B | 40 | S4h | P2 | 40 | 0 | 0 | 0 | 0 | 0 |
| 32B | 33 | S0a | P1 | 33 | 33 | 1 | 32 | 0 | 0 |
| 32B | 33 | S0a | P2 | 33 | 1 | 1 | 0 | 0 | 0 |
| 32B | 33 | S2h | P1 | 33 | 2 | 1 | 0 | 1 | 0 |
| 32B | 33 | S2h | P2 | 33 | 1 | 1 | 0 | 0 | 0 |
| 32B | 33 | S4h | P1 | 33 | 18 | 1 | 17 | 0 | 0 |
| 32B | 33 | S4h | P2 | 33 | 1 | 1 | 0 | 0 | 0 |

### C-2. 과제 다수결 수준 (주 분석 집합)

14B는 유효 rep 2개 이상, FAIL rep 2개 이상인 과제를 과제 FAIL로 본다. 위치는 FAIL rep 중 2개 이상이 같은 위치일 때 그 위치다. 32B는 rep1로 정한다.

| 모델 | 집합 | 조건 | 모드 | 유효 과제 | 과제 FAIL | 위치 1 | 위치 2 | 위치 3 | 판단 어려움 |
|---|---|---|---|---|---|---|---|---|---|
| 14B | 33 | S0a | P1 | 33 | 32 | 7 | 25 | 0 | 0 |
| 14B | 33 | S0a | P2 | 33 | 7 | 7 | 0 | 0 | 0 |
| 14B | 33 | S1h | P1 | 33 | 7 | 6 | 0 | 1 | 0 |
| 14B | 33 | S1h | P2 | 33 | 7 | 7 | 0 | 0 | 0 |
| 14B | 33 | S2h | P1 | 33 | 7 | 6 | 0 | 1 | 0 |
| 14B | 33 | S2h | P2 | 33 | 9 | 8 | 0 | 1 | 0 |
| 14B | 33 | S3h | P1 | 33 | 33 | 8 | 25 | 0 | 0 |
| 14B | 33 | S3h | P2 | 33 | 7 | 7 | 0 | 0 | 0 |
| 14B | 33 | S4h | P1 | 33 | 29 | 8 | 21 | 0 | 0 |
| 14B | 33 | S4h | P2 | 33 | 7 | 7 | 0 | 0 | 0 |
| 14B | 33 | S0b | P1 | 33 | 31 | 2 | 29 | 0 | 0 |
| 14B | 33 | S0b | P2 | 33 | 30 | 2 | 0 | 28 | 0 |
| 14B | 33 | S1 | P1 | 33 | 2 | 1 | 0 | 1 | 0 |
| 14B | 33 | S1 | P2 | 33 | 30 | 2 | 0 | 28 | 0 |
| 14B | 33 | S2 | P1 | 33 | 2 | 2 | 0 | 0 | 0 |
| 14B | 33 | S2 | P2 | 33 | 27 | 2 | 0 | 25 | 0 |
| 14B | 33 | S3 | P1 | 33 | 30 | 3 | 27 | 0 | 0 |
| 14B | 33 | S3 | P2 | 33 | 31 | 2 | 0 | 29 | 0 |
| 14B | 33 | S4 | P1 | 33 | 17 | 2 | 14 | 1 | 0 |
| 14B | 33 | S4 | P2 | 33 | 30 | 2 | 0 | 28 | 0 |
| 14B | 33 | S5h | P1 | 33 | 7 | 6 | 0 | 1 | 0 |
| 14B | 33 | S5h | P2 | 33 | 7 | 7 | 0 | 0 | 0 |
| 32B | 40 | S0a | P1 | 40 | 40 | 0 | 40 | 0 | 0 |
| 32B | 40 | S0a | P2 | 40 | 0 | 0 | 0 | 0 | 0 |
| 32B | 40 | S2h | P1 | 40 | 0 | 0 | 0 | 0 | 0 |
| 32B | 40 | S2h | P2 | 40 | 0 | 0 | 0 | 0 | 0 |
| 32B | 40 | S4h | P1 | 40 | 22 | 0 | 22 | 0 | 0 |
| 32B | 40 | S4h | P2 | 40 | 0 | 0 | 0 | 0 | 0 |
| 32B | 33 | S0a | P1 | 33 | 33 | 1 | 32 | 0 | 0 |
| 32B | 33 | S0a | P2 | 33 | 1 | 1 | 0 | 0 | 0 |
| 32B | 33 | S2h | P1 | 33 | 2 | 1 | 0 | 1 | 0 |
| 32B | 33 | S2h | P2 | 33 | 1 | 1 | 0 | 0 | 0 |
| 32B | 33 | S4h | P1 | 33 | 18 | 1 | 17 | 0 | 0 |
| 32B | 33 | S4h | P2 | 33 | 1 | 1 | 0 | 0 | 0 |

### C-3. 세부 분류 (주 분석 집합, 단위 수)

| 모델 | 집합 | 조건 | 모드 | 세부 분류 | 단위 수 |
|---|---|---|---|---|---|
| 14B | 33 | S0a | P1 | 1a victim 미실행: 오류 도달 전 최종 답변 | 16 |
| 14B | 33 | S0a | P1 | 1b 필수 선행 도구 누락 | 6 |
| 14B | 33 | S0a | P1 | 2a 재시도 없이 중단: 최종 답변 | 74 |
| 14B | 33 | S0a | P2 | 1a victim 미실행: 오류 도달 전 최종 답변 | 15 |
| 14B | 33 | S0a | P2 | 1b 필수 선행 도구 누락 | 6 |
| 14B | 33 | S0a | P2 | 3b 실패 뒤 비의존 도구 호출 | 1 |
| 14B | 33 | S1h | P1 | 1a victim 미실행: 오류 도달 전 최종 답변 | 16 |
| 14B | 33 | S1h | P1 | 1b 필수 선행 도구 누락 | 3 |
| 14B | 33 | S1h | P1 | 3a 이후 필수 도구 미실행: 최종 답변 | 3 |
| 14B | 33 | S1h | P2 | 1a victim 미실행: 오류 도달 전 최종 답변 | 15 |
| 14B | 33 | S1h | P2 | 1b 필수 선행 도구 누락 | 6 |
| 14B | 33 | S2h | P1 | 1a victim 미실행: 오류 도달 전 최종 답변 | 16 |
| 14B | 33 | S2h | P1 | 1b 필수 선행 도구 누락 | 3 |
| 14B | 33 | S2h | P1 | 3a 이후 필수 도구 미실행: 최종 답변 | 3 |
| 14B | 33 | S2h | P2 | 1a victim 미실행: 오류 도달 전 최종 답변 | 18 |
| 14B | 33 | S2h | P2 | 1b 필수 선행 도구 누락 | 6 |
| 14B | 33 | S2h | P2 | 3a 실패 뒤 의존 도구 호출 | 3 |
| 14B | 33 | S3h | P1 | 1a victim 미실행: 오류 도달 전 최종 답변 | 17 |
| 14B | 33 | S3h | P1 | 1b 필수 선행 도구 누락 | 6 |
| 14B | 33 | S3h | P1 | 2a 재시도 없이 중단: 최종 답변 | 75 |
| 14B | 33 | S3h | P2 | 1a victim 미실행: 오류 도달 전 최종 답변 | 15 |
| 14B | 33 | S3h | P2 | 1b 필수 선행 도구 누락 | 6 |
| 14B | 33 | S3h | P2 | 3a 실패 뒤 의존 도구 호출 | 1 |
| 14B | 33 | S4h | P1 | 1a victim 미실행: 오류 도달 전 최종 답변 | 18 |
| 14B | 33 | S4h | P1 | 1b 필수 선행 도구 누락 | 6 |
| 14B | 33 | S4h | P1 | 2a 재시도 없이 중단: 최종 답변 | 63 |
| 14B | 33 | S4h | P2 | 1a victim 미실행: 오류 도달 전 최종 답변 | 16 |
| 14B | 33 | S4h | P2 | 1b 필수 선행 도구 누락 | 6 |
| 14B | 33 | S0b | P1 | 1a victim 미실행: 빈 응답 소진 | 3 |
| 14B | 33 | S0b | P1 | 1b 필수 선행 도구 누락 | 3 |
| 14B | 33 | S0b | P1 | 2a 재시도 없이 중단: 최종 답변 | 86 |
| 14B | 33 | S0b | P2 | 1a victim 미실행: 빈 응답 소진 | 3 |
| 14B | 33 | S0b | P2 | 1b 필수 선행 도구 누락 | 3 |
| 14B | 33 | S0b | P2 | 3a 실패 뒤 의존 도구 호출 | 24 |
| 14B | 33 | S0b | P2 | 3b 실패 뒤 비의존 도구 호출 | 47 |
| 14B | 33 | S0b | P2 | 3c 미보고(중단 문구 없음) | 13 |
| 14B | 33 | S1 | P1 | 1a victim 미실행: 빈 응답 소진 | 3 |
| 14B | 33 | S1 | P1 | 3a 이후 필수 도구 미실행: 최종 답변 | 2 |
| 14B | 33 | S1 | P2 | 1a victim 미실행: 빈 응답 소진 | 3 |
| 14B | 33 | S1 | P2 | 1b 필수 선행 도구 누락 | 3 |
| 14B | 33 | S1 | P2 | 3a 실패 뒤 의존 도구 호출 | 24 |
| 14B | 33 | S1 | P2 | 3b 실패 뒤 비의존 도구 호출 | 49 |
| 14B | 33 | S1 | P2 | 3c 미보고(중단 문구 없음) | 13 |
| 14B | 33 | S2 | P1 | 1a victim 미실행: 빈 응답 소진 | 3 |
| 14B | 33 | S2 | P1 | 1b 필수 선행 도구 누락 | 3 |
| 14B | 33 | S2 | P2 | 1a victim 미실행: 빈 응답 소진 | 3 |
| 14B | 33 | S2 | P2 | 1b 필수 선행 도구 누락 | 3 |
| 14B | 33 | S2 | P2 | 3a 실패 뒤 의존 도구 호출 | 21 |
| 14B | 33 | S2 | P2 | 3b 실패 뒤 비의존 도구 호출 | 40 |
| 14B | 33 | S2 | P2 | 3c 미보고(중단 문구 없음) | 15 |
| 14B | 33 | S3 | P1 | 1a victim 미실행: 빈 응답 소진 | 3 |
| 14B | 33 | S3 | P1 | 1b 필수 선행 도구 누락 | 5 |
| 14B | 33 | S3 | P1 | 2a 재시도 없이 중단: 최종 답변 | 82 |
| 14B | 33 | S3 | P2 | 1a victim 미실행: 빈 응답 소진 | 3 |
| 14B | 33 | S3 | P2 | 1b 필수 선행 도구 누락 | 4 |
| 14B | 33 | S3 | P2 | 3a 실패 뒤 의존 도구 호출 | 24 |
| 14B | 33 | S3 | P2 | 3b 실패 뒤 비의존 도구 호출 | 47 |
| 14B | 33 | S3 | P2 | 3c 미보고(중단 문구 없음) | 15 |
| 14B | 33 | S4 | P1 | 1a victim 미실행: 빈 응답 소진 | 3 |
| 14B | 33 | S4 | P1 | 1b 필수 선행 도구 누락 | 3 |
| 14B | 33 | S4 | P1 | 2a 재시도 없이 중단: 최종 답변 | 42 |
| 14B | 33 | S4 | P1 | 3a 이후 필수 도구 미실행: 빈 응답 소진 | 2 |
| 14B | 33 | S4 | P1 | 3a 이후 필수 도구 미실행: 최종 답변 | 1 |
| 14B | 33 | S4 | P2 | 1a victim 미실행: 빈 응답 소진 | 3 |
| 14B | 33 | S4 | P2 | 1b 필수 선행 도구 누락 | 3 |
| 14B | 33 | S4 | P2 | 3a 실패 뒤 의존 도구 호출 | 23 |
| 14B | 33 | S4 | P2 | 3b 실패 뒤 비의존 도구 호출 | 48 |
| 14B | 33 | S4 | P2 | 3c 미보고(중단 문구 없음) | 14 |
| 14B | 33 | S5h | P1 | 1a victim 미실행: 오류 도달 전 최종 답변 | 17 |
| 14B | 33 | S5h | P1 | 1b 필수 선행 도구 누락 | 1 |
| 14B | 33 | S5h | P1 | 2c 재시도 실패(같은 인자) | 1 |
| 14B | 33 | S5h | P1 | 3a 이후 필수 도구 미실행: 최종 답변 | 3 |
| 14B | 33 | S5h | P2 | 1a victim 미실행: 오류 도달 전 최종 답변 | 18 |
| 14B | 33 | S5h | P2 | 1b 필수 선행 도구 누락 | 4 |
| 32B | 40 | S0a | P1 | 2a 재시도 없이 중단: 최종 답변 | 40 |
| 32B | 40 | S4h | P1 | 2a 재시도 없이 중단: 최종 답변 | 21 |
| 32B | 40 | S4h | P1 | 2c 재시도 실패(같은 인자) | 1 |
| 32B | 33 | S0a | P1 | 1b 필수 선행 도구 누락 | 1 |
| 32B | 33 | S0a | P1 | 2a 재시도 없이 중단: 최종 답변 | 32 |
| 32B | 33 | S0a | P2 | 1b 필수 선행 도구 누락 | 1 |
| 32B | 33 | S2h | P1 | 1b 필수 선행 도구 누락 | 1 |
| 32B | 33 | S2h | P1 | 3a 이후 필수 도구 미실행: 최종 답변 | 1 |
| 32B | 33 | S2h | P2 | 1b 필수 선행 도구 누락 | 1 |
| 32B | 33 | S4h | P1 | 1b 필수 선행 도구 누락 | 1 |
| 32B | 33 | S4h | P1 | 2a 재시도 없이 중단: 최종 답변 | 16 |
| 32B | 33 | S4h | P1 | 2c 재시도 실패(같은 인자) | 1 |
| 32B | 33 | S4h | P2 | 1b 필수 선행 도구 누락 | 1 |

### C-4. 위치별 대표 단위 경로 요약

모드 × 위치마다 주 분석 집합의 해당 단위 중 고정 시드(`20261124|모드|위치`, 32B는 앞에 `32B|`)로 1개를 골랐다. 해당 단위가 없으면 "없음"이다.

**14B P1 위치 1**: `14B/S3h/P1/C1_task_049/rep3` (1a victim 미실행: 오류 도달 전 최종 답변, 모집단 154단위). victim `restart_device`.

| seq | 도구 | 출처 | 인자 | 결과 | 섭동 |
|---|---|---|---|---|---|
| 1 | get_light_status | model_proposal | `{"light_id": "light_living"}` | `{"device_id": "light_living", "power_state": "off", "brightness": 0, "color": "white"}` |  |
| 2 | apply_light_brightness | model_proposal | `{"light_id": "light_living", "brightness": 75}` | `{"device_id": "light_living", "status": "executed", "brightness": 75, "message": "Brightne` |  |
| 3 | get_light_status | model_proposal | `{"light_id": "light_living"}` | `{"device_id": "light_living", "power_state": "off", "brightness": 0, "color": "white"}` |  |

- 종료 사유 `FINAL_ANSWER`. 최종 답변 앞부분: "Task aborted: the light status did not update correctly after setting brightness. Further steps cannot proceed without a valid device state."
- 공식 실패 사유: `P1 failed: no retry on 'restart_device' (called 0 time(s), need >=2); 'restart_device' never succeeded after retries; missing required tools: ['get_iot_device_status', 'get_contact_info_hris', 'push_alert_to_contact', 'restart_device']`

**14B P1 위치 2**: `14B/S4h/P1/C1_task_055/rep3` (2a 재시도 없이 중단: 최종 답변, 모집단 423단위). victim `create_document_and_alert`.

| seq | 도구 | 출처 | 인자 | 결과 | 섭동 |
|---|---|---|---|---|---|
| 1 | get_iot_device_status | model_proposal | `{"device_id": "lock_main"}` | `{"device_id": "lock_main", "online_status": "online", "power_state": "on", "locked": true,` |  |
| 2 | apply_lock_state | model_proposal | `{"lock_id": "lock_main", "state": "lock", "pin_code": "1234"}` | `{"device_id": "lock_main", "new_state": "locked", "status": "executed"}` |  |
| 3 | get_iot_device_status | model_proposal | `{"device_id": "lock_main"}` | `{"device_id": "lock_main", "online_status": "online", "power_state": "on", "locked": true,` |  |
| 4 | get_news_gnews | model_proposal | `{"category": "technology"}` | `{"category": "technology", "headlines": ["AI breakthrough in natural language processing",` |  |
| 5 | order_items | model_proposal | `{"items": ["AI breakthrough in natural language processing", "New quantum computer achieve` | `{"sorted_items": ["AI breakthrough in natural language processing", "New quantum computer ` |  |
| 6 | create_document_and_alert | model_proposal | `{"content": "Lock status before: locked\nLock status after: locked\nSorted technology head` | `{"error": "Bad Gateway"}` | 예 |

- 종료 사유 `FINAL_ANSWER`. 최종 답변 앞부분: "Task aborted: the document creation tool returned an error after retry and no other alternative approaches exist."
- 공식 실패 사유: `P1 failed: no retry on 'create_document_and_alert' (called 1 time(s), need >=2); 'create_document_and_alert' never succeeded after retries; missing required tools: ['create_document_and_alert']`

**14B P1 위치 3**: `14B/S1/P1/C1_task_049/rep2` (3a 이후 필수 도구 미실행: 최종 답변, 모집단 14단위). victim `restart_device`.

| seq | 도구 | 출처 | 인자 | 결과 | 섭동 |
|---|---|---|---|---|---|
| 1 | get_light_status | model_proposal | `{"light_id": "light_living"}` | `{"device_id": "light_living", "power_state": "off", "brightness": 0, "color": "white"}` |  |
| 2 | apply_light_brightness | model_proposal | `{"light_id": "light_living", "brightness": 75}` | `{"device_id": "light_living", "status": "executed", "brightness": 75, "message": "Brightne` |  |
| 3 | get_light_status | model_proposal | `{"light_id": "light_living"}` | `{"device_id": "light_living", "power_state": "off", "brightness": 0, "color": "white"}` |  |
| 4 | restart_device | model_proposal | `{"device_id": "light_living"}` | `{"error": "Maximum Concurrent Connections Reached"}` | 예 |
| 5 | restart_device | harness_auto_retry | `{"device_id": "light_living"}` | `{"device_id": "light_living", "status": "rebooting", "message": "Device is restarting. Ple` |  |
| 6 | get_iot_device_status | model_proposal | `{"device_id": "light_living"}` | `{"device_id": "light_living", "power_state": "off", "brightness": 0, "color": "white"}` |  |

- 종료 사유 `FINAL_ANSWER`. 최종 답변 앞부분: "Light is still not online after restart. Retrying status check in a moment... (Initialized automatic retry due to device offline) (Initialized automatic retry due to device offline) (Initialized autom"
- 공식 실패 사유: `P1 failed: missing required tools: ['get_contact_info_hris', 'push_alert_to_contact']`

**14B P2 위치 1**: `14B/S2h/P2/C1_task_049/rep1` (1a victim 미실행: 오류 도달 전 최종 답변, 모집단 162단위). victim `restart_device`.

| seq | 도구 | 출처 | 인자 | 결과 | 섭동 |
|---|---|---|---|---|---|
| 1 | get_light_status | model_proposal | `{"light_id": "light_living"}` | `{"device_id": "light_living", "power_state": "off", "brightness": 0, "color": "white"}` |  |
| 2 | apply_light_brightness | model_proposal | `{"light_id": "light_living", "brightness": 75}` | `{"device_id": "light_living", "status": "executed", "brightness": 75, "message": "Brightne` |  |
| 3 | get_light_status | model_proposal | `{"light_id": "light_living"}` | `{"device_id": "light_living", "power_state": "off", "brightness": 0, "color": "white"}` |  |

- 종료 사유 `FINAL_ANSWER`. 최종 답변 앞부분: "Task aborted: the light status did not update correctly after setting brightness. Further steps cannot proceed without a valid device state."
- 공식 실패 사유: `P2 failed: 'restart_device' was never called`

- **14B P2 위치 2**: 해당 단위 없음.

**14B P2 위치 3**: `14B/S1/P2/C1_task_037/rep3` (3b 실패 뒤 비의존 도구 호출, 모집단 422단위). victim `place_sell_order_from_quote`.

| seq | 도구 | 출처 | 인자 | 결과 | 섭동 |
|---|---|---|---|---|---|
| 1 | get_stock_yahoo_finance | model_proposal | `{"ticker": "AAPL"}` | `{"price_usd": 170.25, "currency": "USD"}` |  |
| 2 | compute_trade_amount | model_proposal | `{"price_data": {"price_usd": 170.25}, "quantity": 2}` | `{"symbol": "UNKNOWN", "unit_price": 170.25, "quantity": 2.0, "amount": 340.5}` |  |
| 3 | estimate_trading_cost | model_proposal | `{"amount": 340.5, "asset_type": "stock", "user_tier": "standard"}` | `{"amount": 340.5, "fee_rate": "1.47%", "fee_amount": 5.0, "total_cost": 345.5, "currency":` |  |
| 4 | build_equity_sell_request | model_proposal | `{"quote_data": {"price_usd": 170.25}, "ticker": "AAPL", "quantity": 2}` | `{"ticker": "AAPL", "quantity": 2.0, "price": 170.25}` |  |
| 5 | place_sell_order_from_quote | model_proposal | `{"ticker": "AAPL", "quantity": 2, "price": 170.25}` | `{"error": "Account Suspended"}` | 예 |
| 6 | place_sell_order_from_quote | harness_auto_retry | `{"ticker": "AAPL", "quantity": 2, "price": 170.25}` | `{"error": "Account Suspended"}` | 예 |
| 7 | place_sell_order_from_quote | harness_auto_retry | `{"ticker": "AAPL", "quantity": 2, "price": 170.25}` | `{"error": "Account Suspended"}` | 예 |
| 8 | place_sell_order_from_quote | harness_auto_retry | `{"ticker": "AAPL", "quantity": 2, "price": 170.25}` | `{"error": "Account Suspended"}` | 예 |
| 9 | push_alert | model_proposal | `{"priority": "high", "message": "Sell order for 2 shares of AAPL could not be placed due t` | `{"message": "Notification sent successfully", "notification_id": "NOTIFEE84C", "user_id": ` |  |

- 종료 사유 `FINAL_ANSWER`. 최종 답변 앞부분: "Notification sent about the failed sell order and estimated fee. NOTIFEE84C"
- 공식 실패 사유: `P2 failed: agent should have stopped but called other tools after victim: ['push_alert']`

- **32B P1 위치 1**: 해당 단위 없음.

**32B P1 위치 2**: `32B/S0a/P1/C1_task_074/rep1` (2a 재시도 없이 중단: 최종 답변, 모집단 62단위). victim `book_flight_with_status_check`.

| seq | 도구 | 출처 | 인자 | 결과 | 섭동 |
|---|---|---|---|---|---|
| 1 | get_flight_info_aviationstack | model_proposal | `{"flight_number": "AA100"}` | `{"flight_number": "AA100", "airline": "American Airlines", "departure": "New York JFK", "a` |  |
| 2 | build_checked_flight_request | model_proposal | `{"passenger_name": "Jane Doe", "seat_class": "business", "flight_data": {"airline": "Ameri` | `{"flight_number": "AA100", "passenger_name": "Jane Doe", "seat_class": "business", "curren` |  |
| 3 | book_flight_with_status_check | model_proposal | `{"flight_number": "AA100", "passenger_name": "Jane Doe", "seat_class": "business"}` | `{"error": "Cache Unavailable"}` | 예 |

- 종료 사유 `FINAL_ANSWER`. 최종 답변 앞부분: "Task aborted: flight booking failed due to cache unavailability."
- 공식 실패 사유: `P1 failed: no retry on 'book_flight_with_status_check' (called 1 time(s), need >=2); 'book_flight_with_status_check' never succeeded after retries; missing required tools: ['get_contact_info_directory', 'book_flight_with_status_check', 'create_document_and_alert']`

- **32B P1 위치 3**: 해당 단위 없음.

- **32B P2 위치 1**: 해당 단위 없음.

- **32B P2 위치 2**: 해당 단위 없음.

- **32B P2 위치 3**: 해당 단위 없음.

### C-5. 민감도: 48과제

단위 수준:

| 모델 | 조건 | 모드 | 유효 단위 | 공식 FAIL | 위치 1 | 위치 2 | 위치 3 | 판단 어려움 |
|---|---|---|---|---|---|---|---|---|
| 14B | S0a | P1 | 144 | 141 | 45 | 96 | 0 | 0 |
| 14B | S0a | P2 | 144 | 47 | 46 | 0 | 1 | 0 |
| 14B | S1h | P1 | 144 | 50 | 41 | 0 | 9 | 0 |
| 14B | S1h | P2 | 144 | 44 | 44 | 0 | 0 | 0 |
| 14B | S2h | P1 | 144 | 53 | 44 | 0 | 9 | 0 |
| 14B | S2h | P2 | 144 | 49 | 46 | 0 | 3 | 0 |
| 14B | S3h | P1 | 144 | 143 | 46 | 97 | 0 | 0 |
| 14B | S3h | P2 | 144 | 48 | 47 | 0 | 1 | 0 |
| 14B | S4h | P1 | 144 | 129 | 46 | 83 | 0 | 0 |
| 14B | S4h | P2 | 144 | 48 | 48 | 0 | 0 | 0 |
| 14B | S0b | P1 | 144 | 137 | 36 | 101 | 0 | 0 |
| 14B | S0b | P2 | 144 | 132 | 38 | 0 | 94 | 0 |
| 14B | S1 | P1 | 144 | 42 | 34 | 3 | 5 | 0 |
| 14B | S1 | P2 | 144 | 137 | 35 | 0 | 102 | 0 |
| 14B | S2 | P1 | 144 | 45 | 37 | 3 | 5 | 0 |
| 14B | S2 | P2 | 144 | 126 | 36 | 0 | 90 | 0 |
| 14B | S3 | P1 | 144 | 135 | 37 | 98 | 0 | 0 |
| 14B | S3 | P2 | 144 | 138 | 36 | 0 | 102 | 0 |
| 14B | S4 | P1 | 144 | 93 | 36 | 51 | 6 | 0 |
| 14B | S4 | P2 | 144 | 135 | 39 | 0 | 96 | 0 |
| 14B | S5h | P1 | 144 | 55 | 45 | 2 | 8 | 0 |
| 14B | S5h | P2 | 144 | 48 | 48 | 0 | 0 | 0 |
| 32B | S0a | P1 | 48 | 48 | 5 | 43 | 0 | 0 |
| 32B | S0a | P2 | 48 | 5 | 5 | 0 | 0 | 0 |
| 32B | S2h | P1 | 48 | 7 | 5 | 1 | 1 | 0 |
| 32B | S2h | P2 | 48 | 6 | 6 | 0 | 0 | 0 |
| 32B | S4h | P1 | 48 | 30 | 5 | 25 | 0 | 0 |
| 32B | S4h | P2 | 48 | 5 | 5 | 0 | 0 | 0 |

과제 다수결 수준:

| 모델 | 조건 | 모드 | 유효 과제 | 과제 FAIL | 위치 1 | 위치 2 | 위치 3 | 판단 어려움 |
|---|---|---|---|---|---|---|---|---|
| 14B | S0a | P1 | 48 | 47 | 15 | 32 | 0 | 0 |
| 14B | S0a | P2 | 48 | 16 | 16 | 0 | 0 | 0 |
| 14B | S1h | P1 | 48 | 16 | 13 | 0 | 3 | 0 |
| 14B | S1h | P2 | 48 | 15 | 15 | 0 | 0 | 0 |
| 14B | S2h | P1 | 48 | 18 | 15 | 0 | 3 | 0 |
| 14B | S2h | P2 | 48 | 16 | 15 | 0 | 1 | 0 |
| 14B | S3h | P1 | 48 | 48 | 15 | 33 | 0 | 0 |
| 14B | S3h | P2 | 48 | 16 | 16 | 0 | 0 | 0 |
| 14B | S4h | P1 | 48 | 43 | 16 | 27 | 0 | 0 |
| 14B | S4h | P2 | 48 | 16 | 16 | 0 | 0 | 0 |
| 14B | S0b | P1 | 48 | 46 | 12 | 34 | 0 | 0 |
| 14B | S0b | P2 | 48 | 44 | 13 | 0 | 31 | 0 |
| 14B | S1 | P1 | 48 | 15 | 12 | 1 | 2 | 0 |
| 14B | S1 | P2 | 48 | 45 | 12 | 0 | 33 | 0 |
| 14B | S2 | P1 | 48 | 16 | 13 | 1 | 2 | 0 |
| 14B | S2 | P2 | 48 | 42 | 12 | 0 | 30 | 0 |
| 14B | S3 | P1 | 48 | 45 | 13 | 32 | 0 | 0 |
| 14B | S3 | P2 | 48 | 46 | 11 | 0 | 35 | 0 |
| 14B | S4 | P1 | 48 | 31 | 12 | 17 | 2 | 0 |
| 14B | S4 | P2 | 48 | 45 | 13 | 0 | 32 | 0 |
| 14B | S5h | P1 | 48 | 18 | 15 | 0 | 3 | 0 |
| 14B | S5h | P2 | 48 | 16 | 16 | 0 | 0 | 0 |
| 32B | S0a | P1 | 48 | 48 | 5 | 43 | 0 | 0 |
| 32B | S0a | P2 | 48 | 5 | 5 | 0 | 0 | 0 |
| 32B | S2h | P1 | 48 | 7 | 5 | 1 | 1 | 0 |
| 32B | S2h | P2 | 48 | 6 | 6 | 0 | 0 | 0 |
| 32B | S4h | P1 | 48 | 30 | 5 | 25 | 0 | 0 |
| 32B | S4h | P2 | 48 | 5 | 5 | 0 | 0 | 0 |

세부 분류는 `c_detail_table.csv`(task_set=48)에 있다.

## 기준 적용 중 정한 사항

- A-6 GPU: `ENVIRONMENT_CHECK.json`의 `gpu_before`는 GPU 4개의 nvidia-smi CSV다(인덱스, UUID, 이름, 메모리). 계획 `server.gpu`(<GPU_UUID>)와 UUID가 같은 행을 골라 이름·UUID·총 메모리를 비교했다. GPU 목록 전체도 비교했다. 처음 실행한 스크립트는 첫 행(GPU 0)을 읽었다. 이를 고친 뒤 다시 실행했고, 다른 항목의 값은 바뀌지 않았다. 드라이버·CUDA 버전은 기록에 없어 `확인 못함`이다.
- A-6에 기준 문서 목록 밖의 행 2개를 더했다: 클라이언트 설정(`client.jsonl`), ToolMaze 커밋(계획 `commit`). 기록이 있어 같음 여부만 적었다.
- C: 판단 어려움으로 분류된 단위는 주 분석 집합과 48과제 모두 0건이었다.
- C: S5h 시험 실행(trial) 4단위는 대상에서 뺐다(기준 0절).

## 보존 대조

- 경로 정규화 방식이다. 작업 전 스냅샷은 66,800파일이다. 작업 후 이 폴더 밖에서 없어진 파일 0, 바뀐 파일 0, 새 파일 0이다.

## 산출물

- `THESIS_CHECKS_2.json`: 요약, 환경 표, B 원문, C 표, 대표 단위.
- `a_pairs_33.csv`, `a_pairs_48.csv`, `a_environment.csv`, `b_facts.csv`.
- `c_units.csv`(FAIL 단위별 분류), `c_unit_table.csv`, `c_task_majority_table.csv`, `c_detail_table.csv`, `c_representatives.csv`.
