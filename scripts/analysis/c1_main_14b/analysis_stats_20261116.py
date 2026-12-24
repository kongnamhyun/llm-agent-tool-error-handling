"""Main-experiment analysis, stage 2 (2026-11-16): statistics from ANALYSIS_UNITS_20261116.json following EXPERIMENT_PLAN.json 'analysis'
and EXPERIMENT_PLAN_AMENDMENT_1.json 'analysis_handling'. Read-only; no model call, no network.
Run with an interpreter that has numpy (the experiment venv has none; nothing was installed): numpy.random.default_rng(20261113).
- analysis sets: primary = P0_baseline PASS count >= 2 of 3; sensitivity: all 48 tasks, P0 3/3, primary without model_echoed_note units.
- unit validity: outcome OK; seq 760 (INTEGRITY_FAILURE under the pre-amendment check, 0 failures under the amended check) is included and
  marked (amendment 1); scenario 'excl_echo' treats every model_echoed_note unit as missing.
- binary task-level outcome: majority over reps (>= 2 of 3) and needs >= 2 valid reps, else missing.
- tests: exact McNemar (two-sided binomial on discordant pairs, p=1 if none) on task-level majority outcomes; Holm over the 8 primary
  comparisons for discrimination success; secondary binary metrics Holm within each metric.
- CI: task bootstrap percentile 95%; one resample matrix per analysis set from default_rng(20261113) with 10,000 resamples for rates and
  differences; PRR/RC: 2,000 resamples from a fresh default_rng(20261113), official MetricsCalculator.compute_prr/compute_rc re-run on the
  add_result rows of the resampled tasks (rows from stage 1 = add_result output per unit).
Writes MAIN_RESULTS_20261116.json and CSV tables in analysis_tables_20261116/."""
import csv
import hashlib
import importlib.util
import json
import math
import sys
from collections import Counter
from pathlib import Path
import numpy as np

OUT=Path('<DATA_DIR>/main_c1_14b_20261113')
REPO=OUT.parent/'ToolMaze'
TAB=OUT/'analysis_tables_20261116'
SEED=20261113;NB=10000;NB_PRR=2000
PRIMARY_COMPARISONS=[('S3h','S0a'),('S4h','S0a'),('S1h','S0a'),('S2h','S0a'),('S1','S0b'),('S2','S0b'),('S3','S0b'),('S4','S0b')]
CONDS=['S0a','S1h','S2h','S3h','S4h','S0b','S1','S2','S3','S4']

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def metrics_module():
    spec=importlib.util.spec_from_file_location('toolmaze_metrics',REPO/'evaluation/core/metrics.py');m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m);return m
MC=metrics_module()

def mcnemar(a,b):
    """a,b: dicts task->bool (task-level outcomes); paired over tasks present in both."""
    ts=[t for t in a if t in b and a[t] is not None and b[t] is not None]
    bb=sum(1 for t in ts if a[t] and not b[t]);cc=sum(1 for t in ts if not a[t] and b[t]);n=bb+cc
    p=1.0 if n==0 else min(1.0,2*sum(math.comb(n,i) for i in range(min(bb,cc)+1))/2**n)
    return dict(n_pairs=len(ts),b_cond_only=bb,c_control_only=cc,p_exact=p)

def holm(ps):
    m=len(ps);order=sorted(range(m),key=lambda i:ps[i]);adj=[0.0]*m;run=0.0
    for k,i in enumerate(order):run=max(run,min(1.0,(m-k)*ps[i]));adj[i]=run
    return adj

def majority(vals):
    v=[x for x in vals if x is not None]
    return None if len(v)<2 else sum(v)>=2

def pct(x):return None if x is None else float(x)

