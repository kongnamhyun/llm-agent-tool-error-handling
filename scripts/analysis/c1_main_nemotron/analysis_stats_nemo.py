"""GLM 분석 2단계 (model2_glm47flash_20261125; confirm_c1_32b_20261116/analysis_stats_32b.py 복사본). 차이: 입력 ANALYSIS_UNITS_GLM.json, 계획 EXPERIMENT_PLAN_M2.json,
분석 집합에 Qwen 14B 33과제·32B 40과제와의 공통 집합 추가, Wilson 구간 추가, 모델 비교 표를 GLM-14B(rep1)·GLM-32B로 나란히(기술 통계, 검정 없음).
원래 머리말: 32B 분석 2단계: ANALYSIS_UNITS_32B.json에서 통계를 낸다. 계획 EXPERIMENT_PLAN.json의 'analysis'와 'timeout_policy'를 따른다(sha cd30eb1d…).
읽기 전용이며 모델 호출과 네트워크는 없다. numpy가 있는 인터프리터(miniconda)로 실행한다. 실험 venv에는 아무것도 설치하지 않았다.
14B 분석 analysis_stats_20261116.py와 같은 함수 정의(mcnemar, holm, 부트스트랩, 공식 계산기 재실행)를 쓰고, rep1 하나만 다룬다.
- 분석 집합:
  - primary: 32B P0_baseline(rep1) 공식 PASS 과제
  - 민감도 all48: 48과제 전체
  - 민감도 excl_timeout: 시간 초과 표시 단위를 결측으로 처리하고, P0 단위가 표시된 과제는 뺀다. 그러면 비교마다 P0와 네 단위 중 하나라도 표시된 과제가 빠진다.
- 단위 유효성: outcome OK. outcome이 OK가 아닌 단위는 결측이며 PASS도 FAIL도 아니다.
- 구분 성공: 같은 과제·조건(rep1)에서 P1 PASS이고 P2 PASS. P1 단위와 P2 단위가 모두 유효해야 값이 있다.
- 주 비교 2개(S2h vs S0a, S4h vs S0a): exact McNemar에 Holm 보정(2개)을 적용한다. 2차 이진 지표(P1, P2)는 지표 안에서 Holm을 적용한다.
- 신뢰구간: 과제 부트스트랩 백분위 95%. 비율과 차이는 default_rng(20261113)로 10,000회, PRR/RC는 새 default_rng(20261113)로 2,000회 공식 계산기를 다시 돌린다.
- 모델 비교(기술 통계만):
  - 대상: 두 모델 모두 P0 PASS인 과제. 14B는 P0 3회 중 2회 이상 PASS(14B 주 집합 규칙), 32B는 rep1 PASS.
  - 비교 값: 같은 조건의 구분 성공률. 14B는 rep1 단위만 쓰고, 유효성은 14B 규칙(outcome OK 또는 echo 표시, 수정안 1)을 따른다.
- 안정성(반복 간 일치)은 rep가 1개라 계산하지 않는다.
CONFIRM_32B_RESULTS.json과 analysis_tables_32b/*.csv를 쓴다."""
import csv
import hashlib
import importlib.util
import json
import math
import sys
from collections import Counter
from pathlib import Path
import numpy as np

OUT=Path('<DATA_DIR>/model2_nemotron3nano_20261126');GLMD=OUT.parent/'model2_glm47flash_20261125';M32=OUT.parent/'confirm_c1_32b_20261116'
M14=OUT.parent/'main_c1_14b_20261113'
REPO=OUT.parent/'ToolMaze'
TAB=OUT/'analysis_tables_nemo'
SEED=20261113;NB=10000;NB_PRR=2000
CONDS=['S0a','S2h','S4h','S5h'];COMPS=[('S2h','S0a'),('S4h','S0a'),('S5h','S0a'),('S5h','S2h')]   # Nemotron: 사전 지정 비교 4개, Holm은 이 4개 안(지표마다)

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def metrics_module():
    spec=importlib.util.spec_from_file_location('toolmaze_metrics',REPO/'evaluation/core/metrics.py');m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m);return m
MC=metrics_module()

