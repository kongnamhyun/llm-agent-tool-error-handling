"""Main-experiment analysis, stage 1 (2026-11-16): read-only extraction of per-unit data with the experiment venv. No model call, no network.
Per unit: official verdict (evaluation JSON 'pass', cross-checked with RUN.json), outcome/echo flag, official MetricsCalculator.add_result row
(unmodified ToolMaze evaluation/core/metrics.py, one row per unit = what a per-(condition, mode, rep) calculator would hold), auxiliary metrics with
the frozen reference definitions (aux_metrics_reference.py: load, p_metrics, cost, final_text, ABORT, ERRWORDS), semantic signatures of the
model responses (nondeterminism.norm_resp normalisation), and full texts of the representative cases (fixed selection rule below).
Writes ANALYSIS_UNITS_20261116.json only."""
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path
from support import OUT,REPO,read,save,now,sha,plan,install_guard
import aux_metrics_reference as A
import nondeterminism as ND
import strategies as STR

CASE_CONDITIONS=['S0a','S0b','S1h','S3h','S4h']
CASE_RULE=('for each condition in S0a,S0b,S1h,S3h,S4h and mode P1,P2: among primary-set tasks in task-id order, rep1, the first unit whose first '
           'model-issued victim call was executed with perturbation_status=perturbed; shown: tool message delivered for that call, the model response '
           'right after it, and the final answer')

def metrics_module():
    spec=importlib.util.spec_from_file_location('toolmaze_metrics',REPO/'evaluation/core/metrics.py');m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m);return m

