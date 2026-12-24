"""THESIS_TABLES_REPORT.md 생성 (읽기 전용, 이 폴더에만 쓴다). 표마다 마크다운 파일 table*.md도 쓴다."""
import json
from pathlib import Path
OUT=Path(__file__).resolve().parent
D=json.loads((OUT/'THESIS_TABLES.json').read_text())
def f(v,n=2):
    if v is None:return '-'
    if isinstance(v,str):return v
    return f'{v:.{n}f}' if isinstance(v,float) else str(v)
def tbl(h,rs):return '\n'.join(['| '+' | '.join(h)+' |','|'+'---|'*len(h)]+['| '+' | '.join(str(x) for x in r)+' |' for r in rs])
def ms(r,k,n=2):return f"{f(r[k+'_mean'],n)} ± {f(r[k+'_sd'],n)}"
S=D['sources']
def srcline(*names):
    return '\n'.join(f"- 원본: `{p}` (sha256 `{h}`)" for p,h in S.items() if any(p.endswith(n) for n in names))
L=['# 논문 표 데이터 보고서 (오프라인, 2026-11-24)\n',
   f"- 집계 기준 `TABLE_CRITERIA.md` sha256 `{D['criteria_sha256']}`. 데이터 집계 전에 고정했다.",
   f"- 스크립트 `thesis_tables_20261124.py` sha256 `{D['script_sha256'][:16]}…`.",
   '- 모델 호출(로컬·Gemini)은 없다. 수치와 사실만 적는다.',
   '- 중단한 작업의 상태는 `STOPPED_WORK_STATUS.md`에 따로 적었다.\n']

# ---- 작업 1
L.append('## 작업 1. 추가 호출 비용 표 (RQ3)\n')
L.append('- 단위: 실행 단위 평균 ± 표본 표준편차다.')
L.append('- 모델 요청 = SDK 호출 수다.')
L.append('- 실행(모델) = 모델이 제안해 실행된 호출, 재시도 = 하네스 자동 재시도, 폐기 = 실행되지 않은 둘째 이후 제안 호출이다.')
L.append('- 이후 구간의 기준점은 첫 섭동 실행이다.')
L.append('  - 모델 요청은 오류 호출을 만든 요청을 넣지 않는다.')
L.append('  - 도구 실행은 **최초 오류 호출을 포함한다.**')
L.append('  - 섭동 실행이 없는 단위는 이 구간 평균에서 빠진다. 그 n은 "이후 n" 열에 있다.')
L.append(f"- 도구 실행 합계(실행+재시도)와 `executed.jsonl` 줄 수가 다른 단위: {len(D['exec_count_mismatch_units'])}개.")
L.append('- 토큰 null 단위: 0개.')
L.append('- 무효 단위 제외 수는 CSV `invalid_excluded` 열에 있다(33·40과제에서 모두 0).\n')
H=['모델','조건','모드','n','모델 요청','실행(모델)','재시도','폐기','입력 토큰','출력 토큰','시간(초)','이후 모델 요청','이후 도구 실행','이후 n']
def crow(r):return [r['model'],r['condition'],r['mode'],r['units'],ms(r,'model_requests'),ms(r,'model_exec_calls'),ms(r,'harness_retries'),ms(r,'dropped_calls'),
                    ms(r,'input_tokens',0),ms(r,'output_tokens',0),ms(r,'elapsed_sec'),ms(r,'after_model_requests'),ms(r,'after_tool_exec'),r['after_model_requests_n']]
for scope in ('전체 실행','주입 오류 노출 실행','공식 PASS 실행'):
    rows=[crow(r) for r in D['cost'] if r['scope']==scope and r['task_set'] in ('33','40')]
    L.append(f'### 1-{("전체 실행","주입 오류 노출 실행","공식 PASS 실행").index(scope)+1}. {scope} (14B 33과제 × 3회, 32B 40과제 × 1회)\n')
    t=tbl(H,rows);L.append(t);L.append('')
    (OUT/f"table_cost_{['all','exposed','pass'][('전체 실행','주입 오류 노출 실행','공식 PASS 실행').index(scope)]}.md").write_text(f'# 비용: {scope}\n\n'+t+'\n')
