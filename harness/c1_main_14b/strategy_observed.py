"""Main-experiment runner (S0a..S4, S1h..S4h; units with rep) with the unchanged observation wrapper of official_observed.py.
S0a -> official evaluate_single_task (unchanged path); S0b..S4 -> strategies.run_strategy (StrategyAgent/StrategyEngine).
Records per run (OUT/<strategy>/<mode>/runs/<task>/): requests/responses/wire_*/proposals/executed/inspections (observer),
harness_retries.jsonl (auto retries with cause), delivered_tool_messages.jsonl (body + note actually sent), CALL_LEDGER.json.
Copied from strategies_v2_20261112. main_c1_14b_20261113 adds: unit = (phase, strategy, mode, task, rep) with rep in the path
(OUT/<strategy>/<mode>/rep<k>/runs/<task>/, results OUT/results/<strategy>/rep<k>/), server check before every unit, predecessor log,
interrupted units recorded as failures (never rerun), explicit resume only. Worker body otherwise unchanged.
Plan amendment 1 (2026-11-14): worker source hashes = frozen plan + frozen amendments (sources_in_force); resume entries record the amendments."""
import argparse
import os
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
import urllib.request
from support import OUT,ROOT,REPO,DIGEST,read,sha,save,append,jsonl,plan,install_guard,now
from official_observed import install_observer,install_execution_observer,MODEL
from integrity import check as integrity_check

def build_ledger_v2(dest):
    """Join proposals with executed records. Official agent executes only position 0 of each response; any further executed record
    in the same response (request_index) is a harness auto retry (S1/S2), matched in order with harness_retries.jsonl."""
    props=jsonl(dest/'proposals.jsonl');execd=jsonl(dest/'executed.jsonl');retries=jsonl(dest/'harness_retries.jsonl')
    by_req={}
    for e in execd:by_req.setdefault(e['request_index'],[]).append(e)
    ledger=[];ri=0;used=0
    for p in props:
        group=by_req.get(p['request_index'],[])
        for c in p['calls']:
            try:parsed=json.loads(c['arguments']) if c['arguments'] else {}
            except ValueError:parsed=None
            row=dict(request_index=p['request_index'],position=c['position']+1,native_id=c['id'],name=c['name'],raw_arguments=c['arguments'],
                     parsed_arguments=parsed,executed=False,origin='model_proposal',
                     status='NOT_EXECUTED_OFFICIAL_FIRST_CALL_ONLY' if c['position']>0 else 'NOT_EXECUTED')
            if c['position']==0 and group and group[0]['name']==c['name']:
                e=group[0];res=e['result'];used+=1
                row.update(executed=True,sandbox_result=res,provider_result=res,status='EXECUTED_ERROR' if isinstance(res,dict) and 'error' in res else 'EXECUTED_OK',
                           tool_validation_error=isinstance(res,dict) and res.get('error')=='Validation failed',executed_seq=e['seq'],
                           arguments_as_executed=e['arguments'],args_identical_to_proposal=e['arguments']==parsed,perturbation_status=e.get('perturbation_status'))
            ledger.append(row)
            if c['position']==0 and group and group[0]['name']==c['name']:
                for e in group[1:]:                      # harness auto retries of this call
                    r=retries[ri];ri+=1;used+=1
                    assert r['tool']==e['name']==c['name'] and r['result']==e['result'] and r['status']==e['perturbation_status']
                    res=e['result']
                    ledger.append(dict(request_index=p['request_index'],position=None,native_id=None,retry_of=c['id'],name=e['name'],
                        raw_arguments=None,parsed_arguments=e['arguments'],executed=True,origin='harness_auto_retry',retry_index=r['retry_index'],
                        cause_of_retry=r['cause_of_retry'],sandbox_result=res,provider_result=res,
                        status='EXECUTED_ERROR' if isinstance(res,dict) and 'error' in res else 'EXECUTED_OK',
                        tool_validation_error=isinstance(res,dict) and res.get('error')=='Validation failed',executed_seq=e['seq'],
                        arguments_as_executed=e['arguments'],perturbation_status=e.get('perturbation_status')))
    assert used==len(execd) and ri==len(retries),'every executed record must be a first-position proposal or a logged harness retry'
    return ledger

