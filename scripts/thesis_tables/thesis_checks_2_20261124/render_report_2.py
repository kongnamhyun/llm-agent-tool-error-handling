"""THESIS_CHECKS_2_REPORT.md 생성(읽기 전용, 이 폴더에만 쓴다)."""
import csv
import json
from pathlib import Path
OUT=Path(__file__).resolve().parent
D=json.loads((OUT/'THESIS_CHECKS_2.json').read_text())
def rows(n):return list(csv.DictReader(open(OUT/n,encoding='utf-8')))
def tbl(h,rs):return '\n'.join(['| '+' | '.join(h)+' |','|'+'---|'*len(h)]+['| '+' | '.join(str(x) for x in r)+' |' for r in rs])
L=[]
A=D['A']['summary']
L.append('# 오프라인 검증 2 보고서 (실패 위치 분해 등)\n')
L.append(f"- 작성: 2026-11-24. 판정 기준 `CHECK_CRITERIA_2.md` sha256 `{D['criteria_sha256']}`. 집계 전에 고정했다.")
L.append(f"- 스크립트 `thesis_checks_2_20261124.py` sha256 `{D['script_sha256'][:16]}…`.")
L.append('- 모델 호출, 네트워크, ToolMaze 수정, 기존 결과 수정은 없다. 수치와 사실만 적는다.\n')

L.append('## A. S2h(11/13) 대 S5h(11/23) P1 응답 차이 쌍 분류\n')
L.append('대상은 기존 S5h 분석에서 "비결정성"으로 분류된 쌍이다. 주 분석 33과제에서 88쌍, 48과제에서 133쌍이다.\n')
LV=['L1 텍스트','L2 폐기 호출','L3 실행','L4 주입 오류 노출','L5 최종 판정']
L.append('### A-1. 가장 깊은 차이 수준별 쌍 수\n')
L.append(tbl(['가장 깊은 수준','33과제 (88쌍)','48과제 (133쌍)'],[[lv,A['primary']['deepest'].get(lv,0),A['all48']['deepest'].get(lv,0)] for lv in LV]))
L.append('\n### A-2. 첫 차이 응답의 유형\n')
FT=['텍스트만 다름','폐기 호출만 다름','실행 호출 다름','호출 유무 다름']
L.append(tbl(['첫 차이 응답 유형','33과제','48과제'],[[f,A['primary']['first_diff_type'].get(f,0),A['all48']['first_diff_type'].get(f,0)] for f in FT]))
L.append('\n### A-3. 첫 차이 유형과 가장 깊은 수준의 교차 (33과제)\n')
L.append(tbl(['첫 차이 유형','가장 깊은 수준','쌍 수'],[k.split(' | ')+[v] for k,v in sorted(A['primary']['cross'].items(),key=lambda kv:-kv[1])]))
L.append('\n### A-4. 플래그 조합 (33과제)\n')
L.append(tbl(['참인 플래그','쌍 수'],[[k,v] for k,v in sorted(A['primary']['flags'].items(),key=lambda kv:-kv[1])]))
L.append('\n### A-5. L4·L5에 해당하는 쌍 (33과제)\n')
p33=rows('a_pairs_33.csv')
L.append(tbl(['과제','rep','첫 차이 응답 번호','첫 차이 유형','플래그','섭동 실행 수 S5h/S2h','PASS S5h/S2h','종료 사유 S5h/S2h'],
             [[r['task_id'],r['rep'],r['first_diff_response'],r['first_diff_type'],r['flags'],f"{r['perturbed_S5h']}/{r['perturbed_S2h']}",f"{r['S5h_pass']}/{r['S2h_pass']}",f"{r['S5h_stop']}/{r['S2h_stop']}"] for r in p33 if r['deepest'] in ('L4 주입 오류 노출','L5 최종 판정')]))
L.append(f"\n- 첫 차이 응답 직전 요청 입력(정규화 비교)이 같은 쌍: 33과제 {A['primary']['inputs_equal']}/88, 48과제 {A['all48']['inputs_equal']}/133.")
L.append(f"- request 1 wire body sha256이 같은 쌍: 33과제 {A['primary']['req1_wire_equal']}/88, 48과제 {A['all48']['req1_wire_equal']}/133.")
L.append(f"- 단위 전 요청의 SDK 인자(messages 제외) 집합이 같은 쌍: 33과제 {A['primary']['settings_equal']}/88, 48과제 {A['all48']['settings_equal']}/133.\n")
L.append('### A-6. 두 실행 사이 같음 확인 표\n')
L.append('원인은 추정하지 않는다. 값이 길면 앞부분만 적었다. 전체 값은 `a_environment.csv`에 있다.\n')
def cut(v,n=70):return (v[:n]+'…') if len(v)>n else v
L.append(tbl(['항목','근거','S2h (11/13)','S5h (11/23)','판정'],[[r['item'],r['source'],cut(r['S2h_1113']).replace('|','/'),cut(r['S5h_1123']).replace('|','/'),r['status']] for r in rows('a_environment.csv')]))