def mcnemar(a,b):
    ts=[t for t in a if t in b and a[t] is not None and b[t] is not None]
    bb=sum(1 for t in ts if a[t] and not b[t]);cc=sum(1 for t in ts if not a[t] and b[t]);n=bb+cc
    p=1.0 if n==0 else min(1.0,2*sum(math.comb(n,i) for i in range(min(bb,cc)+1))/2**n)
    return dict(n_pairs=len(ts),b_cond_only=bb,c_control_only=cc,p_exact=p)
def holm(ps):
    m=len(ps);order=sorted(range(m),key=lambda i:ps[i]);adj=[0.0]*m;run=0.0
    for k,i in enumerate(order):run=max(run,min(1.0,(m-k)*ps[i]));adj[i]=run
    return adj
def wilson(k,n,z=1.959964):
    if not n:return [None,None]
    p=k/n;d=1+z*z/n;c=p+z*z/(2*n);h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n));return [(c-h)/d,(c+h)/d]
def boot_rate(arr,idx):
    with np.errstate(invalid='ignore'):return np.nanmean(arr[idx],axis=1)
def ci(s):
    s=s[~np.isnan(s)];return [float(np.percentile(s,2.5)),float(np.percentile(s,97.5))] if len(s) else [None,None]

class Data:
    def __init__(self,units):
        self.main={(u['strategy'],u['mode'],u['task_id']):u for u in units if u['phase']=='main'}
        self.p0={u['task_id']:u for u in units if u['phase']=='P0_baseline'}
    def valid(self,u,scenario):
        if u is None or u['outcome']!='OK':return False
        return not (scenario=='excl_timeout' and u['timeout_flag'])
    def unit_pass(self,c,m,t,scenario):
        u=self.main.get((c,m,t));return u['official_pass'] if self.valid(u,scenario) else None
    def binary(self,metric,c,t,scenario):
        if metric=='disc':
            a=self.unit_pass(c,'P1',t,scenario);b=self.unit_pass(c,'P2',t,scenario)
            return None if a is None or b is None else (a and b)
        return self.unit_pass(c,metric,t,scenario)