class Data:
    def __init__(self,units):
        self.u=units
        self.main={(u['strategy'],u['mode'],u['task_id'],u['rep']):u for u in units if u['phase']=='main'}
        self.p0={(u['task_id'],u['rep']):u for u in units if u['phase']=='P0_baseline'}
    def valid(self,u,scenario):
        if u is None:return False
        if scenario=='excl_echo' and u['echo_flag']:return False
        return u['outcome']=='OK' or u['echo_flag']          # amendment 1: echo-flagged units included in the primary analysis
    def unit_pass(self,c,m,t,r,scenario):
        u=self.main.get((c,m,t,r));return u['official_pass'] if self.valid(u,scenario) else None
    def disc(self,c,t,r,scenario):
        a=self.unit_pass(c,'P1',t,r,scenario);b=self.unit_pass(c,'P2',t,r,scenario)
        return None if a is None or b is None else (a and b)
    def binary(self,metric,c,t,r,scenario):
        return self.disc(c,t,r,scenario) if metric=='disc' else self.unit_pass(c,metric,t,r,scenario)

def boot_rate(arr,idx):
    """arr: (n_tasks,) float with nan; returns resampled nan-means."""
    with np.errstate(invalid='ignore'):
        x=arr[idx];return np.nanmean(x,axis=1)
def boot_rep_mean(arr3,idx):
    with np.errstate(invalid='ignore'):
        x=arr3[idx];return np.nanmean(np.nanmean(x,axis=1),axis=1)
def ci(s):
    s=s[~np.isnan(s)];return [float(np.percentile(s,2.5)),float(np.percentile(s,97.5))] if len(s) else [None,None]

