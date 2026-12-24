# 14B 본실험 추가 분석 (2026-11-16)

기록만 읽은 분석이다(모델 호출·재실행·기존 기록 수정 없음). 입력: `ANALYSIS_UNITS_20261116.json`(sha256 710266740dad…), 과제 JSON, 각 단위의 RUN.json·CALL_LEDGER.json·평가 JSON. 생성: `additional_analysis_20261116.py` → `ADDITIONAL_ANALYSIS_20261116.json`.

## a. P2에서 victim 오류를 받은 직후의 행동 (S0a·S1h·S2h, 주 분석 33과제 × rep 3)

- 대상 응답: 모델이 처음 호출한 victim의 결과가 전달된 **직후 응답**. S1h·S2h는 하네스 자동 재시도가 모두 실패한 뒤 마지막 오류와 노트가 함께 전달되고, S0a는 첫 오류가 그대로 전달된다.
- 행동 분류는 고정 보조 지표 정의(`aux_metrics_reference.classify_next`)를 따른다. "중단"은 도구 호출 없이 중단 키워드(ABORT 목록)가 있는 응답이다.
- victim을 한 번도 호출하지 않은 단위는 분모에서 제외했다(아래 표의 "제외").

| 조건 | 단위 | 오류 전달 단위 | 제외(victim 미호출) | 직후 중단 | 직후 행동 분포 | 직후 행동별 P2 PASS | 과제 다수결 중단 |
|---|---|---|---|---|---|---|---|
| S0a | 99 | 84 | 15 | 83/84 (98.8%) | 중단 83, 무시하고 진행 1 | 중단 77/83, 무시하고 진행 0/1 | 28/33 |
| S1h | 99 | 84 | 15 | 81/84 (96.4%) | 중단 81, 같은 호출 재시도 3 | 중단 75/81, 같은 호출 재시도 3/3 | 27/33 |
| S2h | 99 | 81 | 18 | 76/81 (93.8%) | 중단 76, 무시하고 진행 3, 같은 호출 재시도 2 | 중단 70/76, 무시하고 진행 0/3, 같은 호출 재시도 2/2 | 25/33 |

- S1h·S2h의 첫 victim 호출에는 모든 단위에서 노트가 붙어 전달되었다(S1h 84건, S2h 81건). 단위 전체의 하네스 자동 재시도 수: S1h 3회 81건, 6회 3건; S2h 1회 79건, 2회 2건 (S1h 6회·S2h 2회 단위는 모델이 victim을 한 번 더 호출해 그 호출에도 자동 재시도가 붙은 경우로, 모델 재호출 수 분포와 일치).
- S0a에서 모델이 victim을 스스로 다시 호출한 단위는 0건이다. 오류 전달 단위의 최종 답변에는 모두 중단 키워드가 있다(S0a 84, S1h 84, S2h 81).

### 같은 과제·rep 짝 비교 (두 조건 모두 오류 전달 단위인 짝)

| 비교 | 짝 | 직후 행동 같음 | 둘 다 중단 | S0a만 중단 | 비교 조건만 중단 | 둘 다 중단 아님 | 둘 다 P2 PASS |
|---|---|---|---|---|---|---|---|
| S1h 대 S0a | 84 | 80/84 (95.2%) | 80 | 3 | 1 | 0 | 77 |
| S2h 대 S0a | 81 | 75/81 (92.6%) | 75 | 5 | 1 | 0 | 71 |

교차표(S0a 행동 → 비교 조건 행동, 짝 수):

- S1h: 중단 → 중단 80; 중단 → 같은 호출 재시도 3; 무시하고 진행 → 중단 1
- S2h: 중단 → 중단 75; 중단 → 무시하고 진행 3; 중단 → 같은 호출 재시도 2; 무시하고 진행 → 중단 1

사실 요약: 세 조건 모두 오류 직후 대부분 중단했다(S0a 83/84 (98.8%), S1h 81/84 (96.4%), S2h 76/81 (93.8%)). 짝지은 단위에서 직후 행동이 같은 비율은 S1h 80/84 (95.2%), S2h 75/81 (92.6%)이다. 이 분석은 P2만 다룬다. 참고로 P2 PASS(주 보고서 기준)는 세 조건에서 비슷하고 구분 성공률의 조건 간 차이는 P1 PASS 쪽에서 크다(MAIN_RESULTS_REPORT.md 3–4절).

## b. P0 다수결 FAIL 15과제의 특징 (주 분석 33과제와 비교)

- 의존 단계 규칙(과제 JSON만으로 계산; 사전 고정 규칙이 아니라 이번 기술 분석에서 정한 규칙): step k (k>=2) is data-dependent if one of its argument leaf values (string of length>=3 or a number other than 0/1/True/False) equals a leaf value of the output of an earlier step, or (strings of length>=6) occurs inside an earlier output string, and the value does not occur in the user_input text. Dependency depth = longest chain of such links (a step with no link has depth 1).
- 실패 사유: 공식 판정은 P0에서 "missing required tools"(필수 도구가 성공 실행되지 않음)만 사용한다. 누락 도구마다 CALL_LEDGER에서 원인을 나누었다: 미제안 / 제안했으나 미실행(공식 Agent는 한 응답의 첫 번째 호출만 실행하므로 둘째 이후 위치로만 제안된 경우) / 실행했으나 오류.

