# c2_e2_20261204 결정·조치 기록

## 1. 대기 체인 정지 (2026-12-05T20:00:51+09:00)
- 조치: launch_e2.sh 체인(세션 리더 PID <PID>, 하위 gpu_wait.py PID <PID>)을 프로세스 그룹 SIGTERM으로 정지했다.
- 이유: 사용자 지시(2026-12-05) — 기존 서버(PID <PID>, 11436, <GPU_UUID>)는 다른 사용자 프로세스 때문에 여유 9,206 MiB가 계속되어(15:55~19:55 KST, 25회 확인, 매번 9,206 MiB) 비어 있는 GPU 1번에 Ollama 인스턴스를 하나 더 띄워 실행하기로 바꿈.
- 정지 전 확인: 실행 단위 0개. m_14b·m_glm·m_nemo 어디에도 RUN_STATE_*.json, UNIT_LOG_*.jsonl, WARMUP_LOG.jsonl, PS_CHECK.jsonl, P0/·main/ 폴더가 없었다. 모델 호출 0회.
- launch_chain.log 마지막 줄은 "[14b] gpu wait start"이며 정지 기록은 이 파일에만 남긴다. m_14b/GPU_WAIT.jsonl은 그대로 둔다.

## 2. GPU 1번 사전 확인 — 새 인스턴스 시작 안 함 (2026-12-05 20:00~20:01 KST)
- 확인 대상: <GPU_UUID> (index 1).
- <다른 사용자 프로세스>
- 20:01:32 KST 재확인: 같은 PID <PID>이 3,570 MiB 사용, free 36,849 MiB.
- 판정: 여유는 30GB 이상이지만 "다른 프로세스가 있으면 시작하지 않는다" 조건에 해당 → 11437 인스턴스를 시작하지 않았다. 계획 수정본도 만들지 않았다. 모델 호출 0회.
- 15:55 KST 확인 때 GPU 1번은 used 17 MiB, free 40,425 MiB, 프로세스 없음이었다.
- 기존 서버: PID <PID>, /proc/<PID>/exe = <HOME>/ollama_local/bin/ollama, CUDA_VISIBLE_DEVICES=<GPU_UUID>, 127.0.0.1:11436 LISTEN — 그대로. 건드리지 않음.

## 3. GPU 1번 계획 취소, 원 계획으로 재시작 (2026-12-05T20:09:06+09:00)
- GPU 1번 사용·11437 인스턴스 계획 취소. 사유: GPU 3번(<GPU_UUID>) 점유자가 비켜 주기로 함. 사용자 결정 2026-12-05 20:0x KST.
- 11437 인스턴스는 시작한 적 없음(20:08 확인: 11437 LISTEN 없음, ollama 프로세스는 PID <PID>뿐). 계획 수정본 없음.
- 재시작 전 확인(20:08:55 KST): 체인 PID <PID> 정지 상태, launch_chain.log 마지막 줄 "[14b] gpu wait start", m_14b·m_glm·m_nemo에 RUN_STATE·UNIT_LOG·WARMUP·PS_CHECK 파일과 P0/·main/ 폴더 없음(실행 단위 0개), PID <PID> CUDA_VISIBLE_DEVICES=<GPU_UUID> 그대로, GPU 3번 used 1,777 MiB / free 38,665 MiB, 프로세스 PID <PID>(1,754 MiB)만 있음.
- 첫 시작 기록 보존: DRIVER_PID → DRIVER_PID_launch1_stopped, launch_chain.log → launch_chain_launch1_stopped.log (launch_e2.sh가 DRIVER_PID가 있으면 시작을 거부하므로 이름만 바꿈. launch_e2.sh는 고정 해시대로 수정하지 않음).
- 원 계획(EXPERIMENT_PLAN_E2.json, sha c58a9ebd…, 수정본 없음)으로 launch_e2.sh 재시작: 2026-12-05T20:09:06+09:00. 새 체인 PID <PID>.

## 4. 실행 완료 (2026-12-05 22:02:35 KST)
- launch_chain.log: 14b P0 20:09:24~20:15:58, main ~20:48:18 / glm P0 20:48:49~20:54:35, main ~21:22:32 / nemo GPU 대기 1회(21:22:32 여유 16,750 MiB 부족, 다른 프로세스 PID <PID> 21,910 MiB) 뒤 21:32:32 통과, P0 21:33:18~21:38:33, main ~22:02:34. "all models completed".
- 세 모델 RUN_STATE_P0·main 모두 completed (30·240단위 기록). 11437 인스턴스는 시작하지 않았으므로 종료할 것 없음.
- 분석: analyze_e2.py sha256 확인(3cd3e15a…, 결과 전 기록과 같음) 뒤 실행 → ANALYSIS_E2.json.

## 5. Qwen2.5-32B 사후 추가 (사용자 승인 2026-12-05)
- 성격: 14B·GLM·Nemotron의 E2 결과(ANALYSIS_E2.json)를 본 뒤 정한 사후 추가 실험이다. 32B 실행 허용은 이 실험에 한정한다.
- 설계: E2와 같음. 과제 C2_task_001~030, 조건 S0a·S2h·S5h·S6h(S6h 노트 원문 동일), P0 먼저 → P0 통과 과제만 main, 과제별 순서 같은 규칙·같은 시드(20261205; 원 계획 condition_order_per_task와 같음을 확인), 25라운드, temperature 0, 분석 정의·네 비교+Holm 동일.
- 코드: m_14b 복사(m_32b). support.py의 MODEL_KEY·MODEL_NAME·DIGEST·PLAN_FILE과 local_config.json의 model·output_dir만 변경. 루트 gpu_wait/ps_check/launch는 계획 파일 이름 등만 바꾼 _32b 사본. 차이: CODE_DIFF_32B.patch. 모의 검증 m_32b/MOCK_E2_RESULTS.json 45 arm 전부 예상대로.
- 계획: EXPERIMENT_PLAN_E2_32B.json sha256 518224f320784bc8649bfc6807a6bab1cd67a5a079dc8f7f6495755decef6711. 원 계획 EXPERIMENT_PLAN_E2.json(c58a9ebd…)은 수정하지 않음.
- GPU 필요량: 기존 32B 적재 30,769,784,832 + 2,000,000,000 = 32,769,784,832바이트. warm-up 요청 제한 600초(s5h_posthoc_c1_32b와 같음).
- 분석 래퍼: analyze_e2_32b.py sha256 6a96c2fdc801db4ea411441f7d073d2492b906067c60c7c8860ef8791f91173e (결과 전 기록). analyze_e2.py는 수정하지 않음(3cd3e15a…).
- 시작 전 확인: PID <PID>·CUDA_VISIBLE_DEVICES=<GPU_UUID> 그대로, GPU 3번 free 38,665 MiB(PID <PID> 1,754 MiB만), 보존 검사 없어짐 0·바뀜 0·새 폴더 밖 추가 0.
- launch_e2_32b.sh 시작: 2026-12-05T22:26:18+09:00, 체인 PID <PID>.
- 32B 실행 완료: P0 22:27:13~22:37:41, main 22:37:41~23:16:34 KST, "all models completed". RUN_STATE_P0 completed(30), RUN_STATE_main completed(240). 분석: analyze_e2_32b.py sha 확인 뒤 실행 → ANALYSIS_E2_32B.json.

## 6. E2-R 사후 확장 (2026-12-09)
- 별도 폴더 e2r/에서 진행. 기록은 e2r/DECISION_LOG.md. 이 파일의 1~5절과 기존 계획·결과 파일은 바꾸지 않음.
