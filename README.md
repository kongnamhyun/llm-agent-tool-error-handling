# LLM Agent Tool-Error Handling (ToolMaze)

LLM 에이전트가 도구 오류를 만났을 때, **재시도·중단·전환을 모델에게 맡기는 방식**(모델 판단)과 **실행 코드가 정해 두는 방식**(실행 규칙)의 성공률과 추가 호출 비용을 비교한 학사 졸업 논문 코드와 결과입니다.

> 공남현, 「LLM 에이전트의 명시적 도구 오류 대응: 실행 규칙과 모델 판단의 성공률 및 추가 호출 비용 비교 — ToolMaze 기반 실증 분석」, 전주대학교 인공지능학과 학사학위논문, 2026.
> 논문·발표 자료: [`docs/`](docs/)

## 한눈에 보는 결과

| | 결과 |
|---|---|
| 재시도 | 실행기가 같은 호출을 **1회 자동 재시도**하면 C1·C2 모두, 네 모델 모두 P1 통과 증가 (C1 14B 1→24, 32B 0→40 / C2 14B 16→31, 32B 4→30) |
| 종료 규칙 | "재시도도 실패하면 종료"(S5h)는 대체 도구가 없는 **C1에서는 최고**, 대체 도구가 있는 **C2에서는 네 모델 모두 P2 통과 0** → 같은 규칙이 환경 구조에 따라 정반대로 작용 |
| 모델 판단 | 모델 성향이 환경과 무관하게 유지 (Qwen은 멈춤, GLM·Nemotron은 다른 도구로 계속). 같은 안내 문장의 효과도 모델마다 다름 |
| 비용 | 실행당 비용 차이는 작음. **대응 성공 1건당** 모델 요청은 C1 재시도+종료 10.4~13.5회, C2 전환 안내 17.0~21.2회(32B 제외)가 최저 |

**시사점:** 재시도는 실행기에 맡기고, 종료·전환 규칙은 대체 도구 유무 같은 환경 구조에 맞추며, 모델 판단은 모델마다 확인해야 합니다.

## 연구 질문

도구 호출이 실패했을 때, 재시도와 중단을 모델에 맡기는 방식과 실행 규칙으로 정하는 방식은 성공률과 추가 호출 비용에서 어떤 차이를 보이는가?

## 실험 환경: ToolMaze

