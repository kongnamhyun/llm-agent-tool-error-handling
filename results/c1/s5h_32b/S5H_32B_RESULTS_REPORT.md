# Qwen2.5-32B S5h 사후 추가 실험 결과 요약

- 계획: `EXPERIMENT_PLAN_S5H.json`, sha256 `db1c100f9467bdb3c2026d95163381fcea01e4a783786bd6e563bb7e0ba56961`
  - 모델 호출 전 고정했고, `post_hoc: true`다.
- 실행: 2026-12-01 17:57:35~18:29:38 KST, 96/96 OK
- 무결성
  - 사후 재검사 실패 0, echo 0, 시간 초과 표시 0, 원천 해시 불일치 0
  - 첫 요청이 32B 기존 S2h와 같은 단위: 96/96
- 32B 분석 40과제
  - 대응 성공 S5h 39/40. 기존 S0a 0/40, S2h 40/40, S4h 18/40이다.
  - S5h vs S0a: b/c 39/0, Holm p 7.28e-12
  - S5h vs S2h: b/c 0/1, Holm p 1
- 상세 표, 비용, 분석 정의
  - `<DATA_DIR>/reanalysis_c1_20261201/FINAL_REPORT.md` A1절
  - `<DATA_DIR>/reanalysis_c1_20261201/tables/A1_*.csv`
  - 기준: `<DATA_DIR>/reanalysis_c1_20261201/CRITERIA_STAGE3.md`
