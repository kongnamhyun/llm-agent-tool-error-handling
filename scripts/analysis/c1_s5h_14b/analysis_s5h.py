"""S5h 분석 2단계 (본 실행 완료 후). 읽기 전용이며 모델·네트워크 호출은 없다. numpy가 있는 인터프리터(miniconda)로 -B를 붙여 실행한다.
입력:
- ANALYSIS_UNITS_S5H.json (1단계)
- main_c1_14b_20261113/ANALYSIS_UNITS_20261116.json (S2h, S0a, P0; 읽기만)
- thesis_checks_20261118 (실제 기준 검사 함수와 S2h·S0a 결과; 읽기만)
방법: 14B 분석 analysis_stats_20261116.py와 같다.
- 과제 수준 다수결: 3회 중 2회 이상, 유효 rep 2회 이상 필요.
- 검정: exact McNemar.
- 부트스트랩: 분석 집합마다 resample 행렬 하나. default_rng(20261113), 10,000회. PRR/RC는 새 rng로 2,000회.
- 구간: Wilson 95%.
비교 2개(S5h vs S2h, S5h vs S0a)는 Holm 보정을 이 두 비교 안에서만 한다. 본실험 비교 묶음과는 별개인 추가 분석이다.
S5H_RESULTS.json과 analysis_tables_s5h/*.csv를 쓴다."""
import csv
import hashlib
import importlib.util
import json
import math
import sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True

OUT=Path('<DATA_DIR>/strongrule_c1_14b_20261123')
M14=OUT.parent/'main_c1_14b_20261113';TC=OUT.parent/'thesis_checks_20261118';REPO=OUT.parent/'ToolMaze'
TAB=OUT/'analysis_tables_s5h'
SEED=20261113;NB=10000;NB_PRR=2000
CONDS=['S5h','S2h','S0a'];COMPS=[('S5h','S2h'),('S5h','S0a')]

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def jsonl(p):
    p=Path(p);return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
def metrics_module():
    spec=importlib.util.spec_from_file_location('toolmaze_metrics',REPO/'evaluation/core/metrics.py');m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m);return m
MC=metrics_module()
def mcnemar(a,b):
    ts=[t for t in a if t in b and a[t] is not None and b[t] is not None]
    bb=sum(1 for t in ts if a[t] and not b[t]);cc=sum(1 for t in ts if not a[t] and b[t]);n=bb+cc
    p=1.0 if n==0 else min(1.0,2*sum(math.comb(n,i) for i in range(min(bb,cc)+1))/2**n)
    return dict(n_pairs=len(ts),b_S5h_only=bb,c_control_only=cc,p_exact=p)
def holm(ps):
    m=len(ps);order=sorted(range(m),key=lambda i:ps[i]);adj=[0.0]*m;run=0.0
    for k,i in enumerate(order):run=max(run,min(1.0,(m-k)*ps[i]));adj[i]=run
    return adj
def majority(vals):
    v=[x for x in vals if x is not None];return None if len(v)<2 else sum(v)>=2
def wilson(k,n,z=1.959964):
    if not n:return [None,None]
    p=k/n;d=1+z*z/n;c=p+z*z/(2*n);h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n));return [(c-h)/d,(c+h)/d]
def boot_rate(arr,idx):
    with np.errstate(invalid='ignore'):return np.nanmean(arr[idx],axis=1)
def boot_rep_mean(arr3,idx):
    with np.errstate(invalid='ignore'):return np.nanmean(np.nanmean(arr3[idx],axis=1),axis=1)
def ci(s):
    s=s[~np.isnan(s)];return [float(np.percentile(s,2.5)),float(np.percentile(s,97.5))] if len(s) else [None,None]

# ---------- data ----------
X5=read(OUT/'ANALYSIS_UNITS_S5H.json');X14=read(M14/'ANALYSIS_UNITS_20261116.json')
U={}
for u in X5['units']:u['valid']=u['outcome']=='OK';u['src']='S5H';U[(u['strategy'],u['mode'],u['task_id'],u['rep'])]=u
for u in X14['units']:
    if u['phase']=='main' and u['strategy'] in ('S2h','S0a'):u['valid']=u['outcome']=='OK' or u['echo_flag'];u['src']='14B';U[(u['strategy'],u['mode'],u['task_id'],u['rep'])]=u
