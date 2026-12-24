"""Qwen2.5-32B S5h 사후 추가 실험 단위 추출 (s5h_posthoc_c1_32b_20261201, CRITERIA_STAGE3.md 1절). model2_glm47flash_20261125/s5h_posthoc/analysis_extract_s5h_posthoc.py 복사본.
차이: 단위 경로에 phase가 없다(OUT/<strategy>/<mode>/rep<k>/runs/<task>), 출력 파일 이름 ANALYSIS_UNITS_S5H_32B.json.
원래 머리말: GLM S5h 사후 추가 분석 1단계(s5h_posthoc; ../analysis_extract_glm.py 복사본, main phase 96단위만, S5h 실행기 종료 기록 포함).
원래: GLM 분석 1단계 (model2_glm47flash_20261125; confirm_c1_32b_20261116/analysis_extract_32b.py 복사본). 차이: 단위 경로에 phase, phase별 RUN_STATE, 사후 무결성 재검사를 여기서 직접(integrity.check, note_audit echo 표시) 수행.
원래 머리말: 32B 분석 1단계 (실행 완료 후), 실험 venv로 읽기 전용 추출. 모델 호출과 네트워크는 없다.
main_c1_14b_20261113/analysis_extract_20261116.py와 같은 정의를 쓴다.
단위마다 뽑는 값:
- 공식 판정: 평가 JSON의 'pass'를 RUN.json과 대조한다.
- outcome, echo 표시
- 시간 초과 표시: timeout_flags.unit_flags. 계획의 timeout_policy를 따른다.
- 공식 MetricsCalculator.add_result 행: ToolMaze evaluation/core/metrics.py를 수정하지 않고 쓴다.
- 보조 지표: aux_metrics_reference.py의 고정 정의를 쓰며, 14B와 같은 aux() 필드를 만든다.
대표 사례는 고정 명세에 없어서 뽑지 않는다. ANALYSIS_UNITS_32B.json만 쓴다."""
import importlib.util
import json
from collections import Counter
from pathlib import Path
from support import OUT,REPO,read,save,now,sha,plan,install_guard,PLAN_FILE
import integrity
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
    d=plan();states={ph:read(OUT/f'RUN_STATE_{ph}.json') for ph in ('main',)}
    assert states['main']['status']=='completed' and len(states['main']['completed'])==96
    st=dict(completed=states['main']['completed'])
    flagged=set();recheck_fail={}
    for c in st['completed']:
        dd=OUT/c['strategy']/c['mode']/f"rep{c['rep']}"/'runs'/c['task_id']
        fl=integrity.check(dd,c['strategy'],expected=dict(task_id=c['task_id'],strategy=c['strategy'],perturbation_mode=c['mode'],phase=c['phase'],rep=c['rep']))
        if fl:recheck_fail[c['unit']]=fl
        if integrity.echo_flags(dd,c['strategy']):flagged.add(c['unit'])
    save(OUT/'POST_RUN_INTEGRITY.json',dict(checked_at=now(),recheck_failure_units=recheck_fail,model_echoed_note_units=[dict(unit=u) for u in sorted(flagged)],
         source_hash_mismatches=[k for k,v in d['source_sha256'].items() if sha(Path(k))!=v]))
    post=read(OUT/'POST_RUN_INTEGRITY.json');assert not post['recheck_failure_units'] and not post['source_hash_mismatches']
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
               metrics_row=mrow,cost=A.cost(x),predecessor=c['predecessor'],harness_terminated=run.get('harness_terminated'),final_answer_source=run.get('final_answer_source'),
               termination=(json.loads(open(dd/'harness_termination.jsonl').readline()) if (dd/'harness_termination.jsonl').exists() else None))
        if m!='P0':u['aux']=aux(s,m,E[t],x)
        units.append(u)
    out=dict(generated_at=now(),plan_sha256=sha(OUT/PLAN_FILE),run_state_sha256={ph:sha(OUT/f'RUN_STATE_{ph}.json') for ph in ('main',)},
             post_run_integrity_sha256=sha(OUT/'POST_RUN_INTEGRITY.json'),
             metrics_source=dict(path=str(REPO/'evaluation/core/metrics.py'),sha256=sha(REPO/'evaluation/core/metrics.py')),
             aux_reference_sha256=sha(OUT/'aux_metrics_reference.py'),timeout_flags_sha256=sha(OUT/'timeout_flags.py'),
             task_order=d['task_order'],conditions=d['conditions'],analysis_spec=d['analysis'],units=units)
    save(OUT/'ANALYSIS_UNITS_S5H_32B.json',out)
    print('units',len(units),'echo',len(flagged),'timeout flagged',sum(u['timeout_flag'] for u in units),'terminated',sum(bool(u['harness_terminated']) for u in units))
if __name__=='__main__':main()
