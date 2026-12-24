# E2-R (c2_e2_20261204/e2r) 결정·조치 기록

## 1. 사후 확장 결정 (사용자 승인 2026-12-09)
- 성격: E2(14B·GLM·Nemotron)와 E2 32B 결과를 본 뒤 정한 사후 추가 실험. 32B 실행 허용은 이 실험에 한정.
- 목적: C2 과제를 C1(48과제)과 비슷한 50과제(001~050)로 맞추고 새 과제(031~050)에서 같은 비교를 다시 시험.
- 과제: C2_task_031~050 20과제(1-to-1 18, 1-to-n 2: 032·039). 제외 0. 001~030은 재실행하지 않고 기존 결과를 씀. 051~100은 쓰지 않음. 11-24 C2 P0 결과는 읽지도 쓰지도 않음.
- 과제별 조건 순서: random.Random(20261205)을 새로 만들어 031→050 순으로 shuffle(E2와 같은 규칙). 시드를 새로 시작했으므로 031~050의 순서는 E2의 001~020 순서와 같다.
- 코드: c2_e2_20261204/m_14b·m_glm·m_nemo·m_32b를 e2r/m_*로 복사. support.py PLAN_FILE과 local_config.json output_dir만 변경(CODE_DIFF_E2R.patch). 모의 검증 네 폴더 각 45 arm 전부 예상대로.
- 계획: EXPERIMENT_PLAN_E2R.json sha256 338a5693e2acbf1d73d122e74ba0348b706abad7f5567498be45622b224903b6. 기존 EXPERIMENT_PLAN_E2.json(c58a9ebd…)·EXPERIMENT_PLAN_E2_32B.json(518224f3…) 수정 없음.
- 분석 래퍼(결과 전 기록, ANALYSIS_WRAPPERS_E2R_PRE_RESULTS.sha256): analyze_e2r.py 5e282be9…, analyze_e2r_combined.py 323eaaf9…, analyze_e2.py 3cd3e15a…(수정 없음).
  합산 래퍼 자체 시험(selftest): 001~030만으로 기존 ANALYSIS_E2.json·ANALYSIS_E2_32B.json과 tables·tests·p0_passed·s6h_verification 네 모델 모두 일치(SELFTEST_OLD_ONLY.json).
- 시작 전 확인: PID <PID>·CUDA_VISIBLE_DEVICES=<GPU_UUID> 그대로, GPU 3번 free 40,425 MiB(프로세스 없음). 보존 검사 없어짐 0·바뀜 0·새 폴더 밖 추가 0.
- launch_e2r.sh 시작: 2026-12-09T16:25:08+09:00, 체인 PID <PID>. 순서 14B → GLM → Nemotron → 32B, 대기 상한 2026-12-11 23:59 KST.

## 실행 완료 (2026-12-09 18:16:54 KST)
- launch_chain.log "all models completed". 14B P0 16:25:16~16:29:04, main ~16:47:11 / GLM P0 16:47:35~16:51:03, main ~17:09:22 / Nemotron GPU 대기 17:09:22~17:19:24, P0 17:19:45~17:23:10, main ~17:42:34 / 32B GPU 대기 17:42:34~17:52:35, P0 17:52:47~17:59:01, main ~18:16:54.
- 4모델 RUN_STATE_P0 completed(20), RUN_STATE_main completed(160). plan_sha256 338a5693… 일치.
- 분석 전 sha256sum -c ANALYSIS_WRAPPERS_E2R_PRE_RESULTS.sha256: 3개 파일 성공. analyze_e2r.py → ANALYSIS_E2R.json, analyze_e2r_combined.py → ANALYSIS_E2R_COMBINED.json.
- 보존 검사: preserve_before_e2_20261204 대비 없어짐 0·바뀜 0·새 폴더 밖 추가 0(121,934 파일). preserve_before_e2r_20261209 대비 바뀜 1 = ../DECISION_LOG.md(6절 안내 추가, 수정 시각 16:25:08.19, 스냅샷 16:25:07.82 직후).