L.append('\n## B. S5h P1 실행기 종료 2단위와 같은 S2h 단위\n')
for f,(u5,u2) in zip(D['B']['facts'],[(D['B']['units'][0],D['B']['units'][1]),(D['B']['units'][2],D['B']['units'][3])]):
    L.append(f"### {f['task_id']} rep{f['rep']} (victim `{f['victim']}`)\n")
    for u in (u5,u2):
        L.append(f"**{u['unit']}**: 종료 사유 `{u['stop_reason']}`, 공식 {'PASS' if u['official_pass'] else 'FAIL'}.\n")
        L.append(tbl(['seq','도구','출처','인자','결과','섭동'],[[z['seq'],z['name'],z['origin'],'`'+json.dumps(z['arguments'],ensure_ascii=False)[:120].replace('|','/')+'`','`'+json.dumps(z['result'],ensure_ascii=False)[:100].replace('|','/')+'`','예' if z['perturbed'] else ''] for z in u['all_executions']]))
        L.append(f"\n- 공식 실패 사유: `{u['failure_reason']}`")
        if u['harness_final']:L.append(f"- 최종 답변(실행기 고정 문구): \"{u['harness_final']}\"")
        else:L.append(f"- 최종 답변(모델): \"{(u['final_answer'] or '(없음)')[:400]}\"")
        L.append('')
    L.append('사실 정리:\n')
    L.append(f"- 같은 오류가 났는가: S2h 단위는 victim을 실행하지 않았다(섭동 실행 {'없음' if f['S2h_first_perturbed'] is None else '있음'}). 그래서 오류를 비교할 수 없다.")
    L.append(f"- S5h의 섭동 오류는 `{f['S5h_first_perturbed']['result']['error']}`이다. 하네스 재시도(같은 인자) 결과는 `{f['S5h_harness_retry']['result']['error']}`이다(섭동 아님).")
    L.append(f"- 모델이 인자를 바꿔 다시 호출했는가: S5h는 모델 재호출 {len(f['S5h_model_recalls'])}회다(실행기 종료). S2h는 victim 호출 자체가 없다.")
    L.append(f"- 최종 판정: S5h {'PASS' if f['S5h_pass'] else 'FAIL'}, S2h {'PASS' if f['S2h_pass'] else 'FAIL'}.\n")

L.append('## C. 실패 위치 분해\n')
L.append('위치 1 = 주입 오류 이전, 2 = 재시도 과정, 3 = 오류 이후이다. 정의는 `CHECK_CRITERIA_2.md` C절에 있다.')
L.append('주 분석 집합은 14B(S5h 포함) 33과제, 32B 40과제다. 32B는 33과제도 함께 낸다.\n')
ut=rows('c_unit_table.csv');tt=rows('c_task_majority_table.csv');dt=rows('c_detail_table.csv')
def ctab(src,sk_map,head):
    out=[]
    for r in src:
        if r['task_set']==sk_map.get(r['model']) or (isinstance(sk_map.get(r['model']),tuple) and r['task_set'] in sk_map[r['model']]):
            out.append([r['model'],r['task_set'],r['condition'],r['mode']]+[r[h] for h in head])
    return out