P0={(u['task_id'],u['rep']):u for u in X14['units'] if u['phase']=='P0_baseline'}
TASKS=X14['task_order'];assert X5['task_order']==TASKS
p0c={t:sum(P0[(t,r)]['official_pass'] for r in (1,2,3)) for t in TASKS}
SETS=dict(primary=[t for t in TASKS if p0c[t]>=2],all48=list(TASKS),p0_3of3=[t for t in TASKS if p0c[t]==3])
assert len(SETS['primary'])==33
def unit_pass(c,m,t,r):
    u=U.get((c,m,t,r));return u['official_pass'] if u and u['valid'] else None
def binary(metric,c,t,r):
    if metric=='disc':
        a,b=unit_pass(c,'P1',t,r),unit_pass(c,'P2',t,r);return None if a is None or b is None else (a and b)
    return unit_pass(c,metric,t,r)

def analyze(name,tasks):
    n=len(tasks);rng=np.random.default_rng(SEED);idx=rng.integers(0,n,size=(NB,n))
    A={};rates=[]
    for metric in ('disc','P1','P2'):
        for c in CONDS:
            maj={t:majority([binary(metric,c,t,r) for r in (1,2,3)]) for t in tasks}
            a=np.array([np.nan if maj[t] is None else float(maj[t]) for t in tasks])
            a3=np.array([[np.nan if (v:=binary(metric,c,t,r)) is None else float(v) for r in (1,2,3)] for t in tasks]);A[(metric,c)]=(maj,a,a3)
            k=int(np.nansum(a));nn=int(np.sum(~np.isnan(a)))
            with np.errstate(invalid='ignore'):per=[float(np.nanmean(a3[:,j])) for j in range(3)]
            rates.append(dict(task_set=name,metric=metric,condition=c,successes=k,n=nn,missing=int(np.sum(np.isnan(a))),rate=k/nn if nn else None,
                              wilson=wilson(k,nn),bootstrap_ci=ci(boot_rate(a,idx)),per_rep=per,per_rep_mean=float(np.mean(per)),per_rep_mean_ci=ci(boot_rep_mean(a3,idx))))
    comps=[]
    for metric in ('disc','P1','P2'):
        block=[]
        for c,k in COMPS:
            (ma,a,a3),(mb,b,b3)=A[(metric,c)],A[(metric,k)];both=~np.isnan(a)&~np.isnan(b)
            with np.errstate(invalid='ignore'):d=np.where(both,a-b,np.nan);d3=np.where(~np.isnan(a3)&~np.isnan(b3),a3-b3,np.nan)
            block.append(dict(task_set=name,metric=metric,role='추가 분석 주 지표' if metric=='disc' else '2차',condition=c,control=k,**mcnemar(ma,mb),
                              rate_S5h_paired=float(np.mean(a[both])) if both.any() else None,rate_control_paired=float(np.mean(b[both])) if both.any() else None,
                              diff=float(np.nanmean(d)) if both.any() else None,diff_ci=ci(boot_rate(d,idx)),
                              diff_per_rep_mean=float(np.nanmean(np.nanmean(d3,axis=0))),diff_per_rep_mean_ci=ci(boot_rep_mean(d3,idx))))
        for x,p in zip(block,holm([x['p_exact'] for x in block])):x['p_holm_2']=p
        comps+=block
    # 공식 TSR/PRR/RC: 조건·모드·rep마다 계산기 1개, rep 평균
    rows={(c,m,r,t):U[(c,m,t,r)]['metrics_row'] for c in CONDS for m in ('P1','P2') for r in (1,2,3) for t in tasks if U.get((c,m,t,r)) and U[(c,m,t,r)]['valid']}
    def official(c,m,r,ts):
        calc=MC.MetricsCalculator();calc.results=[rows[(c,m,r,t)] for t in ts if (c,m,r,t) in rows]
        return dict(n=len(calc.results),tsr=calc.compute_tsr(m) if calc.results else None,prr=calc.compute_prr(m),rc=calc.compute_rc(m),
                    prr_hits=sum(x['prr_hits'] for x in calc.results),prr_resolved=sum(x['prr_resolved'] for x in calc.results))
    mn=lambda v:(lambda w:float(np.mean(w)) if w else None)([x for x in v if x is not None])
    offpt={(c,m):{k:mn([official(c,m,r,tasks)[k] for r in (1,2,3)]) for k in ('tsr','prr','rc')} for c in CONDS for m in ('P1','P2')}
    rng2=np.random.default_rng(SEED);idx2=rng2.integers(0,n,size=(NB_PRR,n));pr={(c,m):np.full((NB_PRR,2),np.nan) for c in CONDS for m in ('P1','P2')}
    for b in range(NB_PRR):
        ts=[tasks[i] for i in idx2[b]]
        for c in CONDS:
            for m in ('P1','P2'):
                per=[official(c,m,r,ts) for r in (1,2,3)]
                for j,k in enumerate(('prr','rc')):v=mn([p[k] for p in per]);pr[(c,m)][b,j]=np.nan if v is None else v
    off=[dict(task_set=name,condition=c,mode=m,TSR=offpt[(c,m)]['tsr'],PRR=offpt[(c,m)]['prr'],PRR_ci=ci(pr[(c,m)][:,0]),RC=offpt[(c,m)]['rc'],RC_ci=ci(pr[(c,m)][:,1]))
         for c in CONDS for m in ('P1','P2')]
    offc=[]
    for c,k in COMPS:
        for m in ('P1','P2'):
            for j,key in ((0,'prr'),(1,'rc')):
                a_,b_=offpt[(c,m)][key],offpt[(k,m)][key]
                offc.append(dict(task_set=name,metric=key.upper(),mode=m,condition=c,control=k,diff=None if a_ is None or b_ is None else a_-b_,diff_ci=ci(pr[(c,m)][:,j]-pr[(k,m)][:,j])))
    cost=[]
    for c in CONDS:
        for m in ('P1','P2'):
            us=[U[(c,m,t,r)] for t in tasks for r in (1,2,3) if U.get((c,m,t,r)) and U[(c,m,t,r)]['valid']]
            f=lambda k:float(np.mean([u['cost'][k] for u in us]))
            cost.append(dict(task_set=name,condition=c,mode=m,units=len(us),model_calls=f('responses'),tool_calls=f('executed'),harness_retries=f('auto_retries'),
                             input_tokens=f('input_tokens'),output_tokens=f('output_tokens'),elapsed_sec=f('elapsed')))
    return dict(rates=rates,comparisons=comps,official=off,official_comparisons=offc,cost=cost)