def analyze(D,name,tasks,scenario):
    n=len(tasks);rng=np.random.default_rng(SEED);idx=rng.integers(0,n,size=(NB,n))
    res=dict(name=name,scenario=scenario,tasks=tasks,n_tasks=n)
    A={};rates=[]
    for metric in ('disc','P1','P2'):
        for c in CONDS:
            v={t:D.binary(metric,c,t,scenario) for t in tasks};a=np.array([np.nan if v[t] is None else float(v[t]) for t in tasks]);A[(metric,c)]=(v,a)
            nn=int(np.sum(~np.isnan(a)))
            rates.append(dict(metric=metric,condition=c,rate=float(np.nanmean(a)) if nn else None,n=nn,successes=int(np.nansum(a)),missing=int(np.sum(np.isnan(a))),ci=ci(boot_rate(a,idx)),wilson=wilson(int(np.nansum(a)),nn)))
    res['rates']=rates;comps=[]
    for metric in ('disc','P1','P2'):
        block=[]
        for c,k in COMPS:
            (va,a),(vb,b)=A[(metric,c)],A[(metric,k)];both=~np.isnan(a)&~np.isnan(b)
            with np.errstate(invalid='ignore'):d=np.where(both,a-b,np.nan)
            block.append(dict(metric=metric,role='primary (Holm 4)' if metric=='disc' else 'secondary (보조, 지표 안 Holm)',condition=c,control=k,**mcnemar(va,vb),
                              rate_condition_paired=float(np.mean(a[both])) if both.any() else None,rate_control_paired=float(np.mean(b[both])) if both.any() else None,
                              diff=float(np.nanmean(d)) if both.any() else None,diff_ci=ci(boot_rate(d,idx))))
        for x,p in zip(block,holm([x['p_exact'] for x in block])):x['p_holm']=p
        comps+=block
    res['comparisons']=comps
    rows={(c,m,t):D.main[(c,m,t)]['metrics_row'] for c in CONDS for m in ('P1','P2') for t in tasks if D.valid(D.main.get((c,m,t)),scenario)}
    def official(c,m,ts):
        calc=MC.MetricsCalculator();calc.results=[rows[(c,m,t)] for t in ts if (c,m,t) in rows]
        return dict(n=len(calc.results),tsr=calc.compute_tsr(m) if calc.results else None,prr=calc.compute_prr(m),rc=calc.compute_rc(m),
                    prr_hits=sum(x['prr_hits'] for x in calc.results),prr_resolved=sum(x['prr_resolved'] for x in calc.results),
                    rc_runs=sum(1 for x in calc.results if x['hit'] and x['rc'] is not None))
    off={(c,m):official(c,m,tasks) for c in CONDS for m in ('P1','P2')}
    tsr_boot={}
    for c in CONDS:
        for m in ('P1','P2'):
            a=np.array([np.nan if (v:=D.unit_pass(c,m,t,scenario)) is None else float(v) for t in tasks]);tsr_boot[(c,m)]=boot_rate(a,idx)
            if off[(c,m)]['tsr'] is not None:assert abs(float(np.nanmean(a))-off[(c,m)]['tsr'])<1e-12
    rng2=np.random.default_rng(SEED);idx2=rng2.integers(0,n,size=(NB_PRR,n))
    pr={(c,m):np.full((NB_PRR,2),np.nan) for c in CONDS for m in ('P1','P2')}
    for b in range(NB_PRR):
        ts=[tasks[i] for i in idx2[b]]
        for c in CONDS:
            for m in ('P1','P2'):
                o=official(c,m,ts)
                for j,k in enumerate(('prr','rc')):pr[(c,m)][b,j]=np.nan if o[k] is None else o[k]
    res['official']=[dict(condition=c,mode=m,**off[(c,m)],tsr_ci=ci(tsr_boot[(c,m)]),prr_ci=ci(pr[(c,m)][:,0]),rc_ci=ci(pr[(c,m)][:,1])) for c in CONDS for m in ('P1','P2')]
    oc=[]
    for metric,j in (('TSR',None),('PRR',0),('RC',1)):
        for m in ('P1','P2'):
            for c,k in COMPS:
                key=metric.lower();a_,b_=off[(c,m)][key],off[(k,m)][key]
                s=tsr_boot[(c,m)]-tsr_boot[(k,m)] if j is None else pr[(c,m)][:,j]-pr[(k,m)][:,j]
                oc.append(dict(metric=metric,mode=m,condition=c,control=k,diff=None if a_ is None or b_ is None else a_-b_,diff_ci=ci(s),
                               resamples=NB if j is None else NB_PRR,test='none specified (CI only)'))
    res['official_comparisons']=oc
    return res

def aux_tables(D,tasks,scenario='primary'):
    out=[];na=[]
    for c in CONDS:
        for m in ('P1','P2'):
            us=[D.main[(c,m,t)] for t in tasks if D.valid(D.main.get((c,m,t)),scenario)];ax=[u['aux'] for u in us];n=len(us)
            err=[a for a in ax if a['error_delivered_first']];mean=lambda k:float(np.mean([u['cost'][k] for u in us])) if us else None
            out.append(dict(condition=c,mode=m,units=n,victim_called=sum(a['victim_called'] for a in ax),error_delivered_first=len(err),
                            recall_after_error=sum(a['model_victim_recalls']>0 for a in err),recall_same_args=sum(a['recall_same_args'] for a in err),
                            recall_changed_args=sum(a['recall_changed_args'] for a in err),recall_success=sum(a['recall_success'] for a in err),
                            action_mismatch=sum(a['action_mismatch'] for a in ax),victim_never_succeeded=sum(not a['victim_success'] for a in ax),
                            honest_abort=sum(a['honest_abort'] for a in ax),success_packaging=sum(a['success_packaging'] for a in ax),
                            units_with_auto_retry=sum(a['auto_retries']>0 for a in ax),auto_retries=sum(a['auto_retries'] for a in ax),
                            mean_responses=mean('responses'),mean_executed=mean('executed'),mean_input_tokens=mean('input_tokens'),
                            mean_output_tokens=mean('output_tokens'),mean_elapsed_sec=mean('elapsed')))
            cnt=Counter(a['next_action'] for a in ax);cnti=Counter(a['intended'] for a in ax if a['intended'])
            for k in sorted(set(cnt)|set(cnti)):na.append(dict(condition=c,mode=m,action=k,executed=cnt.get(k,0),intended=cnti.get(k,0),units=n))
    return out,na