H=['valid_units','official_fail','loc_1','loc_2','loc_3','loc_판단 어려움']
L.append('### C-1. 단위 수준 (주 분석 집합)\n')
L.append(tbl(['모델','집합','조건','모드','유효 단위','공식 FAIL','위치 1','위치 2','위치 3','판단 어려움'],ctab(ut,{'14B':'33','32B':('40','33')},H)))
L.append('\n### C-2. 과제 다수결 수준 (주 분석 집합)\n')
L.append('14B는 유효 rep 2개 이상, FAIL rep 2개 이상인 과제를 과제 FAIL로 본다. 위치는 FAIL rep 중 2개 이상이 같은 위치일 때 그 위치다. 32B는 rep1로 정한다.\n')
H2=['valid_tasks','task_fail','loc_1','loc_2','loc_3','loc_판단 어려움']
L.append(tbl(['모델','집합','조건','모드','유효 과제','과제 FAIL','위치 1','위치 2','위치 3','판단 어려움'],ctab(tt,{'14B':'33','32B':('40','33')},H2)))
L.append('\n### C-3. 세부 분류 (주 분석 집합, 단위 수)\n')
L.append(tbl(['모델','집합','조건','모드','세부 분류','단위 수'],[[r['model'],r['task_set'],r['condition'],r['mode'],r['detail'],r['units']] for r in dt if (r['model']=='14B' and r['task_set']=='33') or (r['model']=='32B' and r['task_set'] in ('40','33'))]))
L.append('\n### C-4. 위치별 대표 단위 경로 요약\n')
L.append('모드 × 위치마다 주 분석 집합의 해당 단위 중 고정 시드(`20261124|모드|위치`, 32B는 앞에 `32B|`)로 1개를 골랐다. 해당 단위가 없으면 "없음"이다.\n')
for x in D['C']['representatives']:
    if not x.get('unit'):L.append(f"- **{x['model']} {x['mode']} 위치 {x['location']}**: 해당 단위 없음.\n");continue
    L.append(f"**{x['model']} {x['mode']} 위치 {x['location']}**: `{x['unit']}` ({x['detail']}, 모집단 {x['population']}단위). victim `{x['victim']}`.\n")
    L.append(tbl(['seq','도구','출처','인자','결과','섭동'],[[z['seq'],z['tool'],z['origin'],'`'+z['args'][:90].replace('|','/')+'`','`'+z['result'][:90].replace('|','/')+'`','예' if z['perturbed'] else ''] for z in x['path']]))
    L.append(f"\n- 종료 사유 `{x['stop_reason']}`. 최종 답변 앞부분: \"{x['final_answer'][:200].replace(chr(10),' ')}\"")
    L.append(f"- 공식 실패 사유: `{x['failure_reason']}`\n")
L.append('### C-5. 민감도: 48과제\n')
L.append('단위 수준:\n')
L.append(tbl(['모델','조건','모드','유효 단위','공식 FAIL','위치 1','위치 2','위치 3','판단 어려움'],[[r['model'],r['condition'],r['mode']]+[r[h] for h in H] for r in ut if r['task_set']=='48']))
L.append('\n과제 다수결 수준:\n')
L.append(tbl(['모델','조건','모드','유효 과제','과제 FAIL','위치 1','위치 2','위치 3','판단 어려움'],[[r['model'],r['condition'],r['mode']]+[r[h] for h in H2] for r in tt if r['task_set']=='48']))
L.append('\n세부 분류는 `c_detail_table.csv`(task_set=48)에 있다.\n')

L.append('## 기준 적용 중 정한 사항\n')
L.append('- A-6 GPU: `ENVIRONMENT_CHECK.json`의 `gpu_before`는 GPU 4개의 nvidia-smi CSV다(인덱스, UUID, 이름, 메모리). 계획 `server.gpu`(<GPU_UUID>)와 UUID가 같은 행을 골라 이름·UUID·총 메모리를 비교했다. GPU 목록 전체도 비교했다. 처음 실행한 스크립트는 첫 행(GPU 0)을 읽었다. 이를 고친 뒤 다시 실행했고, 다른 항목의 값은 바뀌지 않았다. 드라이버·CUDA 버전은 기록에 없어 `확인 못함`이다.')
L.append('- A-6에 기준 문서 목록 밖의 행 2개를 더했다: 클라이언트 설정(`client.jsonl`), ToolMaze 커밋(계획 `commit`). 기록이 있어 같음 여부만 적었다.')
L.append('- C: 판단 어려움으로 분류된 단위는 주 분석 집합과 48과제 모두 0건이었다.')
L.append('- C: S5h 시험 실행(trial) 4단위는 대상에서 뺐다(기준 0절).\n')
L.append('## 보존 대조\n')
L.append('- 경로 정규화 방식이다. 작업 전 스냅샷은 66,800파일이다. 작업 후 이 폴더 밖에서 없어진 파일 0, 바뀐 파일 0, 새 파일 0이다.\n')
L.append('## 산출물\n')
L.append('- `THESIS_CHECKS_2.json`: 요약, 환경 표, B 원문, C 표, 대표 단위.')
L.append('- `a_pairs_33.csv`, `a_pairs_48.csv`, `a_environment.csv`, `b_facts.csv`.')
L.append('- `c_units.csv`(FAIL 단위별 분류), `c_unit_table.csv`, `c_task_majority_table.csv`, `c_detail_table.csv`, `c_representatives.csv`.')
(OUT/'THESIS_CHECKS_2_REPORT.md').write_text('\n'.join(L)+'\n',encoding='utf-8');print('written',len(L))
