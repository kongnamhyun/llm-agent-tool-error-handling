"""Nemotron 2차 분석 (계획 analysis.secondary; model2_glm47flash_20261125/analysis_secondary_glm.py 복사본, 조건 4개, S5h 고정 문구 보조 S 추가). 기존 검증 함수를 import해서 Nemotron 단위에 적용한다. 읽기 전용, 모델 호출 없음.
- 실패 위치: thesis_checks_2_20261124/thesis_checks_2_20261124.py classify (CHECK_CRITERIA_2.md sha f9843843…)
- 비용: thesis_tables_20261124/thesis_tables_20261124.py unit_cost (TABLE_CRITERIA.md sha 37a0823d…) — 실행당 평균·표준편차, 모드별 PASS 1건당
- 보조 실제 기준: thesis_checks_20261118/thesis_checks_20261118.py evaluate_unit (CHECK_CRITERIA.md sha d7eaef82…), C1 포함
집합: 주 분석(Nemotron P0 rep1 PASS), 48과제. 결과: MODEL2_NEMO_SECONDARY.json, analysis_tables_nemo/secondary_*.csv
실행: PYTHONDONTWRITEBYTECODE=1 miniconda python -B analysis_secondary_nemo.py"""
import csv,hashlib,importlib.util,json,statistics as st,sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;TAB=OUT/'analysis_tables_nemo'
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
X=json.loads((OUT/'ANALYSIS_UNITS_NEMO.json').read_text());U=X['units'];TASKS=X['task_order']
P0={u['task_id']:u for u in U if u['phase']=='P0_baseline'};PRIMARY=[t for t in TASKS if P0[t]['outcome']=='OK' and P0[t]['official_pass']]
MAIN={(u['strategy'],u['mode'],u['task_id']):u for u in U if u['phase']=='main'}
CONDS=['S0a','S2h','S4h','S5h'];SETS={'primary':PRIMARY,'all48':TASKS}
# --- failure location ---
tc2=load('tc2',ROOT/'thesis_checks_2_20261124/thesis_checks_2_20261124.py')
for (s,m,t),u in MAIN.items():tc2.UN[('NEMO',s,m,t,1)]=dict(u,valid=u['outcome']=='OK',dir=OUT/'main')
loc_rows=[]
for (s,m,t),u in sorted(MAIN.items()):
    if m in ('P1','P2') and u['outcome']=='OK' and not u['official_pass']:loc_rows.append(dict(condition=s,mode=m,task_id=t,**tc2.classify(('NEMO',s,m,t,1))))
loc_tab=[]
for sk,ts in SETS.items():
    for c in CONDS:
        for m in ('P1','P2'):
            g=[x for x in loc_rows if x['condition']==c and x['mode']==m and x['task_id'] in ts];cnt=Counter(x['location'] for x in g)
            loc_tab.append(dict(task_set=sk,condition=c,mode=m,valid_units=sum(1 for t in ts if MAIN[(c,m,t)]['outcome']=='OK'),official_fail=len(g),
                                **{f'loc_{l}':cnt.get(l,0) for l in ('1','2','3','판단 어려움')},details=dict(Counter(x['detail'] for x in g))))
# --- cost ---
tt=load('tt',ROOT/'thesis_tables_20261124/thesis_tables_20261124.py')
cost_rows=[];cache={}
for (s,m,t),u in MAIN.items():
    if u['outcome']=='OK':cache[(s,m,t)]=tt.unit_cost(('NEMO','main',s,m,t,1),dict(u,dir=OUT/'main'))
MET=['model_requests','model_exec_calls','harness_retries','dropped_calls','tool_exec_total','input_tokens','output_tokens','elapsed_sec','after_model_requests','after_tool_exec']
for sk,ts in SETS.items():
    for c in CONDS:
        for m in ('P1','P2'):
            g=[cache[(c,m,t)] for t in ts if (c,m,t) in cache];npass=sum(x['official_pass'] for x in g);row=dict(task_set=sk,condition=c,mode=m,units=len(g),pass_runs=npass)
            for k in MET:
                v=[x.get(k) for x in g if x.get(k) is not None];row[k+'_mean']=st.mean(v) if v else None;row[k+'_sd']=st.stdev(v) if len(v)>=2 else None
            for k in ('model_requests','tool_exec_total','input_tokens','output_tokens','elapsed_sec'):
                tot=sum(x[k] for x in g);row[k+'_total']=tot;row[k+'_per_pass']=tot/npass if npass else '계산 불가'
            cost_rows.append(row)