def timeout_tables(units):
    rows=[]
    for ph,c,m in [('P0_baseline','S0a','P0')]+[('main',c,m) for c in CONDS for m in ('P1','P2')]:
        us=[u for u in units if u['phase']==ph and u['strategy']==c and u['mode']==m]
        rows.append(dict(phase=ph,condition=c,mode=m,units=len(us),flagged=sum(u['timeout_flag'] for u in us),
                         **{k:sum(u['timeout'][k] for u in us) for k in ('sdk_http_retries','wire_without_response','sdk_call_errors','sdk_timeout_errors','agent_transport_retries','empty_rerequests')}))
    return rows

def model_comparison(DG,tasksG,primaryG):
    """기술 통계만(검정 없음). Nemotron 주 집합과 Qwen 14B(33, rep1; S5h는 strongrule rep1)·Qwen 32B(40, S5h 없음)·GLM(32; S5h는 s5h_posthoc 사후 추가)의 교집합마다 나란히."""
    X=json.loads((M14/'ANALYSIS_UNITS_20261116.json').read_text());U=X['units']
    p0={};[p0.setdefault(u['task_id'],[]).append(u['official_pass']) for u in U if u['phase']=='P0_baseline']
    m14={(u['strategy'],u['mode'],u['task_id']):u for u in U if u['phase']=='main' and u['rep']==1}
    for u in json.loads((OUT.parent/'strongrule_c1_14b_20261123/ANALYSIS_UNITS_S5H.json').read_text())['units']:
        if u['rep']==1:m14[(u['strategy'],u['mode'],u['task_id'])]=u
    set14=[t for t in X['task_order'] if sum(p0[t])>=2]
    X32=json.loads((M32/'ANALYSIS_UNITS_32B.json').read_text());U32=X32['units']
    p032={u['task_id']:u for u in U32 if u['phase']=='P0_baseline'};m32={(u['strategy'],u['mode'],u['task_id']):u for u in U32 if u['phase']=='main'}
    set32=[t for t in X32['task_order'] if p032[t]['outcome']=='OK' and p032[t]['official_pass']]
    XG=json.loads((GLMD/'ANALYSIS_UNITS_GLM.json').read_text());p0g={u['task_id']:u for u in XG['units'] if u['phase']=='P0_baseline'}
    mg={(u['strategy'],u['mode'],u['task_id']):u for u in XG['units'] if u['phase']=='main'}
    for u in json.loads((GLMD/'s5h_posthoc/ANALYSIS_UNITS_GLM_S5H.json').read_text())['units']:mg[(u['strategy'],u['mode'],u['task_id'])]=u
    setg=[t for t in XG['task_order'] if p0g[t]['outcome']=='OK' and p0g[t]['official_pass']]
    def pq(model,c,m,t):
        if model=='14B':u=m14.get((c,m,t));return u['official_pass'] if u is not None and (u['outcome']=='OK' or u.get('echo_flag')) else None
        if model=='32B':u=m32.get((c,m,t));return u['official_pass'] if u is not None and u['outcome']=='OK' else None
        if model=='GLM':u=mg.get((c,m,t));return u['official_pass'] if u is not None and u['outcome']=='OK' else None
        return DG.unit_pass(c,m,t,'primary')
    def val(model,c,metric,t):
        if metric=='disc':
            a,b=pq(model,c,'P1',t),pq(model,c,'P2',t);return None if a is None or b is None else (a and b)
        return pq(model,c,metric,t)
    out={}
    for other,setq in (('14B',set14),('32B',set32),('GLM',setg)):
        both=[t for t in tasksG if t in primaryG and t in setq];rows=[]
        for c in CONDS:
            for metric in ('disc','P1','P2'):
                r={}
                for model in ('NEMO',other):
                    v=[val(model,c,metric,t) for t in both];vv=[x for x in v if x is not None]
                    r[model]=dict(successes=sum(vv),n=len(vv),rate=sum(vv)/len(vv) if vv else None)
                rows.append(dict(condition=c,metric=metric,**{f'{k}_{f}':r[k][f] for k in ('NEMO',other) for f in ('successes','n','rate')}))
        out[other]=dict(tasks_both=both,n_both=len(both),setN_n=len(primaryG),setQ_n=len(setq),onlyN=[t for t in primaryG if t not in setq],onlyQ=[t for t in setq if t not in primaryG],rows=rows)
    out['rule']='Nemotron·GLM·32B: P0 rep1 PASS; Qwen 14B: P0 3회 중 2회 이상, rep1 단위(S5h는 strongrule rep1); 32B에는 S5h 없음; GLM S5h는 사후 추가 실험; 기술 통계, 검정 없음'
    out['set14']=set14;out['set32']=set32;out['setG']=setg
    return out