# ---------- P1 경로 비교 (S5h vs S2h, 같은 과제·rep) ----------
def responses(d):
    out=[]
    for r in jsonl(d/'responses.jsonl'):
        if 'error' in r:continue
        m=r['response']['choices'][0]['message']
        out.append((m.get('content') or '',[(c['function']['name'],c['function']['arguments']) for c in m.get('tool_calls') or []]))
    return out
def norm_args(calls):
    o=[]
    for n,a in calls:
        try:a=json.loads(a)
        except Exception:pass
        o.append((n,a))
    return o
def udir(u):
    base=OUT if u['src']=='S5H' else M14
    return base/u['strategy']/u['mode']/f"rep{u['rep']}"/'runs'/u['task_id']
def p1_path(tasks):
    rows=[]
    for t in tasks:
        for r in (1,2,3):
            a,b=U.get(('S5h','P1',t,r)),U.get(('S2h','P1',t,r))
            if not(a and b and a['valid'] and b['valid']):rows.append(dict(task_id=t,rep=r,category='비교 불가(무효 단위)'));continue
            ra=[(c,norm_args(k)) for c,k in responses(udir(a))];rb=[(c,norm_args(k)) for c,k in responses(udir(b))]
            k=next((i for i in range(min(len(ra),len(rb))) if ra[i]!=rb[i]),None)
            if k is None and len(ra)==len(rb):cat='모델 응답 동일'
            elif k is None:cat='경로 차이(S5h 실행기 종료)' if a['harness_terminated'] and len(ra)<len(rb) else '응답 수만 다름(기타)'
            else:cat='비결정성(같은 입력에서 다른 응답)'
            exa=[(e['name'],e['arguments'],e['result']) for e in jsonl(udir(a)/'executed.jsonl')];exb=[(e['name'],e['arguments'],e['result']) for e in jsonl(udir(b)/'executed.jsonl')]
            rows.append(dict(task_id=t,rep=r,category=cat,first_diff_response=k,responses_S5h=len(ra),responses_S2h=len(rb),executed_calls_identical=exa==exb,S5h_pass=a['official_pass'],S2h_pass=b['official_pass'],
                             same_verdict=a['official_pass']==b['official_pass'],S5h_terminated=a['harness_terminated'],
                             S5h_terminated_tool=(a.get('termination') or {}).get('tool'),victim=a['aux']['victim']))
    return rows