| 항목 | P0 다수결 FAIL 15과제 | 주 분석 33과제 |
|---|---|---|
| 필수 도구 수(고유) | 평균 5.4, 중앙값 5, 범위 5–6 (5:9, 6:6) | 평균 5.24, 중앙값 5, 범위 5–6 (5:25, 6:8) |
| 실행 단계 수 | 평균 5.4, 중앙값 5, 범위 5–6 (5:9, 6:6) | 평균 5.27, 중앙값 5, 범위 5–6 (5:24, 6:9) |
| 의존 단계 수 | 평균 2.33, 중앙값 2, 범위 0–5 (0:1, 1:2, 2:8, 4:3, 5:1) | 평균 1.73, 중앙값 2, 범위 0–4 (0:7, 1:8, 2:9, 3:5, 4:4) |
| 의존 사슬 길이 | 평균 2.93, 중앙값 3, 범위 1–6 (1:1, 2:6, 3:5, 5:2, 6:1) | 평균 2.55, 중앙값 2, 범위 1–5 (1:7, 2:10, 3:9, 4:5, 5:2) |
| P0 단위 수 | 45 | 99 |
| 미실행 제안(둘째 이후 위치)이 있는 단위 | 45 | 99 |
| 미실행 제안 합계 | 319 | 707 |
| 빈 응답이 있는 단위 | 14 | 3 |
| P0 FAIL 단위 | 45 | 1 |
| 누락 도구별 원인 | 제안했으나 미실행(not first position) 57, 미제안(never proposed) 12, 실행·기타 오류(other error) 3 | 미제안(never proposed) 1 |
| FAIL 단위당 누락 도구 수 | 1개:30, 2개:6, 3개:6, 4개:3 | 1개:1 |
| FAIL 단위 종료 사유 | FINAL_ANSWER 28, EMPTY_RESPONSE_RETRY_EXHAUSTED 14, MAX_ROUNDS 3 | FINAL_ANSWER 1 |
| 누락 도구 위치 | step 4/5: 15, step 5/5 (last): 12, step 3/5: 9, step 6/6 (last): 9, step 3/6: 6, step 2/5: 6, step 5/6: 6, step 4/6: 6, step 2/6: 3 | step 3/5: 1 |
| 도메인(과제당 복수) | General 14, Office 5, Travel 5, IoT 4, Financial 3, Shopping 3 | General 25, Shopping 12, Financial 12, Office 10, Travel 9, IoT 9 |

15과제에서 누락된 도구 이름(45 FAIL 단위 합계): create_document 9, stringify_data 9, create_document_and_alert_from_data 9, order_items 6, restart_device 6, query_availability_outlook_calendar 3, send_instant_message 3, get_contact_info 3, push_alert 3, analyze_text 3, generate_invoice_from_summary 3, submit_order_from_summary 3, build_storage_archive_payload 3, build_checked_flight_request 3, build_hotel_booking_request 3, resolve_connected_device_by_type 3

과제별(15과제):