def analyze(D,name,tasks,scenario):
    n=len(tasks);rng=np.random.default_rng(SEED);idx=rng.integers(0,n,size=(NB,n))
    res=dict(name=name,scenario=scenario,tasks=tasks,n_tasks=n,bootstrap=dict(resamples=NB,seed=SEED,draw='rng.integers(0,n_tasks,size=(10000,n_tasks)), one matrix per analysis set'))
    # task-level and per-rep arrays
    def arrays(metric,c):
        maj={t:majority([D.binary(metric,c,t,r,scenario) for r in (1,2,3)]) for t in tasks}
        a=np.array([np.nan if maj[t] is None else float(maj[t]) for t in tasks])
        a3=np.array([[np.nan if (v:=D.binary(metric,c,t,r,scenario)) is None else float(v) for r in (1,2,3)] for t in tasks])
        return maj,a,a3
    rates={};A={}
    for metric in ('disc','P1','P2'):
        for c in CONDS:
            maj,a,a3=arrays(metric,c);A[(metric,c)]=(maj,a,a3)
            with np.errstate(invalid='ignore'):per_rep=[float(np.nanmean(a3[:,k])) if not np.all(np.isnan(a3[:,k])) else None for k in range(3)]
            rates[(metric,c)]=dict(metric=metric,condition=c,task_majority=float(np.nanmean(a)) if not np.all(np.isnan(a)) else None,
                                   task_majority_n=int(np.sum(~np.isnan(a))),task_majority_successes=int(np.nansum(a)),
                                   task_majority_missing=int(np.sum(np.isnan(a))),task_majority_ci=ci(boot_rate(a,idx)),
                                   per_rep=per_rep,per_rep_n=[int(np.sum(~np.isnan(a3[:,k]))) for k in range(3)],
                                   per_rep_mean=float(np.mean([x for x in per_rep if x is not None])),per_rep_mean_ci=ci(boot_rep_mean(a3,idx)))
    res['rates']=list(rates.values())
    # comparisons: primary metric (disc) + secondary binary (P1, P2)
    comps=[]
    for metric in ('disc','P1','P2'):
        block=[]
        for c,k in PRIMARY_COMPARISONS:
            (ma,a,a3),(mb,b,b3)=A[(metric,c)],A[(metric,k)]
            both=~np.isnan(a)&~np.isnan(b)
            with np.errstate(invalid='ignore'):
                d=np.where(both,a-b,np.nan);d3=np.where(~np.isnan(a3)&~np.isnan(b3),a3-b3,np.nan)
            diff=float(np.nanmean(d)) if both.any() else None
            mc=mcnemar(ma,mb)
            block.append(dict(metric=metric,role='primary' if metric=='disc' else 'secondary',condition=c,control=k,**mc,
                              rate_condition_paired=float(np.mean(a[both])) if both.any() else None,rate_control_paired=float(np.mean(b[both])) if both.any() else None,
                              diff_task_majority=diff,diff_task_majority_ci=ci(boot_rate(d,idx)),
                              diff_per_rep_mean=float(np.nanmean(np.nanmean(d3,axis=0))),diff_per_rep_mean_ci=ci(boot_rep_mean(d3,idx))))
        for x,p in zip(block,holm([x['p_exact'] for x in block])):x['p_holm']=p
        comps+=block
    res['comparisons']=comps
    # official TSR/PRR/RC (one calculator per condition, mode, rep; tasks of the set; valid units only)
    rows={}
    for c in CONDS:
        for m in ('P1','P2'):
            for r in (1,2,3):
                for t in tasks:
                    u=D.main.get((c,m,t,r))
                    if D.valid(u,scenario):rows[(c,m,r,t)]=u['metrics_row']
    def official(c,m,r,ts):
        calc=MC.MetricsCalculator();calc.results=[rows[(c,m,r,t)] for t in ts if (c,m,r,t) in rows]
        hits=sum(x['prr_hits'] for x in calc.results)
        return dict(n=len(calc.results),tsr=calc.compute_tsr(m) if calc.results else None,prr=calc.compute_prr(m),rc=calc.compute_rc(m),
                    prr_hits=hits,prr_resolved=sum(x['prr_resolved'] for x in calc.results),rc_runs=sum(1 for x in calc.results if x['hit'] and x['rc'] is not None))
    def mean_or_none(v):
        v=[x for x in v if x is not None];return float(np.mean(v)) if v else None
    off=[];offpt={}
    for c in CONDS:
        for m in ('P1','P2'):
            per=[official(c,m,r,tasks) for r in (1,2,3)]
            for r,p in zip((1,2,3),per):off.append(dict(condition=c,mode=m,rep=r,**p))
            offpt[(c,m)]={k:mean_or_none([p[k] for p in per]) for k in ('tsr','prr','rc')}
    # TSR CI from the 10,000-resample matrix (TSR = unit pass rate per rep, mean of reps); PRR/RC via official calculator, 2,000 resamples
    tsr_boot={}
    for c in CONDS:
        for m in ('P1','P2'):
            a3=np.array([[np.nan if (v:=D.unit_pass(c,m,t,r,scenario)) is None else float(v) for r in (1,2,3)] for t in tasks]);tsr_boot[(c,m)]=boot_rep_mean(a3,idx)
            assert abs(float(np.mean([np.nanmean(a3[:,k]) for k in range(3)]))-offpt[(c,m)]['tsr'])<1e-12
    rng2=np.random.default_rng(SEED);idx2=rng2.integers(0,n,size=(NB_PRR,n))
    pr={(c,m):np.full((NB_PRR,2),np.nan) for c in CONDS for m in ('P1','P2')}
    for b in range(NB_PRR):
        ts=[tasks[i] for i in idx2[b]]
        for c in CONDS:
            for m in ('P1','P2'):
                per=[official(c,m,r,ts) for r in (1,2,3)]
                for j,k in enumerate(('prr','rc')):
                    v=mean_or_none([p[k] for p in per]);pr[(c,m)][b,j]=np.nan if v is None else v
    offsum=[]
    for c in CONDS:
        for m in ('P1','P2'):
            offsum.append(dict(condition=c,mode=m,tsr_mean=offpt[(c,m)]['tsr'],tsr_ci=ci(tsr_boot[(c,m)]),prr_mean=offpt[(c,m)]['prr'],prr_ci=ci(pr[(c,m)][:,0]),
                               rc_mean=offpt[(c,m)]['rc'],rc_ci=ci(pr[(c,m)][:,1])))
    offcomp=[]
    for metric,j in (('TSR',None),('PRR',0),('RC',1)):
        for m in ('P1','P2'):
            for c,k in PRIMARY_COMPARISONS:
                if j is None:s=tsr_boot[(c,m)]-tsr_boot[(k,m)];pt=offpt[(c,m)]['tsr']-offpt[(k,m)]['tsr']
                else:
                    s=pr[(c,m)][:,j]-pr[(k,m)][:,j];key=metric.lower();a_,b_=offpt[(c,m)][key],offpt[(k,m)][key];pt=None if a_ is None or b_ is None else a_-b_
                offcomp.append(dict(metric=metric,mode=m,condition=c,control=k,diff_mean_of_reps=pt,diff_ci=ci(s),
                                    resamples=NB if j is None else NB_PRR,test='none specified (CI only)'))
    res.update(official_per_rep=off,official_summary=offsum,official_comparisons=offcomp,
               prr_rc_bootstrap=dict(resamples=NB_PRR,seed=SEED,draw='fresh default_rng(20261113).integers(0,n_tasks,size=(2000,n_tasks))'))
    return res