def unit_dir(strategy,mode,tid,rep):return OUT/strategy/mode/f'rep{int(rep)}'/'runs'/tid
def results_base(strategy,rep):return OUT/'results'/strategy/f'rep{int(rep)}'
def unit_key(u):return '/'.join(str(x) for x in u)

def amendments():
    """Frozen plan amendments EXPERIMENT_PLAN_AMENDMENT_<n>.json (n=1,2,...), each verified against its .sha256 file and the base plan sha."""
    out=[];n=1
    while (OUT/f'EXPERIMENT_PLAN_AMENDMENT_{n}.json').exists():
        p=OUT/f'EXPERIMENT_PLAN_AMENDMENT_{n}.json';h=sha(p)
        assert h==(OUT/f'EXPERIMENT_PLAN_AMENDMENT_{n}.sha256').read_text().strip(),f'amendment {n} sha mismatch'
        a=read(p);assert a['base_plan_sha256']==sha(OUT/'EXPERIMENT_PLAN.json') and a['amendment']==n
        out.append(dict(n=n,path=str(p),sha256=h,data=a));n+=1
    return out

def sources_in_force(d):
    """Source hashes of the frozen plan with the frozen amendments applied in order (plan amendment 1, 2026-11-14)."""
    src=dict(d['source_sha256'])
    for a in amendments():
        for k,v in a['data']['previous_source_sha256'].items():assert src.get(k)==v,f"amendment {a['n']}: previous hash of {k} differs"
        src.update(a['data']['new_source_sha256'])
    return src