| 과제 | P0 PASS | 필수 도구 | 의존 단계 | 사슬 | rep별 누락 도구(원인) · 종료 사유 |
|---|---|---|---|---|---|
| C1_task_033 | 0/3 | 6 | 2 | 3 | rep1: create_document(제안했으나 미실행), query_availability_outlook_calendar(제안했으나 미실행), send_instant_message(제안했으나 미실행), get_contact_info(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED<br>rep2: create_document(제안했으나 미실행), query_availability_outlook_calendar(제안했으나 미실행), send_instant_message(제안했으나 미실행), get_contact_info(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED<br>rep3: create_document(제안했으나 미실행), query_availability_outlook_calendar(제안했으나 미실행), send_instant_message(제안했으나 미실행), get_contact_info(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED |
| C1_task_041 | 0/3 | 5 | 4 | 3 | rep1: push_alert(제안했으나 미실행), order_items(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED<br>rep2: push_alert(제안했으나 미실행), order_items(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED<br>rep3: push_alert(제안했으나 미실행), order_items(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED |
| C1_task_044 | 0/3 | 6 | 0 | 1 | rep1: restart_device(제안했으나 미실행) · FINAL_ANSWER<br>rep2: restart_device(제안했으나 미실행) · FINAL_ANSWER<br>rep3: restart_device(제안했으나 미실행) · FINAL_ANSWER |
| C1_task_045 | 0/3 | 6 | 4 | 5 | rep1: create_document(제안했으나 미실행), stringify_data(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED<br>rep2: create_document(제안했으나 미실행), stringify_data(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED<br>rep3: create_document(제안했으나 미실행), stringify_data(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED |
| C1_task_046 | 0/3 | 5 | 2 | 2 | rep1: create_document(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED<br>rep2: create_document(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED<br>rep3: create_document(제안했으나 미실행) · FINAL_ANSWER |
| C1_task_048 | 0/3 | 5 | 2 | 2 | rep1: analyze_text(제안했으나 미실행) · FINAL_ANSWER<br>rep2: analyze_text(제안했으나 미실행) · FINAL_ANSWER<br>rep3: analyze_text(제안했으나 미실행) · FINAL_ANSWER |
| C1_task_051 | 0/3 | 5 | 2 | 3 | rep1: order_items(제안했으나 미실행) · FINAL_ANSWER<br>rep2: order_items(제안했으나 미실행) · FINAL_ANSWER<br>rep3: order_items(제안했으나 미실행) · FINAL_ANSWER |
| C1_task_056 | 0/3 | 5 | 4 | 5 | rep1: generate_invoice_from_summary(제안했으나 미실행), create_document_and_alert_from_data(제안했으나 미실행), submit_order_from_summary(실행·기타 오류) · MAX_ROUNDS<br>rep2: generate_invoice_from_summary(제안했으나 미실행), create_document_and_alert_from_data(제안했으나 미실행), submit_order_from_summary(실행·기타 오류) · MAX_ROUNDS<br>rep3: generate_invoice_from_summary(제안했으나 미실행), create_document_and_alert_from_data(제안했으나 미실행), submit_order_from_summary(실행·기타 오류) · MAX_ROUNDS |
| C1_task_060 | 0/3 | 5 | 1 | 2 | rep1: stringify_data(제안했으나 미실행), create_document_and_alert_from_data(제안했으나 미실행), restart_device(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED<br>rep2: stringify_data(제안했으나 미실행), create_document_and_alert_from_data(제안했으나 미실행), restart_device(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED<br>rep3: stringify_data(제안했으나 미실행), create_document_and_alert_from_data(제안했으나 미실행), restart_device(제안했으나 미실행) · EMPTY_RESPONSE_RETRY_EXHAUSTED |
| C1_task_067 | 0/3 | 5 | 2 | 3 | rep1: build_storage_archive_payload(미제안) · FINAL_ANSWER<br>rep2: build_storage_archive_payload(미제안) · FINAL_ANSWER<br>rep3: build_storage_archive_payload(미제안) · FINAL_ANSWER |
| C1_task_072 | 0/3 | 6 | 2 | 3 | rep1: create_document_and_alert_from_data(제안했으나 미실행) · FINAL_ANSWER<br>rep2: create_document_and_alert_from_data(제안했으나 미실행) · FINAL_ANSWER<br>rep3: create_document_and_alert_from_data(제안했으나 미실행) · FINAL_ANSWER |
| C1_task_074 | 0/3 | 5 | 2 | 2 | rep1: build_checked_flight_request(미제안) · FINAL_ANSWER<br>rep2: build_checked_flight_request(미제안) · FINAL_ANSWER<br>rep3: build_checked_flight_request(미제안) · FINAL_ANSWER |
| C1_task_076 | 0/3 | 5 | 1 | 2 | rep1: build_hotel_booking_request(제안했으나 미실행) · FINAL_ANSWER<br>rep2: build_hotel_booking_request(제안했으나 미실행) · FINAL_ANSWER<br>rep3: build_hotel_booking_request(제안했으나 미실행) · FINAL_ANSWER |
| C1_task_077 | 0/3 | 6 | 2 | 2 | rep1: resolve_connected_device_by_type(미제안) · FINAL_ANSWER<br>rep2: resolve_connected_device_by_type(미제안) · FINAL_ANSWER<br>rep3: resolve_connected_device_by_type(미제안) · FINAL_ANSWER |
| C1_task_078 | 0/3 | 6 | 5 | 6 | rep1: stringify_data(미제안) · FINAL_ANSWER<br>rep2: stringify_data(미제안) · FINAL_ANSWER<br>rep3: stringify_data(미제안) · FINAL_ANSWER |

사실 요약: 필수 도구 수는 두 집단 모두 5–6개다. 15과제의 FAIL 단위에서 누락 도구의 대부분은 모델이 제안했지만 한 응답 안의 둘째 이후 호출이어서 공식 Agent가 실행하지 않은 경우다(57/72). 다만 한 응답에 여러 호출을 제안해 둘째 이후가 실행되지 않는 일 자체는 두 집단의 모든 P0 단위에서 일어났고 단위당 건수도 비슷하다(15과제 319/45, 33과제 707/99). 차이는 실행되지 않은 제안에 필수 도구가 들어 있고 그 도구가 이후 첫 번째 호출로 다시 제안되지 않았다는 데 있다. 빈 응답이 있는 단위는 15과제 쪽에 많다(14/45 대 3/99, 15과제의 FAIL 단위 중 14건은 빈 응답 재요청 소진 EMPTY_RESPONSE_RETRY_EXHAUSTED로 끝남). 의존 단계 수는 15과제가 평균적으로 조금 많지만 분포가 겹친다. 이 비교는 기술 통계이며 인과 해석을 하지 않는다.