L.append('- 48과제 민감도 값은 `cost_by_condition_mode.csv`(task_set=48)에 같은 열로 있다.')
L.append('- 이후 구간의 모델 제안 실행과 하네스 재시도 분리값도 같은 CSV에 있다(`after_model_exec`, `after_harness_retries`).\n')
L.append('### 1-4. 대응 성공 1건당 비용 (보조)\n')
L.append('- 대응 성공 1건 = 같은 조건·과제·rep에서 P1·P2 모두 공식 PASS인 쌍이다.')
L.append('- 분자는 유효 P1·P2 단위 전체(실패 포함)의 비용 합이다. 분모가 0이면 "계산 불가"다.\n')
HP=['모델','조건','집합','P1·P2 단위','성공 쌍','모델 요청/성공','도구 실행/성공','입력 토큰/성공','출력 토큰/성공','시간(초)/성공']
rows=[[r['model'],r['condition'],r['task_set'],r['units_P1P2'],r['success_pairs']]+[f(r[k+'_per_success'],1) for k in ('model_requests','tool_exec_total','input_tokens','output_tokens','elapsed_sec')] for r in D['cost_per_success']]
t=tbl(HP,rows);L.append(t);(OUT/'table_cost_per_success.md').write_text('# 대응 성공 1건당 비용\n\n'+t+'\n')
L.append('\n'+srcline('ANALYSIS_UNITS_20261116.json','ANALYSIS_UNITS_S5H.json','ANALYSIS_UNITS_32B.json'))
L.append('- 단위별 원시 기록: 각 실험 폴더의 `requests.jsonl`, `responses.jsonl`, `CALL_LEDGER.json`, `executed.jsonl`, `RUN.json`.\n')

# ---- 작업 2
L.append('## 작업 2. Ⅴ장 핵심 표\n')
L.append(f"- 원본 값과 단위 기록 재계산 값의 차이: {len(D['diffs'])}건이다(k, n, 비율, Wilson 구간).")
L.append('- Wilson 값은 `check4_rates_wilson.csv`가 유효숫자 6자리로 저장해서 1e-5 이내 차이는 같은 값으로 봤다(기준 적용 중 정한 사항).\n')
L.append('### 표 1. 조건별 대응 성과 (14B, 주 분석 33과제, 과제 다수결: 3회 중 2회 이상)\n')
H1=['조건','P1 PASS','P2 PASS','대응 성공','대응 성공 Wilson 95%']
def cell(r,lab):return f"{r[lab+'_k']}/{r[lab+'_n']} ({r[lab+'_rate']:.3f})"
rows=[[r['condition'],cell(r,'P1_PASS'),cell(r,'P2_PASS'),cell(r,'disc'),f"[{r['disc_wilson_lo']:.3f}, {r['disc_wilson_hi']:.3f}]"] for r in D['table1']]
t=tbl(H1,rows);L.append(t);(OUT/'table1_condition_performance_33.md').write_text('# 표 1\n\n'+t+'\n')
L.append('\n- P1·P2 PASS의 Wilson 구간은 `table1_condition_performance_33.csv`에 있다.')
L.append(srcline('MAIN_RESULTS_20261116.json','S5H_RESULTS.json','check4_rates_wilson.csv')+'\n')
L.append('### 표 2. 2×2 구성 요소 비교 (14B, 33과제)\n')
H2=['조건','재시도 규칙','프롬프트','대응 성공','P1 PASS','P2 PASS','P1 FAIL 위치 1/2/3','P2 FAIL 위치 1/2/3','평균 모델 요청 P1','평균 모델 요청 P2']
rows=[[r['condition'],r['retry_rule'],r['prompt'],f"{r['disc_k']}/33 ({r['disc_rate']:.3f})",f"{r['P1_PASS_rate']:.3f}",f"{r['P2_PASS_rate']:.3f}",
       f"{r['P1_loc1']}/{r['P1_loc2']}/{r['P1_loc3']} (FAIL {r['P1_fail_units']})",f"{r['P2_loc1']}/{r['P2_loc2']}/{r['P2_loc3']} (FAIL {r['P2_fail_units']})",
       f"{r['P1_mean_model_requests']:.2f} ± {r['P1_sd_model_requests']:.2f}",f"{r['P2_mean_model_requests']:.2f} ± {r['P2_sd_model_requests']:.2f}"] for r in D['table2']]