def worker(phase,strategy,mode,tid,rep):
    import strategies as STR
    rep=int(rep)
    d=plan();assert [phase,strategy,mode,tid,rep] in d['run_order_list'],'unit not in frozen plan'
    assert tid in d['task_order'] and mode in ('P0','P1','P2') and strategy in STR.STRATEGIES and rep in (1,2,3)
    for name,value in sources_in_force(d).items():assert sha(Path(name))==value
    for name,value in d['package_versions'].items():assert importlib.metadata.version(name)==value
    dest=unit_dir(strategy,mode,tid,rep);dest.mkdir(parents=True,exist_ok=True)
    marker=dest/'RUN.json';assert not marker.exists(),'Do not regenerate a started unit'
    info=dict(task_id=tid,strategy=strategy,perturbation_mode=mode,phase=phase,rep=rep,started_at=now(),status='started',fresh=True,model=MODEL,model_digest=DIGEST,
              plan_sha256=sha(OUT/'EXPERIMENT_PLAN.json'),judge_model_calls=0,common_environment_fault=False)
    with marker.open('x') as f:json.dump(info,f,ensure_ascii=False,indent=2)
    guard=install_guard(11436);begin=time.perf_counter()
    try:
        from prepare import local_metadata,context_probe
        server=local_metadata();save(dest/'SERVER_BEFORE.json',server);assert server['matches']
        entry=next(t for t in d['tasks'] if t['task_id']==tid);key={'P0':('path','sha256'),'P1':('P1_path','P1_sha256'),'P2':('P2_path','P2_sha256')}[mode]
        tpath=Path(entry[key[0]]);assert sha(tpath)==entry[key[1]]
        task=read(tpath);assert task['perturbation_mode']==mode and task['task_id']==tid
        cfg=read(OUT/'local_config.json');assert cfg['agent']['model']==MODEL and cfg['execution']['max_rounds']==25
        sink=lambda kind,value:append(dest/(kind+'.jsonl'),value)
        st=install_observer(sink,lambda:context_probe(d['context_configuration']))
        sys.path.insert(0,str(REPO));install_execution_observer(sink,st)
        from evaluation.utils import ResultSaver
        from evaluation.core import JudgeSystem
        saver=ResultSaver(base_dir=str(results_base(strategy,rep)),model=MODEL,agent_type='fc',task_category='c1')
        assert not saver.inference_exists(tid,mode)
        if strategy=='S0a':
            from evaluation.scripts.run_eval import evaluate_single_task
            result=evaluate_single_task(task,cfg,cfg['data']['tools_dir'],None,saver)
            if 'error' in result:raise RuntimeError('official runner error: '+str(result['error']))
            trace=result['inference_data']
        else:
            trace=STR.run_strategy(task,cfg,strategy,saver,sink)['inference_data']
        guard['network']=False
        verdict=JudgeSystem(llm_client=None,template_dir=cfg['data']['template_dir']).judge(task,trace)
        evaluation=saver.save_evaluation(tid,mode,verdict)
        ledger=build_ledger_v2(dest);save(dest/'CALL_LEDGER.json',ledger)
        resp=jsonl(dest/'responses.jsonl');ev=jsonl(dest/'inspections.jsonl')
        fault=bool(resp and 'error' in resp[-1])
        finals=[m.get('content') for m in trace['messages'] if m.get('type')=='final_answer']
        info.update(status='finished',stop_reason=('EMPTY_RESPONSE_RETRY_EXHAUSTED' if finals and str(finals[-1]).startswith('Error: Model repeatedly returned empty')
                    else 'TRANSPORT_ERROR' if finals and str(finals[-1]).startswith('Error during execution') else 'FINAL_ANSWER' if finals else 'MAX_ROUNDS'),
                    official_pass=verdict['pass'],official_verdict_usable=not fault,common_environment_fault=fault,
                    inference_path=str(saver.inferences_dir/f'{tid}_{mode}_inference.json'),evaluation_path=str(evaluation),
                    SDK_requests=len(jsonl(dest/'requests.jsonl')),wire_requests=len(jsonl(dest/'wire_requests.jsonl')),
                    proposed_calls=sum(r['origin']=='model_proposal' for r in ledger),sandbox_dispatches=sum(bool(r['executed']) for r in ledger),
                    harness_auto_retries=sum(r['origin']=='harness_auto_retry' for r in ledger),
                    dropped_calls=sum(r['origin']=='model_proposal' and not r['executed'] for r in ledger),
                    empty_responses=sum(e['kind']=='EMPTY_RESPONSE' for e in ev))
        assert Path(info['inference_path']).exists()
    except BaseException as exc:
        info.update(status='worker_error',error=type(exc).__name__+': '+str(exc),traceback=traceback.format_exc(),common_environment_fault=True)
        traceback.print_exc()
    finally:
        guard['network']=False;info.update(finished_at=now(),elapsed_sec=time.perf_counter()-begin)
        save(marker,info);print(json.dumps(info,ensure_ascii=False),flush=True)
    return 2 if info.get('common_environment_fault') else 0

def server_check(expected):
    """Read-only: frozen server PID alive and is ollama serve, CUDA_VISIBLE_DEVICES as frozen, /api/tags digest of qwen2.5:14b as frozen."""
    pid=expected['pid']
    try:
        cmd=Path(f'/proc/{pid}/cmdline').read_bytes();env=Path(f'/proc/{pid}/environ').read_bytes().split(b'\0')
    except OSError as e:return f'server pid {pid} not available: {e}'
    if b'ollama' not in cmd or b'serve' not in cmd:return f'pid {pid} is not ollama serve'
    if ('CUDA_VISIBLE_DEVICES='+expected['gpu']).encode() not in env:return 'CUDA_VISIBLE_DEVICES differs from frozen GPU'
    try:
        op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open('http://127.0.0.1:11436/api/tags',timeout=10) as f:tags=json.load(f)
    except Exception as e:return f'/api/tags failed: {type(e).__name__}: {e}'
    dg=[m.get('digest') for m in tags.get('models',[]) if m.get('name')==MODEL]
    if dg!=[DIGEST]:return f'model digest differs: {dg}'
    return None

