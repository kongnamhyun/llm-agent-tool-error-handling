# Nemotron 3 Nano 30B 사전 확인 (2026-11-26, 연결 검사 전)

## 1. 레지스트리와 다운로드
- 태그 `nemotron-3-nano:30b-a3b-q4_K_M`
  - `:30b`, `:latest`와 같은 층이다(`precheck/*.json`).
  - digest `b725f11174073334edd0c2ff396b8d4e66d7dab22a5a63717ccad5a08a270cf1`, 24,271,934,866바이트.
- config:
  - model_family `nemotron_h_moe`, model_type 31.6B, Q4_K_M
  - **renderer `nemotron-3-nano`, parser `nemotron-3-nano`**
  - `requires` 필드 없음
- 라이선스: license 층 원문 "NVIDIA Open Model License Agreement, Last Modified: October 24, 2025"(`precheck/nemotron-3-nano__30b-a3b-q4_K_M.license.txt`).
- 기본 params: temperature 1, top_p 1(요청 temperature 0이 덮는다).
- `/api/show`(`pull/SHOW.json`):
  - capabilities completion·tools·thinking
  - 52층, 전문가 128개 중 6개 사용
  - 최대 문맥 1,048,576
  - system 층 없음
- 다운로드 17:05~17:10 KST(`pull/`):
  - `/data` 사용 484G → 506G, 모델 폴더 72G → 95G
  - `/` 여유 219G 변화 없음(오늘 시작 시점 값이며, 11/25의 165G와 다른 것은 다른 사용 때문)

## 2. 서버 실행 파일과 v0.23.2 소스 (`precheck/src/`, sha256 `SOURCE_SHA256.txt`)
- 실행 파일에 `model/models/nemotronh`, `model/renderers/nemotron3nano`, `model/parsers/nemotron3nano`가 들어 있다.
- `model/renderers/renderer.go` 82-83행, `model/parsers/parsers.go` 74-75행: 이름 `nemotron-3-nano`가 이 렌더러·파서에 연결된다.

## 3. 추론 끄기
- 소스
  - `server/routes.go` 2354-2357행: thinking 모델에서 요청 think가 없으면 true.
  - `openai/openai.go` 625-653행: `reasoning_effort:"none"` → think=false.
  - 렌더러 `resolveThinking`: think가 nil이거나 true면 켜진다. 단 system·user 메시지 내용에 `/think`가 있으면 켜지고, `/no_think`가 있으면 꺼진다.
    - 켜짐이면 생성 시작은 `<|im_start|>assistant\n<think>\n`, 꺼짐이면 `<|im_start|>assistant\n<think></think>`이다.
  - 파서 `Init`: 요청의 think 값으로만 상태를 정한다.
- 실제 렌더링(`render_check/RENDER_RESULTS.json`, 생성 없음)
  - A. R1a(기존 경로)·R6a(도구 결과 5개 뒤)는 끝이 `<think>\n`(켜짐)이다. R1b·R6b·R7(reasoning_effort none)은 끝이 `<think></think>`(꺼짐)이다.
  - B. 실제로 쓰일 첫 요청 150건(48과제 × P0·P1·P2 + 개발 과제 019·020 × P0·P1·P2)을 reasoning_effort none으로 렌더링했다.
    - 150/150 끝이 `<think></think>`(꺼짐), 켜짐 0
    - 150/150 `<tools>` 블록 있음, 도구 수 일치 150/150
    - 메시지 안 `/think`·`/no_think` 문자열 0건
- 결론(사실): 기존 경로 그대로면 추론이 켜진다. GLM과 같이 요청에 `reasoning_effort:"none"` 한 인자만 더하면 꺼진다.

## 4. 다중 턴 도구 목록
- 렌더러는 tools가 있으면 system 블록에 항상 `# Tools … <tools>…</tools>`를 넣는다.
- R6a·R6b(도구 결과 5개 뒤) 렌더링에 `<tools>` 블록이 있다.

## 5. 인자 손실 검사 (`render_check/MOCK_ARGS_*.json`, rendered_R7.txt)
- 하네스 경로(가짜 서버 → 공식 Agent → 실행 기록): 인자 12종(name, 정수, 실수, 배열, 불리언, "007", 객체, `<`·`&`, 음수, 30억, 빈 문자열, 한글)이 executed 인자, 다음 요청, judge trace에서 값·타입 모두 같았다.
- 파서 값 변환(소스를 옮긴 검사이며 실제 실행이 아님): 스키마 타입대로면 12종 모두 원래 값으로 복원되고 `name` 키도 유지된다. 예외 규칙은 GLM과 같다(number 스키마의 12.0 → 12 등).
- 과거 호출 렌더링(R7, 실제 렌더링):
  - 대부분 그대로다. `name`·문자열·"007"·`a<b & c`·빈 문자열·한글은 그대로, 배열 `["a", "b"]`, 객체 `{"k": "v"}`, 불리언 `true`, 12.5, -4.
  - **정수 30억은 `3e+09`로 표기된다.** 렌더러 `formatArgValue`가 상위 수준 스칼라를 Go `%v`로 쓰기 때문이다. 값은 같고 표기가 다르다.
  - 48과제 정답 trace(P0·P1·P2)에서 상위 수준 인자로 100만 이상 수치를 쓰는 단계는 0개다.
  - 100만 이상 수치가 객체 안에 있는 과제는 7개(034, 040, 045, 052, 057, 059, 073)다. 객체 안 값은 JSON 표기라 지수 표기가 되지 않는다.

## 6. 판정
- 추론 끄기(요청 인자로 가능, 실제 렌더링 확인), 다중 턴 도구 목록, 인자 전달 검사에서 실패 항목은 없다.
- 위 5절의 `3e+09` 표기는 값 손실이 아닌 표기 차이로 기록했다.
EOF
echo ok