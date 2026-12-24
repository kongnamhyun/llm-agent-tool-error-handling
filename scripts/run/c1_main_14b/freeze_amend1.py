"""Freeze EXPERIMENT_PLAN_AMENDMENT_1.json (approved 2026-11-14). EXPERIMENT_PLAN.json (sha f85eb2de...) is only read, never modified.
No network, no model call. Requires: all mock results passed, integrity re-check matched its expectation, pre-amendment byte copies equal
to the frozen source hashes."""
from support import OUT,read,save,now,sha,plan
import strategies as STR

BASE_SHA='f85eb2dea8c55d80fc33be32f284df85dc73549f38023a9aa49818ba1e6a8fe0'
CHANGED={'integrity.py':'integrity_pre_amend1.py.txt','strategy_observed.py':'strategy_observed_pre_amend1.py.txt'}
NEW_FILES=['mock_integrity_amend1.py','integrity_recheck_20261114.py','freeze_amend1.py','integrity_pre_amend1.py.txt','strategy_observed_pre_amend1.py.txt']
MOCKS=['MOCK_RESULTS.json','MOCK_P1_RESULTS.json','MOCK_P2_RESULTS.json','MOCK_STRATEGIES_RESULTS.json','MOCK_REP_RESULTS.json','MOCK_INTEGRITY_AMEND1_RESULTS.json']

def main():
    out=OUT/'EXPERIMENT_PLAN_AMENDMENT_1.json';assert not out.exists()
    d=plan();assert sha(OUT/'EXPERIMENT_PLAN.json')==BASE_SHA
    src=d['source_sha256'];key=lambda n:str(OUT/n)
    for n,copy in CHANGED.items():assert sha(OUT/copy)==src[key(n)] and sha(OUT/n)!=src[key(n)]
    unchanged=[k for k in src if k not in {key(n) for n in CHANGED}]
    for k in unchanged:assert sha(__import__('pathlib').Path(k))==src[k],k
    mocks={}
    for m in MOCKS:
        r=read(OUT/m);assert r['all_passed'],m;mocks[m]=dict(sha256=sha(OUT/m),cases=len(r.get('cases',[])) or None)
    rc=read(OUT/'INTEGRITY_RECHECK_20261114.json');assert rc['matches_expectation'] and rc['units']==760 and rc['summary']['new_failures']==0
    assert rc['new_check']['sha256']==sha(OUT/'integrity.py')
    st=read(OUT/'RUN_STATE.json');assert st['status']=='stopped_integrity_failure' and len(st['completed'])==760 and st['completed'][-1]['unit']=='main/S4/P1/C1_task_070/1'
    a=dict(amendment=1,status='FROZEN_BEFORE_RESUME',created_at=now(),approved='user approval 2026-11-14 (option 1: plan amendment; seq 760 included and flagged)',
        base_plan=dict(path=str(OUT/'EXPERIMENT_PLAN.json'),sha256=BASE_SHA,modified=False),base_plan_sha256=BASE_SHA,
        reason=('Run stopped at seq 760 (main/S4/P1/C1_task_070/1) with stopped_integrity_failure "note text found in official trace". '
                'The model copied the delivered tool message (raw error + S4 note, byte-identical to the frozen template) into its own response '
                'content; the official agent recorded it as assistant content/thought. Tool results in the trace had no note; recording and delivery '
                'were correct. The whole-trace search did not anticipate model echoes (diagnosis A).'),
        diagnosis=dict(path=str(OUT/'DIAGNOSIS_INTEGRITY_070.md'),sha256=sha(OUT/'DIAGNOSIS_INTEGRITY_070.md')),
        change=dict(integrity='whole-trace note search replaced by note_audit: (i) note in non-assistant messages or other trace fields -> failure; '
                              '(ii) note in assistant content/thought/tool_call arguments must equal a model wire response that followed a delivered '
                              'note-bearing tool message, else failure; allowed cases -> model_echoed_note flag; (iii) S0a/S0b: any note text -> failure',
                    driver='worker verifies sources_in_force = plan source hashes + frozen amendments; resume entries record next_seq and amendment shas'),
        previous_source_sha256={key(n):src[key(n)] for n in CHANGED},
        new_source_sha256={**{key(n):sha(OUT/n) for n in CHANGED},**{key(n):sha(OUT/n) for n in NEW_FILES}},
        unchanged_source_sha256_verified=sorted(unchanged),
        unchanged_items=['EXPERIMENT_PLAN.json (all fields: tasks, task_order, run_order_list, units, conditions, strategies, templates, '
                         'max_auto_retries, settings, context_configuration, server, seed, analysis, rules, package_versions)',
                         'strategies.py (templates, conditions, retry counts)','official_observed.py and the model-call path','local_config.json',
                         'support.py','freeze_main.py','stop/resume rules','seq 760 is never rerun'],
        conditions=d['conditions'],templates_sha_check={k:v for k,v in STR.TEMPLATES.items()}==d['templates'],config_sha256=d['config_sha256'],
        applies_from_seq=761,recorded_units=760,remaining_units=len(d['run_order_list'])-760,
        run_state_at_freeze=dict(sha256=sha(OUT/'RUN_STATE.json'),status=st['status'],stop_detail=st['stop_detail']),
        unit_log_sha256=sha(OUT/'UNIT_LOG.jsonl'),
        verification=dict(mocks=mocks,integrity_recheck=dict(path=str(OUT/'INTEGRITY_RECHECK_20261114.json'),sha256=sha(OUT/'INTEGRITY_RECHECK_20261114.json'),
                          units=rc['units'],old_failures=rc['summary']['old_failures'],new_failures=rc['summary']['new_failures'],flagged_units=rc['summary']['flagged_units'])),
        analysis_handling=dict(
            seq_760=('main/S4/P1/C1_task_070/1 (recorded outcome INTEGRITY_FAILURE under the pre-amendment check; 0 failures under the amended check) '
                     'is INCLUDED in the primary analysis with its official verdict and marked model_echoed_note'),
            sensitivity='a sensitivity analysis EXCLUDING every model_echoed_note unit (treated as missing, as the frozen unit_outcome rule would) is reported alongside',
            later_units='any later unit with a model_echoed_note flag (integrity.echo_flags) gets the same treatment: included and marked, excluded in the same sensitivity analysis',
            deviation='including seq 760 deviates from the frozen analysis unit_outcome rule (outcome != OK -> missing); it is reported as a marked deviation'),
        interpretation='Amendment changes only the post-run record check and source-hash verification; model calls, conditions, templates and run order are unchanged.')
    save(out,a);(OUT/'EXPERIMENT_PLAN_AMENDMENT_1.sha256').write_text(sha(out)+'\n');print('FROZEN amendment 1',sha(out))
if __name__=='__main__':main()
