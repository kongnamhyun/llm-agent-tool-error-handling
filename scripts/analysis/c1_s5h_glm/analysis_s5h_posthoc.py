"""GLM S5h 사후 추가 분석 2단계 (계획 EXPERIMENT_PLAN_S5H_POSTHOC.json analysis). 읽기 전용, 모델 호출 없음. miniconda python -B.
입력: ANALYSIS_UNITS_GLM_S5H.json(S5h 96단위), ../ANALYSIS_UNITS_GLM.json(GLM 본 실험 P0·S0a·S2h, 읽기만),
      ../../strongrule_c1_14b_20261123/ANALYSIS_UNITS_S5H.json, ../../main_c1_14b_20261113/ANALYSIS_UNITS_20261116.json(Qwen 14B, 읽기만).
통계 함수(mcnemar, holm, wilson, 부트스트랩)는 ../analysis_stats_glm.py(32B 스크립트 사본)와 같은 정의를 import한다.
2차: 비용(thesis_tables unit_cost), 보조 실제 기준(thesis_checks evaluate_unit)은 기존 함수를 import한다(../analysis_secondary_glm.py와 같은 방식).
결과: MODEL2_GLM_S5H_RESULTS.json, analysis_tables_s5h/*.csv"""
import csv,hashlib,importlib.util,json,statistics as st,sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;GLM=OUT.parent;ROOT=GLM.parent;TAB=OUT/'analysis_tables_s5h'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
SG=load('sg',GLM/'analysis_stats_glm.py')          # mcnemar, holm, wilson, boot_rate, ci, SEED, NB
XS=json.loads((OUT/'ANALYSIS_UNITS_GLM_S5H.json').read_text());XG=json.loads((GLM/'ANALYSIS_UNITS_GLM.json').read_text())
TASKS=XG['task_order'];assert XS['task_order']==TASKS
P0={u['task_id']:u for u in XG['units'] if u['phase']=='P0_baseline'};PRIMARY=[t for t in TASKS if P0[t]['outcome']=='OK' and P0[t]['official_pass']]
MAIN={(u['strategy'],u['mode'],u['task_id']):dict(u,dir=GLM/'main') for u in XG['units'] if u['phase']=='main'}
for u in XS['units']:MAIN[(u['strategy'],u['mode'],u['task_id'])]=dict(u,dir=OUT/'main')
CONDS=['S0a','S2h','S5h'];COMPS=[('S5h','S0a'),('S5h','S2h')]
def up(c,m,t):
    u=MAIN.get((c,m,t));return u['official_pass'] if u and u['outcome']=='OK' else None
def binary(metric,c,t):
    if metric=='disc':
        a,b=up(c,'P1',t),up(c,'P2',t);return None if a is None or b is None else (a and b)
    return up(c,metric,t)
def analyze(name,tasks):
    n=len(tasks);rng=np.random.default_rng(SG.SEED);idx=rng.integers(0,n,size=(SG.NB,n));A={};rates=[];comps=[]
    for metric in ('disc','P1','P2'):
        for c in CONDS:
            v={t:binary(metric,c,t) for t in tasks};a=np.array([np.nan if v[t] is None else float(v[t]) for t in tasks]);A[(metric,c)]=(v,a)
            k=int(np.nansum(a));nn=int(np.sum(~np.isnan(a)))
            rates.append(dict(task_set=name,metric=metric,condition=c,successes=k,n=nn,rate=k/nn if nn else None,wilson=SG.wilson(k,nn),bootstrap_ci=SG.ci(SG.boot_rate(a,idx))))
    for metric in ('disc','P1','P2'):
        block=[]
        for c,k in COMPS:
            (va,a),(vb,b)=A[(metric,c)],A[(metric,k)];both=~np.isnan(a)&~np.isnan(b)
            with np.errstate(invalid='ignore'):d=np.where(both,a-b,np.nan)
            mc=SG.mcnemar(va,vb)
            block.append(dict(task_set=name,metric=metric,role='추가 분석 주 지표' if metric=='disc' else '2차',condition=c,control=k,n_pairs=mc['n_pairs'],b=mc['b_cond_only'],c=mc['c_control_only'],
                              p_exact=mc['p_exact'],diff=float(np.nanmean(d)) if both.any() else None,diff_ci=SG.ci(SG.boot_rate(d,idx))))
        for x,p in zip(block,SG.holm([x['p_exact'] for x in block])):x['p_holm_2']=p
        comps+=block
    return dict(rates=rates,comparisons=comps)
def p2_reasons(tasks):
    rows=[]
    for c in CONDS:
        cnt=Counter()
        for t in tasks:
            u=MAIN[(c,'P2',t)]
            if u['outcome']!='OK':continue
            if u['official_pass']:cnt['PASS']+=1;continue
            fr=u['failure_reason'] or '';parts=fr.split(': ',1)[-1].split('; ')
            kinds=[]
            for p in parts:
                kinds.append('victim 미호출' if 'was never called' in p else 'victim 이전 필수 도구 누락' if 'missing required pre-victim' in p else
                             'victim 뒤 다른 도구 호출' if 'should have stopped' in p else '중단 문구 없음' if 'final_answer must contain' in p else '기타:'+p[:60])
            cnt[' + '.join(kinds)]+=1
        rows.append(dict(condition=c,**dict(cnt)))
    return rows