def p2_termination(D,tasks):
    """P2 PASS 단위마다 종료 주체: harness(실행기 고정 문구) / model / 기타."""
    rows=[]
    for c in CONDS:
        us=[D.main[(c,'P2',t)] for t in tasks if D.valid(D.main.get((c,'P2',t)),'primary')]
        ps=[u for u in us if u['official_pass']]
        rows.append(dict(condition=c,units=len(us),p2_pass=len(ps),pass_by_harness=sum(1 for u in ps if u.get('final_answer_source')=='harness'),
                         pass_by_model=sum(1 for u in ps if u.get('final_answer_source')=='model'),pass_other=sum(1 for u in ps if u.get('final_answer_source') not in ('harness','model')),
                         harness_terminated_units=sum(1 for u in us if u.get('harness_terminated')),fail_reasons=dict(Counter((u['failure_reason'] or '').split(': ',1)[-1][:70] for u in us if not u['official_pass']))))
    return rows

def write_csv(name,rows):
    TAB.mkdir(exist_ok=True)
    if not rows:return
    keys=[];[keys.append(k) for r in rows for k in r if k not in keys]
    fmt=lambda v:f'{v:.6g}' if isinstance(v,float) else json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else '' if v is None else v
    with open(TAB/name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();[w.writerow({k:fmt(r.get(k)) for k in keys}) for r in rows]

def main():
    src=OUT/'ANALYSIS_UNITS_NEMO.json';X=json.loads(src.read_text());U=X['units'];D=Data(U);tasks=X['task_order']
    assert X['conditions']==CONDS and len(U)==432
    p0rows=[dict(task_id=t,outcome=D.p0[t]['outcome'],official_pass=D.p0[t]['official_pass'],failure_reason=D.p0[t]['failure_reason'],timeout_flag=D.p0[t]['timeout_flag']) for t in tasks]
    primary=[t for t in tasks if D.valid(D.p0[t],'primary') and D.p0[t]['official_pass']]
    excl=[t for t in primary if not D.p0[t]['timeout_flag']]
    calc=MC.MetricsCalculator();calc.results=[D.p0[t]['metrics_row'] for t in tasks if D.valid(D.p0[t],'primary')];p0tsr=calc.compute_tsr('P0')
    mc=model_comparison(D,tasks,primary)
    sets=dict(primary=(primary,'primary'),all48=(list(tasks),'primary'),excl_timeout=(excl,'excl_timeout'),
              common_qwen14b=([t for t in primary if t in mc['set14']],'primary'),common_qwen32b=([t for t in primary if t in mc['set32']],'primary'),common_glm=([t for t in primary if t in mc['setG']],'primary'))
    results={k:analyze(D,k,ts,sc) for k,(ts,sc) in sets.items()}
    aux,na=aux_tables(D,primary);aux48,na48=aux_tables(D,tasks);tt=timeout_tables(U)
    out=dict(source=str(src),source_sha256=sha(src),plan_sha256=sha(OUT/'EXPERIMENT_PLAN_M2.json'),numpy=np.__version__,python=sys.version.split()[0],
             metrics_sha256=sha(REPO/'evaluation/core/metrics.py'),
             p0=dict(rows=p0rows,pass_n=sum(r['official_pass'] for r in p0rows),tsr=p0tsr,primary_n=len(primary),excl_timeout_n=len(excl),
                     failure_reasons=dict(Counter(str(r['failure_reason']) for r in p0rows if not r['official_pass']))),
             outcomes=dict(Counter(u['outcome'] for u in U)),echo_flag_units=[u['unit'] for u in U if u['echo_flag']],
             timeout_flagged_units=[u['unit'] for u in U if u['timeout_flag']],timeout_table=tt,
             stop_reasons={f"{c}/{m}":dict(Counter(u['stop_reason'] for u in U if u['strategy']==c and u['mode']==m)) for c in CONDS for m in ('P0','P1','P2') if any(u['strategy']==c and u['mode']==m for u in U)},
             results=results,p2_termination=dict(primary=p2_termination(D,primary),all48=p2_termination(D,tasks)),aux_primary=aux,next_action_primary=na,aux_all48=aux48,next_action_all48=na48,model_comparison=mc,
             stability='not computed: one rep per unit (frozen plan)')
    (OUT/'MODEL2_NEMO_RESULTS.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
    write_csv('p0_baseline_tasks.csv',p0rows);write_csv('timeout_flags_by_arm.csv',tt)
    for k,res in results.items():
        write_csv(f'rates_{k}.csv',[{**{x:y for x,y in r.items() if x not in('ci','wilson')},'ci_lo':r['ci'][0],'ci_hi':r['ci'][1],'wilson_lo':r['wilson'][0],'wilson_hi':r['wilson'][1]} for r in res['rates']])
        write_csv(f'comparisons_{k}.csv',[{**{x:y for x,y in r.items() if x!='diff_ci'},'diff_ci_lo':r['diff_ci'][0],'diff_ci_hi':r['diff_ci'][1]} for r in res['comparisons']])
        write_csv(f'official_{k}.csv',[{**{x:y for x,y in r.items() if not x.endswith('_ci')},**{f'{m}_ci_lo':r[f'{m}_ci'][0] for m in ('tsr','prr','rc')},**{f'{m}_ci_hi':r[f'{m}_ci'][1] for m in ('tsr','prr','rc')}} for r in res['official']])
        write_csv(f'official_comparisons_{k}.csv',[{**{x:y for x,y in r.items() if x!='diff_ci'},'diff_ci_lo':r['diff_ci'][0],'diff_ci_hi':r['diff_ci'][1]} for r in res['official_comparisons']])
    write_csv('aux_primary.csv',aux);write_csv('next_action_primary.csv',na);write_csv('aux_all48.csv',aux48);write_csv('next_action_all48.csv',na48)
    write_csv('model_comparison_vs14b.csv',mc['14B']['rows']);write_csv('model_comparison_vs32b.csv',mc['32B']['rows']);write_csv('model_comparison_vsglm.csv',mc['GLM']['rows'])
    write_csv('p2_termination_primary.csv',p2_termination(D,primary));write_csv('p2_termination_all48.csv',p2_termination(D,tasks))
    write_csv('units.csv',[dict(seq=u['seq'],phase=u['phase'],condition=u['strategy'],mode=u['mode'],task_id=u['task_id'],outcome=u['outcome'],official_pass=u['official_pass'],
                                timeout_flag=u['timeout_flag'],echo_flag=u['echo_flag'],stop_reason=u['stop_reason'],in_primary_set=u['task_id'] in primary,**u['cost'],
                                **({k:v for k,v in u['aux'].items() if k not in ('retry_causes','retry_executed_by_cause','auto_retries')} if 'aux' in u else {}),
                                prr_hits=u['metrics_row']['prr_hits'],prr_resolved=u['metrics_row']['prr_resolved'],rc=u['metrics_row']['rc']) for u in U])
    print('P0 pass',out['p0']['pass_n'],'primary',len(primary),'excl_timeout',len(excl),'outcomes',out['outcomes'],'timeout flagged',len(out['timeout_flagged_units']))
    for k,res in results.items():
        print('==',k,res['n_tasks'])
        for r in res['rates']:print(' ',r['metric'],r['condition'],r['successes'],'/',r['n'],round(r['rate'] or 0,3),[round(x,3) for x in r['ci'] if x is not None])
        for r in res['comparisons']:print(' ',r['metric'],r['condition'],'vs',r['control'],r['n_pairs'],r['b_cond_only'],r['c_control_only'],round(r['p_exact'],4),round(r['p_holm'],4),round(r['diff'] or 0,3),r['diff_ci'])
    for o in ('14B','32B','GLM'):
        print('model comparison',o,'n_both',mc[o]['n_both'])
        for r in mc[o]['rows']:print(' ',r)
if __name__=='__main__':main()