# 비결정성 판정 확인: 첫 다른 응답 직전 요청 입력이 같아야 한다(입력 메시지 정규화 비교)
def inputs_equal(a,b,k):
    def req(u,k):
        q=[x for x in jsonl(udir(u)/'requests.jsonl')];ok=[x for x in q if x['request_index']==k+1]
        return ok[0]['request'] if ok else None
    def norm(req):
        if req is None:return None
        ids={};o=[]
        for m in req['messages']:
            if m.get('role')=='assistant':o.append(('a',m.get('content') or '',[(c['function']['name'],json.loads(c['function']['arguments'] or '{}')) for c in m.get('tool_calls') or []]))
            elif m.get('role')=='tool':o.append(('t',m.get('name'),m.get('content')))
            else:o.append((m.get('role'),m.get('content')))
        return o,{k:v for k,v in req.items() if k!='messages'}
    return norm(req(a,k))==norm(req(b,k))

# ---------- P2 분석 ----------
def p2_rows(tasks):
    rows=[]
    for t in tasks:
        for r in (1,2,3):
            u=U.get(('S5h','P2',t,r))
            if not(u and u['valid']):continue
            ax=u['aux'];term=u.get('termination') or {}
            where=('victim에서 종료' if u['harness_terminated'] and term.get('tool')==ax['victim'] else 'victim이 아닌 도구에서 종료' if u['harness_terminated'] else '종료 없음')
            s2=U.get(('S2h','P2',t,r))
            rows.append(dict(task_id=t,rep=r,official_pass=u['official_pass'],failure_reason=u['failure_reason'],harness_terminated=u['harness_terminated'],
                             final_answer_source=u['final_answer_source'],termination_where=where,terminated_tool=term.get('tool'),victim=ax['victim'],
                             victim_called=ax['victim_called'],stop_reason=u['stop_reason'],
                             S2h_next_action_after_failed_retry=(s2['aux']['next_action'] if s2 and s2['valid'] else None),S2h_pass=(s2['official_pass'] if s2 and s2['valid'] else None)))
    return rows

# ---------- 실제 기준 검사 (thesis_checks_20261118 기준 2) ----------
def real_criteria():
    assert sha(TC/'CHECK_CRITERIA.md').startswith('d7eaef82709ace4c')
    spec=importlib.util.spec_from_file_location('thesis_checks',TC/'thesis_checks_20261118.py');tc=importlib.util.module_from_spec(spec);spec.loader.exec_module(tc)
    tc.MODEL['S5h']=dict(dir=OUT,conds=['S5h'],reps=(1,2,3),units=None)
    for (c,m,t,r),u in U.items():
        if c=='S5h':tc.UNITS[('S5h','S5h',m,t,r)]=dict(u,model='S5h')
    rows=[]
    for t in TASKS:
        for r in (1,2,3):
            for m in ('P1','P2'):
                u=U.get(('S5h',m,t,r))
                if not(u and u['valid']):continue
                x=tc.evaluate_unit('S5h','S5h',m,t,r)
                # 보조: 실행기 고정 문구를 최종 답변으로 보고 상태 보고 S를 다시 판정(고정 기준은 모델 작성 답변만 인정 → 판단 어려움)
                if u['harness_terminated']:
                    ft=u['termination']['final_answer'];low=ft.lower()
                    hit=[k for k in tc.A.ERRWORDS+tc.A.ABORT if k in low]
                    x['S_harness_text']=('통과','미완료, 실패 언급: '+', '.join(hit[:4])) if (not x['complete'] and hit) else ('불통과','') if not x['complete'] else ('불통과' if any(k in low for k in tc.JUDGE_ABORT) else '통과','완료 상태')
                rows.append({k:v for k,v in x.items() if not k.startswith('_')})
    thesis=list(csv.DictReader(open(TC/'check2_units.csv',encoding='utf-8')))
    return rows,[r for r in thesis if r['model']=='14B' and r['condition'] in ('S2h','S0a')]