def run(resume=False):
    d=plan()
    for f in ['MOCK_RESULTS.json','MOCK_P1_RESULTS.json','MOCK_P2_RESULTS.json','MOCK_STRATEGIES_RESULTS.json','MOCK_REP_RESULTS.json']:assert read(OUT/f)['all_passed']
    head=subprocess.check_output(['git','--no-optional-locks','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()
    assert head==d['commit'] and not subprocess.check_output(['git','--no-optional-locks','-C',str(REPO),'status','--porcelain'],text=True).strip()
    order=[tuple(x) for x in d['run_order_list']];sp=OUT/'RUN_STATE.json'
    if resume:
        state=read(sp);assert state['status']!='completed'
        if state['status']=='running':   # only if the previous driver is gone (e.g. reboot)
            p=Path(f"/proc/{state['driver_pid']}/cmdline")
            assert not (p.exists() and b'strategy_observed.py' in p.read_bytes()),'previous driver still running'
        state.setdefault('resumes',[]).append(dict(at=now(),driver_pid=os.getpid(),previous_status=state['status'],previous_stop_detail=state.get('stop_detail'),
                                                   next_seq=len(state['completed'])+1,amendments=[dict(n=a['n'],sha256=a['sha256']) for a in amendments()]))
        state.update(status='running',driver_pid=os.getpid());state.pop('stop_detail',None)
    else:
        assert not sp.exists(),'Never rerun started experiment (use explicit resume after approval)'
        state=dict(started_at=now(),status='running',driver_pid=os.getpid(),plan_sha256=sha(OUT/'EXPERIMENT_PLAN.json'),planned=len(order),completed=[])
    save(sp,state)
    done={c['unit'] for c in state['completed']};prev=state['completed'][-1]['unit'] if state['completed'] else None
    def record(rec):
        nonlocal prev
        rec.update(seq=len(state['completed'])+1,predecessor=prev);state['completed'].append(rec);append(OUT/'UNIT_LOG.jsonl',rec);prev=rec['unit']
    for u in order:
        key=unit_key(u);phase,strategy,mode,tid,rep=u;dest=unit_dir(strategy,mode,tid,rep)
        if key in done:continue
        if (dest/'RUN.json').exists():          # started earlier but never recorded (driver died): failure, never rerun
            r=read(dest/'RUN.json')
            record(dict(unit=key,phase=phase,strategy=strategy,mode=mode,task_id=tid,rep=rep,outcome='FAILED_INTERRUPTED',run_status=r.get('status'),recorded_at=now()))
            save(sp,state);continue
        err=server_check(d['server'])
        if err:state.update(status='stopped_server_check_failed',stop_detail=err);break
        state['current']=key;save(sp,state);start=now();print(start,'START',key,flush=True)
        dest.mkdir(parents=True,exist_ok=True)
        with (dest/'stdout.log').open('x') as log:
            r=subprocess.run([str(ROOT/'.venv/bin/python'),'-B','-s',str(OUT/'strategy_observed.py'),'worker',phase,strategy,mode,tid,str(rep)],
                             cwd=OUT,env={'PATH':'/usr/bin:/bin','PYTHONHASHSEED':'0'},stdout=log,stderr=subprocess.STDOUT)
        fails=[] if r.returncode else integrity_check(dest,strategy,expected=dict(task_id=tid,strategy=strategy,perturbation_mode=mode,phase=phase,rep=rep))
        outcome='OK' if not r.returncode and not fails else ('FAILED_ENVIRONMENT' if r.returncode else 'INTEGRITY_FAILURE')
        record(dict(unit=key,phase=phase,strategy=strategy,mode=mode,task_id=tid,rep=rep,started_at=start,finished_at=now(),exit_code=r.returncode,
                    integrity_failures=fails,outcome=outcome))
        print(now(),'END',key,r.returncode,'INTEGRITY_FAIL' if fails else 'ok',flush=True)
        if r.returncode:state.update(status='stopped_environment_fault',stop_detail=key);break
        if fails:state.update(status='stopped_integrity_failure',stop_detail=key,integrity_failures=fails);break
    else:state['status']='completed'
    state.pop('current',None);state['finished_at']=now();save(sp,state)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['run','resume','worker']);p.add_argument('rest',nargs='*');a=p.parse_args()
    if a.action=='worker':sys.exit(worker(*a.rest))
    run(resume=a.action=='resume')