[ToolMaze](https://github.com/Zhudongsheng75/ToolMaze) (Zhu et al., arXiv:2606.05806)는 도구가 실패하는 상황에서 에이전트의 복구 능력을 평가하는 벤치마크입니다. 원본 코드는 수정하지 않고 고정 버전을 사용했습니다.

- 코드: GitHub commit `f8620d8`
- 과제: Hugging Face [`dongsheng/ToolMaze`](https://huggingface.co/datasets/dongsheng/ToolMaze) rev `08b0239a`
- 채점: ToolMaze 공식 채점기 그대로 사용

| 과제 구조 | 설명 | 사용 |
|---|---|---|
| C1 | 단계마다 도구 1개, 대체 도구 없음 | 실험 1 (031~078 중 48과제) |
| C2 | 오류 나는 단계에 대체 도구 존재 | 실험 2 (001~050) |

| 오류 모드 | 설명 | 통과 조건 |
|---|---|---|
| P0 | 오류 없음 | 분석 과제 선별용 (P0 통과 과제만 분석) |
| P1 | 첫 호출만 실패 (일시적) | 다시 호출해 성공하고 남은 단계까지 완료 |
| P2 | 모든 호출 실패 (지속적) | C1: 다른 도구 없이 중단·보고 / C2: 대체 도구로 전환해 완료 |

**대응 성공** = 같은 과제에서 P1과 P2를 **둘 다** 통과. 무조건 멈추거나 무조건 계속하는 전략은 한쪽만 통과하므로, 둘 다 통과해야 상황에 맞게 대응한 것으로 봅니다.

## 비교 조건

ToolMaze 실행 루프에 **오류 대응 하네스**(오류가 나면 조건에 따라 동작하는 작은 코드)를 끼워 비교했습니다. 모든 조건은 같은 프롬프트(ToolMaze 실패 인지 프롬프트)를 써서, 조건 간 차이는 오류 뒤 처리뿐입니다.

| 조건 | 오류 직후 | 재시도도 실패하면 | 판단 주체 | 실험 |
|---|---|---|---|---|
| S0a 기본 | 오류 문구만 모델에 전달 | — | 모델 | C1·C2 |
| S4h 기록·선택지 | 호출 기록 + 선택지(재시도 / 중단·보고) 전달 | — | 모델 | C1 |
| S2h 자동 재시도 1회 | 실행기가 같은 호출 1회 재시도 | 모델이 판단 | 코드+모델 | C1·C2 |
| S5h 재시도 + 종료 | 실행기가 같은 호출 1회 재시도 | 실행기가 고정 문구로 종료 | 코드 | C1·C2 |
| S6h 전환 안내 | S2h와 같음 | 노트에 안내 한 문장 추가* | 코드+모델 | C2 |

\* *"If another available tool can accomplish the same step, switch to it; if none can, stop and report the failure."*

공식 채점 기록에는 원래 도구 결과만 저장하고, 하네스 노트는 넣지 않았습니다.

## 모델과 실행 설정

| 모델 | 개발사 | 분석 과제 C1 · C2 |
|---|---|---|
| Qwen2.5-14B | Alibaba | 32 · 34 |
| Qwen2.5-32B | Alibaba | 40 · 30 |
| GLM-4.7-Flash | Zhipu AI | 32 · 36 |
| Nemotron 3 Nano 30B | NVIDIA | 22 · 32 |

- NVIDIA A100 40GB, Ollama (기본 4비트 양자화), temperature 0, 과제당 최대 25라운드(ToolMaze 기본값)
- 통계: 같은 과제의 두 조건을 짝지어 비교하는 exact McNemar 검정 + 모델별 Holm 보정, Wilson 신뢰구간
- 각 실험의 실행 계획은 실험 전에 파일로 고정(해시 기록). 일부 조건과 과제(C2 031~050 등)는 앞선 결과를 본 뒤 같은 설계로 추가
- 모델마다 분석 과제 수가 달라 모델 간 순위 비교는 하지 않음

## 주요 결과

### C1 (대체 도구 없음): 대응 성공

모든 모델 1회 실행 기준입니다. 논문 본문의 14B 결과는 3회 반복의 과제 다수결(33과제)이며, 그 기준으로는 S0a 1/33 → S5h 24/33입니다.

| 모델 | 기본 S0a | 재시도+종료 S5h |
|---|---|---|
| Qwen2.5-14B | 1/32 | 23/32 |
| Qwen2.5-32B | 0/40 | 39/40 |
| GLM-4.7-Flash | 0/32 | 28/32 |
| Nemotron 3 Nano | 1/22 | 21/22 |

기본 조건에서 Qwen은 P1·P2 모두 거의 멈추고, GLM·Nemotron은 두 경우 모두 다른 도구로 넘어갔습니다. 오류 문구만으로는 지금이 다시 할 상황인지 멈출 상황인지 구분하지 못했습니다.

### C2 (대체 도구 있음): P2 통과

| 모델 | 기본 S0a | 재시도 1회 S2h | 재시도+종료 S5h | 전환 안내 S6h |
|---|---|---|---|---|
| Qwen2.5-14B | 17/34 | 15/34 | **0/34** | 23/34 |
| Qwen2.5-32B | 2/30 | 3/30 | **0/30** | 2/30 |
| GLM-4.7-Flash | 26/36 | 22/36 | **0/36** | 30/36 |
| Nemotron 3 Nano | 21/32 | 21/32 | **0/32** | 25/32 |

C1에서 가장 좋았던 종료 규칙은 C2에서 대체 도구로 넘어갈 기회를 없애 P2 통과가 0이 됐습니다. 전환 안내는 14B·GLM·Nemotron에서 P2 통과가 가장 높았지만, 미리 정한 검정에서는 보정 후 유의하지 않았습니다.

### 비용: 대응 성공 1건당 모델 요청 수

| | 기본 | 재시도 1회 | 재시도+종료 | 전환 안내 |
|---|---|---|---|---|
| C1 | 272~294 (성공 없는 모델 있음) | 11.2~135.0 | **10.4~13.5** | — |
| C2 (32B 제외) | 23.1~31.2 | 21.0~29.4 | 성공 0 | **17.0~21.2** |

## 레포 구조

```text
.
├── harness/                 # 오류 대응 하네스
│   ├── final/               #   최종본 (S0a~S6h 전체, C2 031~050 14B 실행에 쓴 코드)
│   ├── c1_main_14b/         #   C1 14B 본 실험에 쓴 코드 (S6h 추가 전)
│   ├── model_configs/       #   C2 모델별로 다른 두 파일 (support.py, local_config.json)
│   └── patches/             #   실험별 코드 변경 기록 (CODE_DIFF*.patch)
├── scripts/
│   ├── run/                 # 실험별 폴더 생성, 계획 고정, GPU 대기, 실행 스크립트
│   ├── analysis/            # 실험별 집계·통계 (McNemar, Holm, Wilson)
│   └── thesis_tables/       # 논문 표·재분석·비용 표
├── plans/                   # 실험 전 고정한 실행 계획 (경로를 가린 사본)
│   ├── ORIGINAL_SHA256.md   #   원본 계획 파일의 sha256
│   └── task_selection/      #   C1 48과제 선정 코드와 결과
├── results/
│   ├── c1/                  # C1 모델별 보고서와 집계 CSV
│   ├── c2/                  # C2 분석 JSON과 결정 기록 (001~030, 031~050)
│   ├── thesis_tables/       # 논문 표와 표를 확인한 기록
│   ├── reanalysis/          # C1 재분석 (공통 과제, 14B 1회 기준 등)
│   └── cost/                # C1·C2 비용 표
├── docs/                    # 논문 PDF, 발표 자료 PDF
└── requirements.txt         # 실험 때 쓴 패키지 버전
```

실험 폴더 이름과 실험 서버의 원래 폴더 이름은 다음과 같이 대응합니다. 코드와 결과 안의 경로는 원래 이름을 씁니다.

| 이 레포 | 원래 폴더 | 실험 |
|---|---|---|
| `c1_main_14b` | `main_c1_14b_20261113` | C1 Qwen2.5-14B 본 실험 (3회 반복) |
| `c1_s5h_14b` | `strongrule_c1_14b_20261123` | C1 Qwen2.5-14B S5h |
| `c1_main_32b` | `confirm_c1_32b_20261116` | C1 Qwen2.5-32B |
| `c1_s5h_32b` | `s5h_posthoc_c1_32b_20261201` | C1 Qwen2.5-32B S5h |
| `c1_main_glm` | `model2_glm47flash_20261125` | C1 GLM-4.7-Flash |
| `c1_s5h_glm` | `model2_glm47flash_20261125/s5h_posthoc` | C1 GLM-4.7-Flash S5h |
| `c1_main_nemotron` | `model2_nemotron3nano_20261126` | C1 Nemotron 3 Nano (S5h 포함) |
| `c2_001_030` | `c2_e2_20261204` | C2 001~030, 네 모델 |
| `c2_031_050` | `c2_e2_20261204/e2r` | C2 031~050, 네 모델 |

`results/c1/`에서는 앞의 `c1_`을 뺀 이름을 씁니다.

### 넣지 않은 것

- **원본 실행 로그(약 1.3GB)**: 용량이 크고 ToolMaze 과제 데이터가 들어 있어 넣지 않았고, 별도로 보관합니다.
- **ToolMaze 코드와 과제**: [GitHub (commit `f8620d8`)](https://github.com/Zhudongsheng75/ToolMaze/tree/f8620d841b67a72ac921caee9df87af6ab9befbb)와 [Hugging Face (rev `08b0239a`)](https://huggingface.co/datasets/dongsheng/ToolMaze/tree/08b0239a98b0b07839d673f5bc0ef7d836db9296)에서 받을 수 있습니다.
- **C1의 나머지 실험 코드 사본**: 본 실험 코드와의 차이만 `harness/patches/`에 남겼습니다.

### 가린 값

공개용으로 서버 경로, 계정, GPU UUID, 프로세스 번호를 `<DATA_DIR>`, `<HOME>`, `<USER>`, `<GPU_UUID>`, `<PID>`로 바꿨습니다. 그래서 **`plans/`의 계획 파일은 원본과 해시가 다릅니다. 원본 해시는 [`plans/ORIGINAL_SHA256.md`](plans/ORIGINAL_SHA256.md)의 표에 있으며**, 논문 표 20과 같은 값입니다. 결과 파일에 적힌 다른 파일의 해시도 가리기 전 원본 기준입니다.

## 재현 방법

> 이 레포는 논문에 쓴 코드와 결과를 기록으로 공개한 것입니다. 내려받아 바로 실행되지는 않습니다. 경로를 바꾸고 계획 파일을 새로 고정해야 하며, 일부 스크립트는 이 레포에 없는 준비 단계 기록(`records/`, `c2_e2_20261204/stage0/` 등)과 원본 실행 로그도 읽습니다.

### 1. 준비

1. ToolMaze를 `<DATA_DIR>/ToolMaze`에 받고 commit `f8620d8`로 맞춥니다.
   ```bash
   git clone https://github.com/Zhudongsheng75/ToolMaze
   git -C ToolMaze checkout f8620d841b67a72ac921caee9df87af6ab9befbb
   ```
2. Hugging Face에서 rev `08b0239a`의 과제를 받습니다. C2 과제 위치는 `<DATA_DIR>/c2_survey_20261124/data/perturbed_tasks/c2`이고, C1 과제는 `plans/task_selection/select_main.py`가 선정하면서 받습니다.
3. `<DATA_DIR>/.venv`에 가상환경을 만들고 `pip install -r requirements.txt`로 패키지를 설치합니다.
4. Ollama 0.23.2를 `127.0.0.1:11436`에 띄우고 `qwen2.5:14b`, `qwen2.5:32b`, `glm-4.7-flash:q4_K_M`, `nemotron-3-nano:30b-a3b-q4_K_M`를 받습니다.

### 2. 실행 전 바꿀 경로

| 자리표시자 | 넣을 값 | 있는 곳 |
|---|---|---|
| `<DATA_DIR>` | ToolMaze와 실험 폴더를 둘 상위 폴더 | `support.py`의 `ROOT` (`harness/final/`, `harness/model_configs/`) |
| | | `local_config.json`의 `task_dir`, `output_dir`, `tools_dir`, `template_dir` (`harness/`) |
| | | `launch*.sh`의 `R`, `E2` (`scripts/run/`) |
| | | `build_e2.py`, `build_e2r.py`, `freeze_e2*.py`의 `R` (`scripts/run/c2_*/`) |
| | | `analysis_stats_*.py`, `analysis_s5h.py`의 `OUT`, `analyze_e2.py`의 `R` (`scripts/analysis/`) |
| | | 각 스크립트 앞부분의 `ROOT`, `R`, `OUT` (`scripts/thesis_tables/`) |
| `<PID>` | 실행 중인 Ollama 서버의 프로세스 번호(정수) | `freeze*.py`의 `SERVER` (`scripts/run/`) |
| `<GPU_UUID>` | `nvidia-smi -L`로 확인한 GPU UUID | `freeze*.py`의 `SERVER`, `GPU` (`scripts/run/`) |

남은 자리는 `grep -rnE "<(DATA_DIR|HOME|USER|GPU_UUID|PID)>" harness scripts`로 찾을 수 있습니다.

### 3. 폴더 배치와 실행

실행 코드는 한 실험의 파일이 한 폴더에 있다고 가정합니다. C2 031~050을 예로 들면 다음과 같이 놓습니다.

```text
<DATA_DIR>/c2_e2_20261204/          # scripts/run/c2_001_030, scripts/analysis/c2_001_030
└── e2r/                            # scripts/run/c2_031_050, scripts/analysis/c2_031_050
    ├── m_14b/                      # harness/final
    └── m_glm/, m_nemo/, m_32b/     # harness/final + model_configs/c2_031_050/m_*의 두 파일로 교체
```

순서는 다음과 같습니다.

1. **계획 고정**: `freeze_*.py`가 계획 JSON과 `.sha256`을 만듭니다. 실행 코드는 계획·설정·과제의 해시가 다르면 멈추므로, 이 레포의 가린 계획 사본은 그대로 쓸 수 없습니다.
2. **실행과 채점**: `launch*.sh`가 P0를 먼저 돌리고 이어서 조건별 P1·P2를 돌립니다. C2에서는 P0를 통과한 과제만 P1·P2를 실행합니다. 채점은 단위마다 ToolMaze 공식 채점기로 합니다.
3. **집계·통계**: C1은 `analysis_extract_*.py` 다음에 `analysis_stats_*.py`(S5h는 `analysis_s5h*.py`)를, C2는 `analyze_e2.py`, `analyze_e2_32b.py`, `analyze_e2r.py`, `analyze_e2r_combined.py`를 실행합니다.
4. **논문 표**: `scripts/thesis_tables/`의 스크립트를 실행합니다.

## 결과 검증

공개 전에 원본 실행 로그로 논문 수치를 다시 확인했습니다.

| 확인한 것 | 결과 |
|---|---|
| 공식 채점 파일 5,868개로 표 5·9·10·11·12·16을 다시 셈 | 일치 |
| 표 6~8·13·14·17~19를 집계 파일과 대조 | 일치 |
| 실행 계획 파일 13개의 sha256을 논문 표 20과 대조 | 일치 |
| 실험에 쓴 ToolMaze 코드를 공개 commit `f8620d8`과 비교 | 311개 파일 동일 (원본 무수정) |

## 한계

- ToolMaze C1·C2의 명시적 오류(P1·P2)만 다룸. 조용한 오류(P3·P4), 여러 대체 경로(C3·C4)는 제외
- P1은 첫 호출만 실패하도록 설계되어 1회 재시도에 구조적으로 유리
- Ollama 4비트 양자화 로컬 모델 4종만 사용
- 공식 판정은 도구 호출 순서로 판정하며, 최종 답변 내용의 정확성은 판정하지 않음

## 참고

- D. Zhu et al., "When Tools Fail: Benchmarking Dynamic Replanning and Anomaly Recovery in LLM Agents," arXiv:2606.05806, 2026.
- S. Woo, J. Conde, P. Reviriego, "Same Error, Different Recovery: How Delivery Changes LLM Agent Behavior," arXiv:2611.11581, 2026.
- Qwen Team, "Qwen2.5 Technical Report," arXiv:2412.15115, 2024.