def write_csv(name,rows):
    TAB.mkdir(exist_ok=True)
    if not rows:return
    keys=[];[keys.append(k) for r in rows for k in r if k not in keys]
    fmt=lambda v:f'{v:.6g}' if isinstance(v,float) else json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict,tuple)) else '' if v is None else v
    with open(TAB/name,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();[w.writerow({k:fmt(r.get(k)) for k in keys}) for r in rows]

def main():
    res={k:analyze(k,ts) for k,ts in SETS.items()}
    p1={k:p1_path(ts) for k,ts in SETS.items()}
    for r in p1['all48']:
        if r['category'].startswith('비결정성'):
            a,b=U[('S5h','P1',r['task_id'],r['rep'])],U[('S2h','P1',r['task_id'],r['rep'])];r['inputs_equal_before_first_diff']=inputs_equal(a,b,r['first_diff_response'])
    for k in ('primary','p0_3of3'):
        m={(x['task_id'],x['rep']):x for x in p1['all48']}
        for x in p1[k]:x.update({kk:v for kk,v in m[(x['task_id'],x['rep'])].items() if kk=='inputs_equal_before_first_diff'})
    p2={k:p2_rows(ts) for k,ts in SETS.items()}
    rc,thesis=real_criteria()
    units5=[u for u in X5['units']]
    out=dict(source_s5h=str(OUT/'ANALYSIS_UNITS_S5H.json'),source_s5h_sha256=sha(OUT/'ANALYSIS_UNITS_S5H.json'),source_14b_sha256=sha(M14/'ANALYSIS_UNITS_20261116.json'),
             plan_sha256=sha(OUT/'EXPERIMENT_PLAN_S5H.json'),numpy=np.__version__,metrics_sha256=sha(REPO/'evaluation/core/metrics.py'),sets={k:v for k,v in SETS.items()},
             outcomes=dict(Counter(u['outcome'] for u in units5)),timeout_flagged=[u['unit'] for u in units5 if u['timeout_flag']],echo_flagged=[u['unit'] for u in units5 if u['echo_flag']],
             stop_reasons={m:dict(Counter(u['stop_reason'] for u in units5 if u['mode']==m)) for m in ('P1','P2')},
             results=res,p1_path=p1,p2=p2,real_criteria=rc)
    (OUT/'S5H_RESULTS.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
    for k in SETS:
        write_csv(f'rates_{k}.csv',res[k]['rates']);write_csv(f'comparisons_{k}.csv',res[k]['comparisons']);write_csv(f'official_{k}.csv',res[k]['official'])
        write_csv(f'official_comparisons_{k}.csv',res[k]['official_comparisons']);write_csv(f'cost_{k}.csv',res[k]['cost']);write_csv(f'p1_path_{k}.csv',p1[k]);write_csv(f'p2_{k}.csv',p2[k])
    write_csv('real_criteria_S5h_units.csv',[{k:(v[0] if isinstance(v,tuple) else v) for k,v in x.items()}|{k+'_reason':v[1] for k,v in x.items() if isinstance(v,tuple)} for x in rc])
    print('done',out['outcomes'],out['stop_reasons'])
if __name__=='__main__':main()
