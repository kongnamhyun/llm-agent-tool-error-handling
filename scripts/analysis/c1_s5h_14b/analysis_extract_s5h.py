"""S5h 분석 1단계 (strongrule_c1_14b_20261123; confirm_c1_32b_20261116/analysis_extract_32b.py에서 복사해 main phase, harness 필드, 288단위로 바꿈), 실험 venv로 읽기 전용 추출. 모델 호출과 네트워크는 없다.
main_c1_14b_20261113/analysis_extract_20261116.py와 같은 정의를 쓴다.
단위마다 뽑는 값:
- 공식 판정: 평가 JSON의 'pass'를 RUN.json과 대조한다.
- outcome, echo 표시
- 시간 초과 표시: timeout_flags.unit_flags(보고용).
- 공식 MetricsCalculator.add_result 행: ToolMaze evaluation/core/metrics.py를 수정하지 않고 쓴다.
- 보조 지표: aux_metrics_reference.py의 고정 정의를 쓰며, 14B와 같은 aux() 필드를 만든다.
대표 사례는 고정 명세에 없어서 뽑지 않는다. ANALYSIS_UNITS_S5H.json만 쓴다."""
import importlib.util
import json
from collections import Counter
from pathlib import Path
from support import OUT,REPO,PLAN_FILE,read,save,now,sha,plan,install_guard,jsonl
import aux_metrics_reference as A
from timeout_flags import unit_flags

def metrics_module():
    spec=importlib.util.spec_from_file_location('toolmaze_metrics',REPO/'evaluation/core/metrics.py');m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m);return m

def aux(strategy,mode,entry,x):
    """14B analysis_extract_20261116.aux와 같은 코드."""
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
    d=plan();st=read(OUT/'RUN_STATE_main.json');assert st['status']=='completed' and len(st['completed'])==288
    post=read(OUT/'POST_RUN_INTEGRITY_S5H.json');flagged={f['unit'] for f in post['model_echoed_note_units']}
    assert not post['recheck_failure_units'] and not post['source_hash_mismatches']
    E={t['task_id']:t for t in d['tasks']};M=metrics_module();units=[]
    tpath={'P0':'path','P1':'P1_path','P2':'P2_path'}
    for c in st['completed']:
        s,m,t,r=c['strategy'],c['mode'],c['task_id'],c['rep'];dd=OUT/s/m/f'rep{r}'/'runs'/t
        x=A.load(dd);run=x['run'];ev=x['verdict'];assert ev['pass']==run['official_pass'] and run['status']=='finished'
        calc=M.MetricsCalculator();calc.add_result(read(Path(E[t][tpath[m]])),x['trace'],ev);mrow=calc.results[0]
        tf=unit_flags(dd)
        u=dict(seq=c['seq'],unit=c['unit'],phase=c['phase'],strategy=s,mode=m,task_id=t,rep=r,outcome=c['outcome'],echo_flag=c['unit'] in flagged,
               timeout_flag=tf['flagged'],timeout=tf,official_pass=bool(ev['pass']),failure_reason=ev.get('failure_reason'),
               official_verdict_usable=run.get('official_verdict_usable'),stop_reason=run.get('stop_reason'),empty_responses=run.get('empty_responses'),
               harness_terminated=run.get('harness_terminated'),final_answer_source=run.get('final_answer_source'),termination=(jsonl(dd/'harness_termination.jsonl') or [None])[0],
               sdk_requests=run.get('SDK_requests'),proposed_calls=run.get('proposed_calls'),harness_auto_retries=run.get('harness_auto_retries'),
               metrics_row=mrow,cost=A.cost(x),predecessor=c['predecessor'])
        if m!='P0':u['aux']=aux(s,m,E[t],x)
        units.append(u)
    out=dict(generated_at=now(),plan_sha256=sha(OUT/PLAN_FILE),run_state_sha256=sha(OUT/'RUN_STATE_main.json'),
             post_run_integrity_sha256=sha(OUT/'POST_RUN_INTEGRITY_S5H.json'),
             metrics_source=dict(path=str(REPO/'evaluation/core/metrics.py'),sha256=sha(REPO/'evaluation/core/metrics.py')),
             aux_reference_sha256=sha(OUT/'aux_metrics_reference.py'),timeout_flags_sha256=sha(OUT/'timeout_flags.py'),
             task_order=d['task_order'],conditions=d['conditions'],analysis_spec=d['analysis'],units=units)
    save(OUT/'ANALYSIS_UNITS_S5H.json',out)
    print('units',len(units),'echo',len(flagged),'timeout flagged',sum(u['timeout_flag'] for u in units),'terminated',sum(bool(u['harness_terminated']) for u in units))
if __name__=='__main__':main()