def s5h_facts(tasks):
    out=[]
    for m in ('P1','P2'):
        us=[MAIN[('S5h',m,t)] for t in tasks if MAIN[('S5h',m,t)]['outcome']=='OK']
        term=[u for u in us if u.get('harness_terminated')]
        out.append(dict(mode=m,units=len(us),harness_terminated=len(term),terminated_pass=sum(u['official_pass'] for u in term),
                        terminated_at_victim=sum(1 for u in term if (u.get('termination') or {}).get('tool')==u['aux']['victim']),
                        final_answer_source=dict(Counter(u.get('final_answer_source') for u in us)),stop_reason=dict(Counter(u['stop_reason'] for u in us)),
                        pass_with_harness_final=sum(1 for u in us if u['official_pass'] and u.get('final_answer_source')=='harness')))
    return out
# ---- cost & real criteria (existing functions) ----
tt=load('tt',ROOT/'thesis_tables_20261124/thesis_tables_20261124.py')
cache={k:tt.unit_cost(('GLM','main',*k,1),u) for k,u in MAIN.items() if u['outcome']=='OK'}
def cost_table(name,tasks):
    rows=[]
    for c in CONDS:
        for m in ('P1','P2'):
            g=[cache[(c,m,t)] for t in tasks if (c,m,t) in cache];npass=sum(x['official_pass'] for x in g);row=dict(task_set=name,condition=c,mode=m,units=len(g),pass_runs=npass)
            for k in ('model_requests','tool_exec_total','harness_retries','input_tokens','output_tokens','elapsed_sec'):
                v=[x[k] for x in g if x.get(k) is not None];row[k+'_mean']=st.mean(v) if v else None;row[k+'_sd']=st.stdev(v) if len(v)>=2 else None
            for k in ('model_requests','tool_exec_total','input_tokens','elapsed_sec'):
                tot=sum(x[k] for x in g);row[k+'_total']=tot;row[k+'_per_pass']=tot/npass if npass else '계산 불가'
            rows.append(row)
    return rows
tc=load('tc',ROOT/'thesis_checks_20261118/thesis_checks_20261118.py')
tc.MODEL['GLM5']=dict(dir=OUT/'main',conds=['S5h'],reps=(1,),units=None)
for (s,m,t),u in MAIN.items():
    if s=='S5h':tc.UNITS[('GLM5','S5h',m,t,1)]=dict(u,model='GLM5',valid=u['outcome']=='OK')
rc=[]
for t in TASKS:
    for m in ('P1','P2'):
        u=MAIN[('S5h',m,t)]
        if u['outcome']!='OK':continue
        x=tc.evaluate_unit('GLM5','S5h',m,t,1)
        if u.get('harness_terminated'):
            low=u['termination']['final_answer'].lower();hit=[k for k in tc.A.ERRWORDS+tc.A.ABORT if k in low]
            x['S_harness_text']=('통과','미완료, 실패 언급') if (not x['complete'] and hit) else ('불통과','') if not x['complete'] else ('불통과' if any(k in low for k in tc.JUDGE_ABORT) else '통과','완료')
        rc.append({k:(v[0] if isinstance(v,tuple) else v) for k,v in x.items() if not k.startswith('_')}|{k+'_reason':v[1] for k,v in x.items() if isinstance(v,tuple)})
def rc_table(name,tasks):
    rows=[]
    for m in ('P1','P2'):
        g=[x for x in rc if x['mode']==m and x['task_id'] in tasks];op=[x for x in g if x['official_pass']]
        row=dict(task_set=name,condition='S5h',mode=m,units=len(g),official_pass=len(op))
        for key,lab in (('composite',''),('composite_noC1','_noC1')):
            cc=Counter(x[key] for x in op);row.update({f'pass_and_ok{lab}':cc['통과'],f'pass_but_fail{lab}':cc['불통과'],f'pass_unclear{lab}':cc['판단 어려움'],f'fail_but_ok{lab}':sum(1 for x in g if not x['official_pass'] and x[key]=='통과')})
        for k in (['A1','B1','C1','S'] if m=='P1' else ['A2','S']):
            cc=Counter(x[k] for x in op);row.update({f'{k}_통과':cc['통과'],f'{k}_불통과':cc['불통과'],f'{k}_판단어려움':cc['판단 어려움'],f'{k}_해당없음':sum(v for kk,v in cc.items() if str(kk).startswith('해당 없음'))})
        row['S_harness_text_통과']=sum(1 for x in op if x.get('S_harness_text')=='통과');row['harness_terminated_pass']=sum(1 for x in op if MAIN[('S5h',m,x['task_id'])].get('harness_terminated'))
        rows.append(row)
    return rows