t=tbl(H2,rows);L.append(t);(OUT/'table2_two_by_two_33.md').write_text('# 표 2\n\n'+t+'\n')
L.append('\n- 실패 위치는 실행 단위 수다(조건·모드별 99실행 중 공식 FAIL 단위).')
L.append('  - 위치 1 = 주입 오류 이전, 2 = 재시도 과정, 3 = 오류 이후다. 판단 어려움은 모두 0이다.')
L.append('- 평균 모델 요청은 작업 1의 전체 실행 값이다.')
L.append(srcline('c_unit_table.csv')+'\n')
L.append('### 표 3. 실패 위치 (실행 단위: 14B는 조건·모드별 33과제 × 3회 = 99실행, 32B는 40실행)\n')
H3=['모델','과제 집합','조건','모드','유효 실행','공식 FAIL','위치 1(이전)','위치 2(재시도 과정)','위치 3(이후)','판단 어려움']
rows=[[r['model'],r['task_set'],r['condition'],r['mode'],r['valid_units'],r['official_fail'],r['loc_1'],r['loc_2'],r['loc_3'],r['loc_판단 어려움']] for r in D['table3_units']]
t=tbl(H3,rows);L.append(t);(OUT/'table3_failure_location_units.md').write_text('# 표 3 (실행 단위)\n\n'+t+'\n')
L.append('\n과제 다수결 수준(보조):\n')
H3b=['모델','과제 집합','조건','모드','유효 과제','과제 FAIL','위치 1','위치 2','위치 3','판단 어려움']
rows=[[r['model'],r['task_set'],r['condition'],r['mode'],r['valid_tasks'],r['task_fail'],r['loc_1'],r['loc_2'],r['loc_3'],r['loc_판단 어려움']] for r in D['table3_task']]
t=tbl(H3b,rows);L.append(t);(OUT/'table3_failure_location_task_majority.md').write_text('# 표 3 (과제 다수결)\n\n'+t+'\n')
L.append('\n'+srcline('c_unit_table.csv','c_task_majority_table.csv')+'\n')
L.append('### 표 4. 32B 보조 표 (40과제, rep1 1회)\n')
H4=['조건','P1 PASS','P2 PASS','대응 성공','대응 성공 부트스트랩 95%','대응 성공 Wilson 95%']
rows=[[r['condition'],cell(r,'P1_PASS'),cell(r,'P2_PASS'),cell(r,'disc'),f"[{r['disc_bootstrap_lo']:.3f}, {r['disc_bootstrap_hi']:.3f}]",f"[{r['disc_wilson_lo']:.3f}, {r['disc_wilson_hi']:.3f}]"] for r in D['table4']]
t=tbl(H4,rows);L.append(t);(OUT/'table4_32b_40.md').write_text('# 표 4\n\n'+t+'\n')
L.append('\n'+srcline('CONFIRM_32B_RESULTS.json','check4_rates_wilson.csv')+'\n')
L.append('## 기준 적용 중 정한 사항\n')
L.append('- Wilson 비교 허용 오차를 1e-5로 두었다. 원본 CSV의 유효숫자 6자리 반올림 때문이다. 처음 실행에서 이 반올림 차이만 36건 나왔고, k·n·비율 차이는 0건이었다.')
L.append('- 비용 표의 모델 요청 수(SDK 호출 수)는 S5H_RESULTS.json의 `model_calls`(오류 없는 응답 수)와 같은 값이었다(S5h·S2h·S0a, 33과제). 오류 응답이 없기 때문이다.')
(OUT/'THESIS_TABLES_REPORT.md').write_text('\n'.join(L)+'\n',encoding='utf-8');print('written')