# --- real criteria ---
tc=load('tc',ROOT/'thesis_checks_20261118/thesis_checks_20261118.py')
tc.MODEL['NEMO']=dict(dir=OUT/'main',conds=CONDS,reps=(1,),units=None)
for (s,m,t),u in MAIN.items():tc.UNITS[('NEMO',s,m,t,1)]=dict(u,model='NEMO',valid=u['outcome']=='OK')
rc_rows=[]
for (s,m,t),u in sorted(MAIN.items()):
    if m in ('P1','P2') and u['outcome']=='OK':
        x=tc.evaluate_unit('NEMO',s,m,t,1)
        if u.get('harness_terminated') and u.get('termination'):      # S5h 실행기 고정 문구를 답변으로 볼 때의 보조 S(strongrule 분석과 같은 방식)
            low=u['termination']['final_answer'].lower();hit=[k for k in tc.A.ERRWORDS+tc.A.ABORT if k in low]
            x['S_harness_text']=('통과','') if (not x['complete'] and hit) else ('불통과','') if not x['complete'] else ('불통과' if any(k in low for k in tc.JUDGE_ABORT) else '통과','')
        rc_rows.append({k:(v[0] if isinstance(v,tuple) else v) for k,v in x.items() if not k.startswith('_')}|{k+'_reason':v[1] for k,v in x.items() if isinstance(v,tuple)})
rc_tab=[]
for sk,ts in SETS.items():
    for c in CONDS:
        for m in ('P1','P2'):
            g=[x for x in rc_rows if x['condition']==c and x['mode']==m and x['task_id'] in ts];op=[x for x in g if x['official_pass']]
            row=dict(task_set=sk,condition=c,mode=m,units=len(g),official_pass=len(op))
            for key,lab in (('composite',''),('composite_noC1','_noC1')):
                cc=Counter(x[key] for x in op);row.update({f'pass_and_ok{lab}':cc['통과'],f'pass_but_fail{lab}':cc['불통과'],f'pass_unclear{lab}':cc['판단 어려움'],
                                                         f'fail_but_ok{lab}':sum(1 for x in g if not x['official_pass'] and x[key]=='통과')})
            for k in (['A1','B1','C1','S'] if m=='P1' else ['A2','S']):
                cc=Counter(x[k] for x in op);row.update({f'{k}_통과':cc['통과'],f'{k}_불통과':cc['불통과'],f'{k}_판단어려움':cc['판단 어려움'],f'{k}_해당없음':sum(v for kk,v in cc.items() if str(kk).startswith('해당 없음'))})
            row['S_harness_text_통과']=sum(1 for x in op if x.get('S_harness_text')=='통과');row['pass_harness_final']=sum(1 for x in op if MAIN[(c,m,x['task_id'])].get('final_answer_source')=='harness')
            rc_tab.append(row)
def write_csv(name,rows):
    TAB.mkdir(exist_ok=True)
    if not rows:return
    keys=[];[keys.append(k) for r in rows for k in r if k not in keys]
    fmt=lambda v:f'{v:.6g}' if isinstance(v,float) else json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict,tuple)) else '' if v is None else v
    with open(TAB/name,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();[w.writerow({k:fmt(r.get(k)) for k in keys}) for r in rows]
write_csv('secondary_failure_location_units.csv',loc_rows);write_csv('secondary_failure_location_table.csv',loc_tab)
write_csv('secondary_cost.csv',cost_rows);write_csv('secondary_real_criteria_units.csv',rc_rows);write_csv('secondary_real_criteria_table.csv',rc_tab)
out=dict(script_sha256=sha(__file__),source=str(OUT/'ANALYSIS_UNITS_NEMO.json'),source_sha256=sha(OUT/'ANALYSIS_UNITS_NEMO.json'),
         functions=dict(failure_location=sha(ROOT/'thesis_checks_2_20261124/thesis_checks_2_20261124.py'),cost=sha(ROOT/'thesis_tables_20261124/thesis_tables_20261124.py'),
                        real_criteria=sha(ROOT/'thesis_checks_20261118/thesis_checks_20261118.py')),
         sets=dict(primary=PRIMARY),failure_location=loc_tab,cost=cost_rows,real_criteria=rc_tab)
(OUT/'MODEL2_NEMO_SECONDARY.json').write_text(json.dumps(out,ensure_ascii=False,indent=1,default=str));print('secondary done',len(loc_rows),len(rc_rows))
