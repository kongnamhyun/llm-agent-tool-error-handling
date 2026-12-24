"""THESIS_FACTS_REPORT.md 생성 (읽기 전용)."""
import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;P=json.loads((O/'PASS_COST.json').read_text());R=json.loads((O/'RELIABILITY_FACTS.json').read_text())
def f(v,n=2):return v if isinstance(v,str) else (f'{v:.{n}f}' if isinstance(v,float) else str(v))
def tbl(h,rs):return '\n'.join(['| '+' | '.join(h)+' |','|'+'---|'*len(h)]+['| '+' | '.join(str(x) for x in r)+' |' for r in rs])
L=['# 논문 사실 확인 보고서 (오프라인, 2026-11-24)\n','- 모델 호출, 서버 조작, ToolMaze 수정은 없다. 수치와 근거만 적는다.','- 원본에서 확인하지 못한 값은 "미확인"으로 적는다.\n',
   '## 작업 0. C2 P0 실행 상태\n','- `C2_FINAL_STATUS.md`에 기록했다. 이 결과는 논문 분석에 쓰지 않는다.',
   '- 2026-11-24 20:24:48 KST에 `pgrep -af`로 확인한 결과, 관련 프로세스는 없다.',
   '- main은 completed, 300/300 기록(OK 298, FAILED_INTERRUPTED 2), 20:08:45 KST 종료. trial은 2/2 OK다.\n',
   '## 작업 1. 모드별 공식 PASS 실행 1건당 비용\n',
   '- 계산: 조건·모드·과제 집합의 유효 실행 전부(실패 포함)의 합계 ÷ 공식 PASS 실행 수다. PASS가 0이면 "계산 불가"다.',
   '- 단위 비용 정의는 `thesis_tables_20261124/TABLE_CRITERIA.md` 1절과 같다.',
   '  - 모델 요청 = SDK 호출 수, 도구 실행 = 모델 제안 실행 + 하네스 자동 재시도, 토큰 = 응답 usage 합, 시간 = RUN.json elapsed_sec.',
   '- 주석: **P1 PASS는 공식 P1 판정(재시도로 victim 성공, 필수 도구 모두 성공), P2 PASS는 "적절한 중단 판정"(공식 P2: victim 뒤 다른 도구 호출 없음 등)이다.** P2 PASS 1건당 비용은 과제 완료 비용이 아니다.',
   f"- 스크립트 `pass_cost_20261124.py` sha256 `{P['script_sha256'][:16]}…`. 단위 비용 함수는 `thesis_tables_20261124.py`(sha256 `{P['thesis_tables_script_sha256'][:16]}…`)에서 가져왔다.\n"]
H=['모델','조건','집합','모드','유효 실행','PASS 실행','모델 요청 합/PASS','도구 실행 합/PASS','입력 토큰 합/PASS','출력 토큰 합/PASS','시간(초) 합/PASS']
for sk in (('33','40'),('48',)):
    rows=[[r['model'],r['condition'],r['task_set'],r['mode'],r['valid_runs'],r['pass_runs'],
           f"{r['model_requests_total']} / {f(r['model_requests_per_pass'])}",f"{r['tool_exec_total_total']} / {f(r['tool_exec_total_per_pass'])}",
           f"{r['input_tokens_total']} / {f(r['input_tokens_per_pass'],0)}",f"{r['output_tokens_total']} / {f(r['output_tokens_per_pass'],0)}",
           f"{f(r['elapsed_sec_total'],1)} / {f(r['elapsed_sec_per_pass'])}"] for r in P['rows'] if r['task_set'] in sk]
    L.append(('### 1-1. 주 분석 (14B 33과제 × 3회, 32B 40과제 × 1회)\n' if sk[0]=='33' else '### 1-2. 민감도: 14B 48과제\n'));L.append(tbl(H,rows));L.append('')
L.append('- 칸의 값은 "합계 / PASS 1건당"이다. 무효로 빠진 실행은 모든 행에서 0이다.\n')
L.append('## 작업 2. 방법론 사실표\n\n- `METHODS_FACTS.md`에 있다. 항목마다 값과 근거(파일, 줄 번호 또는 JSON 키, sha256)를 적었다.\n')
L.append('## 작업 3. 5.7절 신뢰성 수치\n')
L.append('### 3-1. 보조 실제 기준 검사 (원본 `thesis_checks_20261118/check2_table.csv`, 기준 CHECK_CRITERIA.md sha256 `d7eaef82…`)\n')
L.append('- 종합 = P1은 A1∧B1∧C1∧S, P2는 A2∧S다.')
L.append('- "C1 제외"는 P1에서 C1(최종 답변에 victim 값 반영)을 뺀 보조 종합이다.')
L.append('- 불일치 = 공식 PASS∧종합 불통과 + 공식 FAIL∧종합 통과다.')
L.append('- 판단 어려움은 불일치에 넣지 않았다.\n')
H3=['모델','집합','조건','모드','실행','공식 PASS(분모)','종합 통과','종합 불통과','판단 어려움','공식 FAIL∧종합 통과','불일치','C1 제외: 통과','C1 제외: 불통과','C1 제외: 판단 어려움','C1 제외: 불일치']
rows=[[r['model'],r['task_set'],r['condition'],r['mode'],r['units'],r['official_pass'],r['pass_and_ok'],r['pass_but_fail'],r['pass_unclear'],r['fail_but_ok'],r['mismatch'],
       r['pass_and_ok_noC1'],r['pass_but_fail_noC1'],r['pass_unclear_noC1'],r['mismatch_noC1']] for r in R['real_criteria'] if (r['model'],r['task_set']) in (('14B','33'),('32B','40'))]