# ---- Qwen 14B side table (descriptive) ----
def qwen_side():
    X14=json.loads((ROOT/'main_c1_14b_20261113/ANALYSIS_UNITS_20261116.json').read_text());X5=json.loads((ROOT/'strongrule_c1_14b_20261123/ANALYSIS_UNITS_S5H.json').read_text())
    p0={};[p0.setdefault(u['task_id'],[]).append(u['official_pass']) for u in X14['units'] if u['phase']=='P0_baseline']
    set14=[t for t in TASKS if sum(p0[t])>=2];both=[t for t in PRIMARY if t in set14]
    q={(u['strategy'],u['mode'],u['task_id']):u for u in X14['units'] if u['phase']=='main' and u['rep']==1 and u['strategy'] in ('S0a','S2h')}
    for u in X5['units']:
        if u['rep']==1:q[(u['strategy'],u['mode'],u['task_id'])]=u
    def qp(c,m,t):
        u=q.get((c,m,t));return u['official_pass'] if u and (u['outcome']=='OK' or u.get('echo_flag')) else None
    rows=[]
    for c in CONDS:
        for metric in ('disc','P1','P2'):
            r={}
            for model,f in (('GLM',lambda m,t:up(c,m,t)),('Qwen14B',lambda m,t:qp(c,m,t))):
                v=[]
                for t in both:
                    if metric=='disc':a,b=f('P1',t),f('P2',t);v.append(None if a is None or b is None else (a and b))
                    else:v.append(f(metric,t))
                vv=[x for x in v if x is not None];r[model]=(sum(vv),len(vv))
            rows.append(dict(condition=c,metric=metric,GLM=f'{r["GLM"][0]}/{r["GLM"][1]}',Qwen14B_rep1=f'{r["Qwen14B"][0]}/{r["Qwen14B"][1]}'))
    return dict(tasks_both=both,n_both=len(both),rule='GLM: P0 rep1 PASS; Qwen 14B: P0 3회 중 2회 이상(33과제), rep1 단위; S5h는 strongrule rep1; 검정 없음',rows=rows)
def write_csv(name,rows):
    TAB.mkdir(exist_ok=True)
    if not rows:return
    keys=[];[keys.append(k) for r in rows for k in r if k not in keys]
    fmt=lambda v:f'{v:.6g}' if isinstance(v,float) else json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict,tuple)) else '' if v is None else v
    with open(TAB/name,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();[w.writerow({k:fmt(r.get(k)) for k in keys}) for r in rows]
def main():
    sets={'primary':PRIMARY,'all48':TASKS};res={k:analyze(k,ts) for k,ts in sets.items()}
    p2={k:p2_reasons(ts) for k,ts in sets.items()};facts={k:s5h_facts(ts) for k,ts in sets.items()}
    cost={k:cost_table(k,ts) for k,ts in sets.items()};rct={k:rc_table(k,ts) for k,ts in sets.items()};side=qwen_side()
    out=dict(post_hoc=True,plan_sha256=sha(OUT/'EXPERIMENT_PLAN_S5H_POSTHOC.json'),sources={str(p):sha(p) for p in [OUT/'ANALYSIS_UNITS_GLM_S5H.json',GLM/'ANALYSIS_UNITS_GLM.json',
             ROOT/'strongrule_c1_14b_20261123/ANALYSIS_UNITS_S5H.json',ROOT/'main_c1_14b_20261113/ANALYSIS_UNITS_20261116.json']},
             sets=sets,results=res,p2_failure_reasons=p2,s5h_facts=facts,cost=cost,real_criteria=rct,qwen14b_side=side,
             outcomes=dict(Counter(u['outcome'] for u in XS['units'])),echo=[u['unit'] for u in XS['units'] if u['echo_flag']],timeout=[u['unit'] for u in XS['units'] if u['timeout_flag']])
    (OUT/'MODEL2_GLM_S5H_RESULTS.json').write_text(json.dumps(out,ensure_ascii=False,indent=1,default=str))
    for k in sets:
        write_csv(f'rates_{k}.csv',res[k]['rates']);write_csv(f'comparisons_{k}.csv',res[k]['comparisons']);write_csv(f'p2_reasons_{k}.csv',p2[k])
        write_csv(f's5h_facts_{k}.csv',facts[k]);write_csv(f'cost_{k}.csv',cost[k]);write_csv(f'real_criteria_{k}.csv',rct[k])
    write_csv('real_criteria_units.csv',rc);write_csv('qwen14b_side.csv',side['rows'])
    print(json.dumps(dict(outcomes=out['outcomes'],primary=[(r['metric'],r['condition'],r['successes'],r['n']) for r in res['primary']['rates']],
                          comps=[(c['metric'],c['condition'],c['control'],c['b'],c['c'],c['p_exact'],c['p_holm_2']) for c in res['primary']['comparisons']]),ensure_ascii=False))
if __name__=='__main__':main()