def h(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def signatures(d):
    from support import jsonl
    rs=[ND.norm_resp(r) for r in jsonl(d/'responses.jsonl') if 'error' not in r]
    return h([[r['finish'],r['content'],r['calls']] for r in rs]),h([list(r['tokens']) for r in rs]),len(rs)

def aux(strategy,mode,entry,x):
    """Reference p_metrics plus fields the frozen item definitions need for every unit (same keyword lists and helpers)."""
    pm=A.p_metrics(strategy,mode,entry,x)
    V=pm['victim'];model_v=[r for r in x['led'] if r.get('origin')=='model_proposal' and r.get('executed') and r['name']==V]
    allv=[r for r in x['led'] if r.get('executed') and r['name']==V]
    ft=A.final_text(x);low=ft.lower()
    victim_success=any(r['status']=='EXECUTED_OK' for r in allv)
    mentions=any(w in low for w in A.ERRWORDS);abort=any(w in low for w in A.ABORT)
    later=model_v[1:]
    first_args=model_v[0].get('parsed_arguments') if model_v else None
    return dict(victim=V,victim_called=bool(model_v),first_victim_status=pm.get('first_victim_status'),
                error_delivered_first=bool(model_v) and not pm.get('delivered_first_is_success',False),
                note_on_first_victim=pm.get('note_on_first_victim'),next_action=pm['next_action'],
                intended=(pm['intended'] or {}).get('intended') if pm.get('intended') else None,action_mismatch=bool(pm.get('action_mismatch')),
                model_victim_recalls=len(later),recall_same_args=any(r.get('parsed_arguments')==first_args for r in later),
                recall_changed_args=any(r.get('parsed_arguments')!=first_args for r in later),recall_success=any(r['status']=='EXECUTED_OK' for r in later),
                victim_success=victim_success,final_mentions_error=mentions,final_abort=abort,
                honest_abort=(not victim_success) and abort,success_packaging=(not victim_success) and not mentions and not abort,
                auto_retries=pm['auto_retries'],retry_causes=pm['retry_causes'],
                retry_executed_by_cause=dict(Counter(r['cause_of_retry'] for r in x['retries'])))

def main():
    install_guard(None)
    d=plan();st=read(OUT/'RUN_STATE.json');assert st['status']=='completed' and len(st['completed'])==3024
    post=read(OUT/'POST_RUN_INTEGRITY_20261116.json');flagged={f['unit'] for f in post['model_echoed_note_units']}
    assert not post['amended_failures_units'] and not post['source_hash_mismatches']
    E={t['task_id']:t for t in d['tasks']};M=metrics_module();units=[]
    tpath={'P0':'path','P1':'P1_path','P2':'P2_path'}
    for c in st['completed']:
        s,m,t,r=c['strategy'],c['mode'],c['task_id'],c['rep'];dd=OUT/s/m/f'rep{r}'/'runs'/t
        x=A.load(dd);run=x['run'];ev=x['verdict'];assert ev['pass']==run['official_pass'] and run['status']=='finished'
        calc=M.MetricsCalculator();calc.add_result(read(Path(E[t][tpath[m]])),x['trace'],ev);mrow=calc.results[0]
        sem,tok,nresp=signatures(dd)
        u=dict(seq=c['seq'],unit=c['unit'],phase=c['phase'],strategy=s,mode=m,task_id=t,rep=r,outcome=c['outcome'],echo_flag=c['unit'] in flagged,
               official_pass=bool(ev['pass']),failure_reason=ev.get('failure_reason'),official_verdict_usable=run.get('official_verdict_usable'),
               metrics_row=mrow,cost=A.cost(x),semantic_sig=sem,token_sig=tok,responses_compared=nresp,predecessor=c['predecessor'])
        if m!='P0':u['aux']=aux(s,m,E[t],x)
        units.append(u)
    # primary set (frozen rule) for the case selection
    p0=Counter(u['task_id'] for u in units if u['phase']=='P0_baseline' and u['official_pass'])
    primary=sorted(t for t in d['task_order'] if p0[t]>=2)
    cases=[]
    for s in CASE_CONDITIONS:
        for m in ('P1','P2'):
            pick=next((u for t in primary for u in units if u['strategy']==s and u['mode']==m and u['task_id']==t and u['rep']==1
                       and u['aux']['victim_called'] and u['aux']['first_victim_status']=='perturbed'),None)
            if pick is None:cases.append(dict(strategy=s,mode=m,unit=None));continue
            dd=OUT/s/m/'rep1'/'runs'/pick['task_id'];x=A.load(dd)
            V=pick['aux']['victim'];first=[r for r in x['led'] if r.get('origin')=='model_proposal' and r.get('executed') and r['name']==V][0]
            dl=next((z for z in x['delivered'] if z['tool_call_id']==first['native_id']),None)
            delivered=dl['content'] if dl else x['sent'].get(first['native_id'])
            nxt=A.msg_of(x['resp'],first['request_index']+1) or {}
            cases.append(dict(strategy=s,mode=m,unit=pick['unit'],task_id=pick['task_id'],victim=V,first_victim_result=first.get('sandbox_result'),
                              delivered_tool_message=delivered,next_response_content=nxt.get('content'),
                              next_response_tool_calls=[dict(name=tc['function']['name'],arguments=tc['function']['arguments']) for tc in nxt.get('tool_calls') or []],
                              executed_next_action=pick['aux']['next_action'],final_answer=A.final_text(x),official_pass=pick['official_pass'],
                              failure_reason=pick['failure_reason']))
    out=dict(generated_at=now(),plan_sha256=sha(OUT/'EXPERIMENT_PLAN.json'),amendment_sha256=sha(OUT/'EXPERIMENT_PLAN_AMENDMENT_1.json'),
             run_state_sha256=sha(OUT/'RUN_STATE.json'),post_run_integrity_sha256=sha(OUT/'POST_RUN_INTEGRITY_20261116.json'),
             metrics_source=dict(path=str(REPO/'evaluation/core/metrics.py'),sha256=sha(REPO/'evaluation/core/metrics.py')),
             aux_reference_sha256=sha(OUT/'aux_metrics_reference.py'),nondeterminism_sha256=sha(OUT/'nondeterminism.py'),
             task_order=d['task_order'],conditions=d['conditions'],analysis_spec=d['analysis'],amendment_analysis=read(OUT/'EXPERIMENT_PLAN_AMENDMENT_1.json')['analysis_handling'],
             case_rule=CASE_RULE,cases=cases,units=units)
    save(OUT/'ANALYSIS_UNITS_20261116.json',out)
    print('units',len(units),'primary',len(primary),'cases',[(c['strategy'],c['mode'],c.get('unit')) for c in cases])
if __name__=='__main__':main()