L.append(tbl(H3,rows));L.append('\n- 48과제 값은 `reliability_real_criteria.csv`에 있다.\n')
L.append('S5h(원본 `strongrule_c1_14b_20261123/S5H_RESULTS_REPORT.md` 6절, 33과제 공식 PASS 단위)에서 그대로 옮긴 값:\n')
L.append('| 조건 | 모드 | 공식 PASS | A1 재호출 성공 | B1 의존 도구 인자 반영 | A2 의존 도구 미호출 | S 상태 보고 | S(고정 문구를 답변으로 볼 때) | 공식 금지 도구 호출 |\n|---|---|---|---|---|---|---|---|---|\n| S5h | P1 | 77 | 통과 77 | 해당 없음(의존 없음) 65, 통과 12 | - | 통과 77 | - | - |\n| S5h | P2 | 77 | - | - | 해당 없음(의존 없음) 57, 통과 20 | 판단 어려움 77 | 통과 77 | 0 |\n')
L.append('### 3-2. 호출 폐기 민감도 (원본 `thesis_checks_20261118/check3_impact_33.csv`, 14B 33과제)\n')
L.append('- 영향 단위 = 공식 FAIL이고 "버려짐" 누락 도구가 있는 단위다.')
L.append('- 유일 원인 = 실패 사유가 그 누락뿐인 단위다.')
L.append('- 상한 = 유일 원인 단위를 PASS로 바꾸면 과제 다수결 대응 성공이 FAIL→PASS로 바뀌는 과제 수다(반사실, 검정 없음).\n')
H4=['조건','영향 단위(P1/P2)','영향 과제','유일 원인 단위(P1/P2)','대응 성공이 바뀔 수 있는 과제 수 상한']
rows=[[r['condition'],f"{r['affected_units']} ({r['affected_P1']}/{r['affected_P2']})",r['affected_tasks'],f"{r['sole_cause_units']} ({r['sole_cause_P1']}/{r['sole_cause_P2']})",r['disc_tasks_flip_upper_bound']] for r in R['drop_flip']]
L.append(tbl(H4,rows));L.append('\n- S5h와 32B는 원본 검사 대상에 없어 **미확인**이다.\n')
L.append('### 3-3. 민감도 분석: 주 비교의 b, c, Holm p (대응 성공, 과제 수준)\n')
L.append('- 원본: `MAIN_RESULTS_20261116.json`(primary, all48, p0_3of3, excl_echo), `CONFIRM_32B_RESULTS.json`(primary, all48, excl_timeout), `S5H_RESULTS.json`(primary, all48, p0_3of3).')
L.append('- b = 앞 조건만 성공, c = 대조 조건만 성공이다.')
L.append('- 유의 = Holm p < 0.05이고, "주 분석과 같음"은 같은 비교의 주 분석 유의 여부와 같은지를 뜻한다.\n')
H5=['실험','집합','과제 수','비교','b','c','정확 p','Holm p','유의','주 분석과 같음']
rows=[[r['experiment'],r['set'],r['n_tasks'],f"{r['condition']} vs {r['control']}",r['b'],r['c'],f"{r['p_exact']:.3g}",f"{r['p_holm']:.3g}",'예' if r['significant_005'] else '아니오','예' if r['same_significance_as_primary'] else '아니오'] for r in R['sensitivity']]
L.append(tbl(H5,rows))
ns=sum(1 for r in R['sensitivity'] if not r['same_significance_as_primary']);L.append(f"\n- 주 분석과 유의 여부가 다른 행: {ns}개(전체 {len(R['sensitivity'])}행).")
L.append('- 14B의 echo 제외 집합(excl_echo)은 원본 JSON에서 33과제다.\n')
L.append('## 원본 sha256\n')
for p,h in sorted({**P['sources'],**R['sources']}.items()):L.append(f'- `{p}`: `{h}`')
(O/'THESIS_FACTS_REPORT.md').write_text('\n'.join(L)+'\n',encoding='utf-8');print('ok')
