# 실행 계획 원본 해시

각 계획 파일은 실험 전에 고정하고 sha256을 기록했습니다. 이 폴더의 JSON은 공개용으로 서버 경로, 계정, GPU UUID, 프로세스 번호를 가린 사본이라 원본과 해시가 다릅니다. 아래 원본 sha256은 논문 표 20의 값과 같습니다.

| 실험 | 공개 사본 | 원본 sha256 |
|---|---|---|
| C1 Qwen2.5-14B 본 실험 | [`c1_main_14b/EXPERIMENT_PLAN.json`](c1_main_14b/EXPERIMENT_PLAN.json) | `f85eb2dea8c55d80fc33be32f284df85dc73549f38023a9aa49818ba1e6a8fe0` |
| C1 Qwen2.5-14B 본 실험 수정안 1 | [`c1_main_14b/EXPERIMENT_PLAN_AMENDMENT_1.json`](c1_main_14b/EXPERIMENT_PLAN_AMENDMENT_1.json) | `fb84433db778a7a4aaa40a0f6144b1a951b0a64c43d78894e0d437b07feef122` |
| C1 Qwen2.5-14B S5h | [`c1_s5h_14b/EXPERIMENT_PLAN_S5H.json`](c1_s5h_14b/EXPERIMENT_PLAN_S5H.json) | `ac8f33968f6cea0111d4909d029ad699aaad27745f53e6f579973dcf4f277a0c` |
| C1 Qwen2.5-32B | [`c1_main_32b/EXPERIMENT_PLAN.json`](c1_main_32b/EXPERIMENT_PLAN.json) | `cd30eb1dae29df8092b3db65fcd428aecdc2bbe50a526255cc52a280ae2e54a2` |
| C1 Qwen2.5-32B S5h | [`c1_s5h_32b/EXPERIMENT_PLAN_S5H.json`](c1_s5h_32b/EXPERIMENT_PLAN_S5H.json) | `db1c100f9467bdb3c2026d95163381fcea01e4a783786bd6e563bb7e0ba56961` |
| C1 GLM-4.7-Flash | [`c1_main_glm/EXPERIMENT_PLAN_M2.json`](c1_main_glm/EXPERIMENT_PLAN_M2.json) | `903f1f10fda63d26983d8b5d236b3762ce1e38616a702e5916e3ba607f946e0a` |
| C1 GLM-4.7-Flash S5h | [`c1_s5h_glm/EXPERIMENT_PLAN_S5H_POSTHOC.json`](c1_s5h_glm/EXPERIMENT_PLAN_S5H_POSTHOC.json) | `1cb05b8dc5148fa3468e8dd73a51e1a9257a758ffb4f222a801345e56b6a7f34` |
| C1 Nemotron 3 Nano | [`c1_main_nemotron/EXPERIMENT_PLAN_M2.json`](c1_main_nemotron/EXPERIMENT_PLAN_M2.json) | `5260fc67f9bf40ddaf4a90c02d1afd604612918f9af2cacc619ed90e3030590e` |
| C2 001~030 (14B, GLM, Nemotron) | [`c2_001_030/EXPERIMENT_PLAN_E2.json`](c2_001_030/EXPERIMENT_PLAN_E2.json) | `c58a9ebda41580acc60ce2e8f50a569322f9cc86f8ca166da754499f9412cdf7` |
| C2 001~030 (32B) | [`c2_001_030/EXPERIMENT_PLAN_E2_32B.json`](c2_001_030/EXPERIMENT_PLAN_E2_32B.json) | `518224f320784bc8649bfc6807a6bab1cd67a5a079dc8f7f6495755decef6711` |
| C2 031~050 (네 모델) | [`c2_031_050/EXPERIMENT_PLAN_E2R.json`](c2_031_050/EXPERIMENT_PLAN_E2R.json) | `338a5693e2acbf1d73d122e74ba0348b706abad7f5567498be45622b224903b6` |
| 제외 모델: Mistral Small 3.2 | 넣지 않음 | `b0b2922647cce0562886c818ce5cd8745b5a79be4efe481ab6d25eef9df61558` |
| 제외 모델: Mistral Small 3.2 템플릿 수정 | 넣지 않음 | `013a6b16d96cafe326956f570fe02c32f486007cc142928039e9207888b2d041` |

Mistral Small 3.2의 두 계획은 연결 검사 실패로 본 실험을 하지 않은 모델의 것이라 파일은 넣지 않고 해시만 적었습니다.
