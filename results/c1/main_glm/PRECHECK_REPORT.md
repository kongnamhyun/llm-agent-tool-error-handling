# GLM-4.7-Flash 사전 확인 (2026-11-25, 연결 검사 전)

## 1. 모델 사실
- 태그 `glm-4.7-flash:q4_K_M`, digest `4475827791a269b02c8ec49b1c3bc1abb5846bacf3fae015b75d33986322d8f6`, 19,019,270,897바이트.
  - 다운로드: 15:56~15:59. `/data` 사용 452G → 469G, 모델 폴더 54G → 72G, `/` 여유 165G 변화 없음(`pull/`).
- 레지스트리 config(`precheck/glm-4.7-flash__q4_K_M.json`):
  - model_family `glm4moelite`, model_type 29.9B, Q4_K_M
  - **renderer `glm-4.7`, parser `glm-4.7`**
  - **requires `0.15.0`**(서버 0.23.2 이상 조건 충족)
- `/api/show`(`pull/SHOW.json`):
  - capabilities completion·tools·**thinking**
  - MoE: 47층, 전문가 64개 중 4개 사용, 공유 전문가 1개
  - 최대 문맥 202,752
  - 기본 params: temperature 1, top_p 0.95, min_p 0.01, repeat_penalty 1
- 라이선스: license 층 원문은 MIT License(`precheck/glm-4.7-flash__q4_K_M.license.txt`).
- 서버 실행 파일에 `model/models/glm4moelite`, `model/renderers/glm47`, `model/parsers/glm47`이 들어 있다.

## 2. 추론 설정 (Ollama v0.23.2 소스 `precheck/src/`, 실제 렌더링 `render_check/`)
- `server/routes.go` ChatHandler 2354-2357행: thinking 기능이 있는 모델에서 요청 think가 없으면 `Think = true`.
- `model/renderers/glm47.go`: think가 true면 프롬프트 끝이 `<|assistant|><think>`, false면 `<|assistant|></think>`.
- `openai/openai.go` 625-653행: OpenAI 호환 요청의 `reasoning_effort`(또는 `reasoning.effort`)가 `"none"`일 때만 think=false다. 다른 값이나 없음이면 켜진다.
- 공식 OpenAIAgent 요청 인자: model, messages, tools, parallel_tool_calls=False, temperature, max_tokens, timeout=45.0(`openai_agent.py` 92-100행). `reasoning_effort`가 없다.
- 실제 렌더링(`_debug_render_only`, 생성 없음, `render_check/RENDER_RESULTS.json`):
  - R1a(기존 경로 그대로, request 1): 끝 `<|assistant|><think>` → **추론 켜짐**
  - R1b(+ reasoning_effort none): 끝 `<|assistant|></think>` → 꺼짐
  - R6a(기존 경로, 도구 결과 5개 뒤): 끝 `<think>`
  - R6b(+ none): 끝 `</think>`
- 결론(사실): 기존 호출 경로 그대로는 추론 비활성화가 적용되지 않는다. 비활성화하려면 요청마다 `reasoning_effort: "none"`을 넣어야 한다. 이는 요청 인자를 바꾸는 하네스 변경이다.
- 렌더링 첫 시도(attempt1)는 응답 키 이름을 잘못 읽어 빈 값을 저장했다. 원인을 고쳐 다시 받았고, 첫 시도 기록은 `render_check/attempt1/`에 보존했다(생성 없는 요청 5회 + 5회).

## 3. 다중 턴 도구 목록 (실제 렌더링)
- 렌더러는 tools가 있으면 프롬프트 맨 앞 `<|system|>` 블록에 `<tools>…</tools>`를 항상 넣는다(`glm47.go`).
- R6a·R6b(도구 결과 5개 뒤)의 렌더링에 `<tools>` 블록이 있다. 요청 system 메시지는 그 뒤 두 번째 `<|system|>`로 들어간다.

## 4. 도구 인자 손실 검사 (`render_check/MOCK_ARGS_*.json`)
- 하네스 경로(가짜 서버 → 공식 Agent → 실행 기록):
  - 인자 12종(name, 정수, 실수, 배열, 불리언, "007", 객체, `<`·`&` 포함 문자열, 음수, 30억, 빈 문자열, 한글)이 executed 인자, 다음 요청의 assistant 인자, judge trace에서 값·타입 모두 같았다.
- 과거 호출 렌더링(R7): 문자열은 그대로, 그 밖은 압축 JSON으로 `<arg_value>`에 넣는다. `name` 키도 그대로다.
- Ollama 파서 값 변환(소스를 옮긴 검사이며 실제 실행이 아님):
  - 스키마 타입대로면 12종 모두 원래 값으로 복원되고, `name` 키도 유지된다.
  - 예외(소스 규칙):
    - number 스키마에서 `12.0` → 정수 12
    - integer 스키마에서 "007" → 7
    - 스키마에 없는 키는 문자열
    - boolean 스키마의 잘못된 값 → false
    - "null" → null
  - 실제 모델 출력의 해석은 연결 검사 기준 1·2로 확인한다.

## 5. 남은 결정
- 기존 경로 그대로면 추론이 켜지고 응답에 reasoning 필드가 생긴다. 연결 검사 기준 3이 정의상 실패한다.
- max_tokens 2048이 추론 모델에 공정한지는 판단하지 않았다.
- 계획 고정과 연결 검사는 결정 전까지 하지 않았다.