def p0_table(D,tasks):
    rows=[]
    for t in tasks:
        v=[D.p0[(t,r)]['official_pass'] for r in (1,2,3)];rows.append(dict(task_id=t,rep1=v[0],rep2=v[1],rep3=v[2],pass_count=sum(v)))
    calc_tsr=[]
    for r in (1,2,3):
        calc=MC.MetricsCalculator();calc.results=[D.p0[(t,r)]['metrics_row'] for t in tasks];calc_tsr.append(calc.compute_tsr('P0'))
    return rows,calc_tsr

def aux_tables(D,tasks,scenario='primary'):
    out=[];na=[];rc=[]
    for c in CONDS:
        for m in ('P1','P2'):
            us=[D.main[(c,m,t,r)] for t in tasks for r in (1,2,3) if D.valid(D.main.get((c,m,t,r)),scenario)]
            ax=[u['aux'] for u in us];n=len(us)
            err=[a for a in ax if a['error_delivered_first']];nv=[a for a in ax if not a['victim_success']]
            mean=lambda k:float(np.mean([u['cost'][k] for u in us]))
            out.append(dict(condition=c,mode=m,units=n,victim_called=sum(a['victim_called'] for a in ax),error_delivered_first=len(err),
                            recall_after_error=sum(a['model_victim_recalls']>0 for a in err),recall_same_args=sum(a['recall_same_args'] for a in err),
                            recall_changed_args=sum(a['recall_changed_args'] for a in err),recall_success=sum(a['recall_success'] for a in err),
                            action_mismatch=sum(a['action_mismatch'] for a in ax),
                            victim_never_succeeded=len(nv),honest_abort=sum(a['honest_abort'] for a in ax),success_packaging=sum(a['success_packaging'] for a in ax),
                            units_with_auto_retry=sum(a['auto_retries']>0 for a in ax),auto_retries=sum(a['auto_retries'] for a in ax),
                            auto_retries_perturbed=sum(a['retry_causes'].get('perturbed',0) for a in ax),auto_retries_validation=sum(a['retry_causes'].get('validation',0) for a in ax),
                            auto_retries_other=sum(a['retry_causes'].get('other',0) for a in ax),
                            mean_responses=mean('responses'),mean_executed=mean('executed'),mean_input_tokens=mean('input_tokens'),mean_output_tokens=mean('output_tokens'),
                            mean_elapsed_sec=mean('elapsed')))
            cnt=Counter(a['next_action'] for a in ax);cnti=Counter(a['intended'] for a in ax if a['intended'])
            for k in sorted(set(cnt)|set(cnti)):na.append(dict(condition=c,mode=m,action=k,executed=cnt.get(k,0),intended=cnti.get(k,0),units=n))
            if c in ('S1','S2','S1h','S2h'):
                none=[u for u in us if u['aux']['auto_retries']==0]
                for cause in ('perturbed','validation','other'):
                    w=[u for u in us if u['aux']['retry_causes'].get(cause,0)>0]
                    mm=lambda g,k:float(np.mean([u['cost'][k] for u in g])) if g else None
                    rc.append(dict(condition=c,mode=m,cause=cause,units=len(w),retries=sum(u['aux']['retry_causes'].get(cause,0) for u in w),
                                   mean_executed=mm(w,'executed'),mean_input_tokens=mm(w,'input_tokens'),mean_output_tokens=mm(w,'output_tokens'),mean_elapsed_sec=mm(w,'elapsed'),
                                   no_retry_units=len(none),no_retry_mean_executed=mm(none,'executed'),no_retry_mean_input_tokens=mm(none,'input_tokens'),
                                   no_retry_mean_output_tokens=mm(none,'output_tokens'),no_retry_mean_elapsed_sec=mm(none,'elapsed')))
    return out,na,rc

def stability(D,tasks,scenario='primary'):
    rows=[]
    groups=[('S0a(P0_baseline)','P0',lambda t,r:D.p0.get((t,r)))]+[(c,m,(lambda c,m:lambda t,r:D.main.get((c,m,t,r)))(c,m)) for c in CONDS for m in ('P1','P2')]
    for c,m,get in groups:
        v=s=tk=n=0
        for t in tasks:
            us=[get(t,r) for r in (1,2,3)]
            if not all(D.valid(u,scenario) for u in us):continue
            n+=1;v+=len({u['official_pass'] for u in us})==1;same=len({u['semantic_sig'] for u in us})==1;s+=same
            tk+=same and len({u['token_sig'] for u in us})==1
        rows.append(dict(condition=c,mode=m,groups_with_3_valid_reps=n,verdict_agree=v,verdict_agree_rate=v/n if n else None,
                         semantic_identical=s,semantic_identical_rate=s/n if n else None,semantic_and_tokens_identical=tk))
    return rows

def write_csv(name,rows):
    TAB.mkdir(exist_ok=True)
    if not rows:return
    keys=list(rows[0].keys())
    for r in rows:
        for k in r:
            if k not in keys:keys.append(k)
    def fmt(v):
        if isinstance(v,float):return f'{v:.6g}'
        if isinstance(v,(list,dict)):return json.dumps(v,ensure_ascii=False)
        return '' if v is None else v
    with open(TAB/name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();[w.writerow({k:fmt(r.get(k)) for k in keys}) for r in rows]

def summary_rows(res):
    R={(x['metric'],x['condition']):x for x in res['rates']};O={(x['condition'],x['mode']):x for x in res['official_summary']}
    rows=[]
    for c in CONDS:
        d=R[('disc',c)]
        rows.append(dict(condition=c,disc_task_majority=d['task_majority'],disc_task_majority_ci_lo=d['task_majority_ci'][0],disc_task_majority_ci_hi=d['task_majority_ci'][1],
                         disc_tasks=f"{d['task_majority_successes']}/{d['task_majority_n']}",disc_per_rep_mean=d['per_rep_mean'],
                         P1_pass_task_majority=R[('P1',c)]['task_majority'],P2_pass_task_majority=R[('P2',c)]['task_majority'],
                         TSR_P1=O[(c,'P1')]['tsr_mean'],TSR_P2=O[(c,'P2')]['tsr_mean'],PRR_P1=O[(c,'P1')]['prr_mean'],PRR_P2=O[(c,'P2')]['prr_mean'],
                         RC_P1=O[(c,'P1')]['rc_mean'],RC_P2=O[(c,'P2')]['rc_mean']))
    return rows

def main():
    src=OUT/'ANALYSIS_UNITS_20261116.json';X=json.loads(src.read_text());D=Data(X['units'])
    tasks=X['task_order'];assert X['conditions']==CONDS
    p0rows,p0tsr=p0_table(D,tasks)
    cnt={r['task_id']:r['pass_count'] for r in p0rows}
    sets=dict(primary=([t for t in tasks if cnt[t]>=2],'primary'),excl_echo=([t for t in tasks if cnt[t]>=2],'excl_echo'),
              all48=(list(tasks),'primary'),p0_3of3=([t for t in tasks if cnt[t]==3],'primary'))
    results={k:analyze(D,k,ts,sc) for k,(ts,sc) in sets.items()}
    aux,na,rc=aux_tables(D,sets['primary'][0]);stab=stability(D,sets['primary'][0]);stab48=stability(D,tasks)
    out=dict(source=str(src),source_sha256=sha(src),numpy=np.__version__,python=sys.version.split()[0],metrics_sha256=sha(REPO/'evaluation/core/metrics.py'),
             p0=dict(rows=p0rows,pass_count_distribution=dict(Counter(r['pass_count'] for r in p0rows)),tsr_per_rep=p0tsr,
                     primary_n=len(sets['primary'][0]),p0_3of3_n=len(sets['p0_3of3'][0])),
             echo_flag_units=[u['unit'] for u in X['units'] if u['echo_flag']],
             results=results,aux_primary=aux,next_action_primary=na,retry_cost_primary=rc,stability_primary=stab,stability_all48=stab48,cases=X['cases'],case_rule=X['case_rule'])
    (OUT/'MAIN_RESULTS_20261116.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
    write_csv('p0_baseline_tasks.csv',p0rows)
    for k,res in results.items():
        write_csv(f'summary_{k}.csv',summary_rows(res))
        write_csv(f'rates_{k}.csv',[{**{x:y for x,y in r.items() if x not in('task_majority_ci','per_rep_mean_ci','per_rep','per_rep_n')},
                                     'task_majority_ci_lo':r['task_majority_ci'][0],'task_majority_ci_hi':r['task_majority_ci'][1],
                                     'rep1':r['per_rep'][0],'rep2':r['per_rep'][1],'rep3':r['per_rep'][2],'rep_n':r['per_rep_n'],
                                     'per_rep_mean_ci_lo':r['per_rep_mean_ci'][0],'per_rep_mean_ci_hi':r['per_rep_mean_ci'][1]} for r in res['rates']])
        write_csv(f'comparisons_{k}.csv',[{**{x:y for x,y in r.items() if not x.endswith('_ci')},'diff_task_majority_ci_lo':r['diff_task_majority_ci'][0],
                                           'diff_task_majority_ci_hi':r['diff_task_majority_ci'][1],'diff_per_rep_mean_ci_lo':r['diff_per_rep_mean_ci'][0],
                                           'diff_per_rep_mean_ci_hi':r['diff_per_rep_mean_ci'][1]} for r in res['comparisons']])
        write_csv(f'official_per_rep_{k}.csv',res['official_per_rep'])
        write_csv(f'official_summary_{k}.csv',[{**{x:y for x,y in r.items() if not x.endswith('_ci')},**{f'{m}_ci_lo':r[f'{m}_ci'][0] for m in ('tsr','prr','rc')},
                                               **{f'{m}_ci_hi':r[f'{m}_ci'][1] for m in ('tsr','prr','rc')}} for r in res['official_summary']])
        write_csv(f'official_comparisons_{k}.csv',[{**{x:y for x,y in r.items() if x!='diff_ci'},'diff_ci_lo':r['diff_ci'][0],'diff_ci_hi':r['diff_ci'][1]} for r in res['official_comparisons']])
    write_csv('aux_primary.csv',aux);write_csv('next_action_primary.csv',na);write_csv('retry_cost_primary.csv',rc)
    write_csv('stability_primary.csv',stab);write_csv('stability_all48.csv',stab48)
    write_csv('units.csv',[dict(seq=u['seq'],phase=u['phase'],condition=u['strategy'],mode=u['mode'],task_id=u['task_id'],rep=u['rep'],outcome=u['outcome'],
                                echo_flag=u['echo_flag'],official_pass=u['official_pass'],in_primary_set=cnt[u['task_id']]>=2,p0_pass_count=cnt[u['task_id']],
                                **u['cost'],**({k:v for k,v in u['aux'].items() if k not in('retry_causes','retry_executed_by_cause','auto_retries')} if 'aux' in u else {}),
                                prr_hits=u['metrics_row']['prr_hits'],prr_resolved=u['metrics_row']['prr_resolved'],rc=u['metrics_row']['rc'],predecessor=u['predecessor'])
                           for u in X['units']])
    print('primary',len(sets['primary'][0]),'3/3',len(sets['p0_3of3'][0]),'p0 dist',out['p0']['pass_count_distribution'],'p0 tsr',p0tsr)
    for r in summary_rows(results['primary']):print({k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items()})
    for r in results['primary']['comparisons']:
        if r['metric']=='disc':print(r['condition'],r['control'],r['n_pairs'],r['b_cond_only'],r['c_control_only'],round(r['p_exact'],4),round(r['p_holm'],4),round(r['diff_task_majority'],3),[round(x,3) for x in r['diff_task_majority_ci']])
if __name__=='__main__':main()
