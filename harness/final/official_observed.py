"""Official ToolMaze execution (unmodified OpenAIAgent + ExecutionEngine via evaluate_single_task) with an
observation-only wrapper. The wrapper records; it never selects, reorders, edits, retries or adds calls.

Records per task (runs/<task>/):
  requests.jsonl / responses.jsonl : SDK kwargs and model_dump of each chat.completions.create (+ /api/ps context)
  wire_requests.jsonl / wire_responses.jsonl : raw HTTP bodies (base64 + SHA256)
  proposals.jsonl : full tool_calls list proposed in each response (position, id, name, arguments)
  executed.jsonl : each official ExecutionEngine._intercept_tool_call (name, args, result) in order
  CALL_LEDGER.json : derived after the run (proposal x executed join), same fields as the sequential ledger
"""
import argparse
import base64
import copy
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback
from support import OUT,ROOT,REPO,DIGEST,read,sha,save,append,jsonl,plan,install_guard,now

from support import MODEL_NAME
MODEL=MODEL_NAME      # model2_nemotron3nano_20261126

def install_observer(sink,context_probe=None):
    """Replace openai.OpenAI with a recording subclass of the CURRENT openai.OpenAI. Must run before importing evaluation.*"""
    import openai
    Base=openai.OpenAI
    st=dict(request_index=0,wire_index=0,last_wire={})
    class ObservedOpenAI(Base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            sink('client',dict(at=now(),base_url=str(self.base_url),sdk_max_retries=self.max_retries,base_class=Base.__module__+'.'+Base.__qualname__))
            def on_request(request):
                st['wire_index']+=1;body=request.content
                sink('wire_requests',dict(at=now(),request_index=st['request_index'],wire_index=st['wire_index'],method=request.method,url=str(request.url),
                     body_text=body.decode('utf-8',errors='replace'),body_base64=base64.b64encode(body).decode(),body_sha256=hashlib.sha256(body).hexdigest()))
            def on_response(response):
                body=response.read()
                try:parsed=json.loads(body)
                except (ValueError,UnicodeDecodeError):parsed=None
                st['last_wire']=dict(done_reason=parsed.get('done_reason') if isinstance(parsed,dict) else None,
                                     done_reason_present=isinstance(parsed,dict) and 'done_reason' in parsed)
                sink('wire_responses',dict(at=now(),request_index=st['request_index'],wire_index=st['wire_index'],status_code=response.status_code,
                     body_text=body.decode('utf-8',errors='replace'),body_base64=base64.b64encode(body).decode(),
                     body_sha256=hashlib.sha256(body).hexdigest(),**st['last_wire']))
            self._client.event_hooks['request'].append(on_request)
            self._client.event_hooks['response'].append(on_response)
            original=self.chat.completions.create
            def observed(**request):
                from support import REQUEST_EXTRA      # model2_nemotron3nano_20261126: 추론 비활성화 인자를 모든 요청에 더한다(기록되는 request에도 들어간다)
                request={**request,**REQUEST_EXTRA}
                st['request_index']+=1;idx=st['request_index']
                sink('requests',dict(at=now(),request_index=idx,request=copy.deepcopy(request)))
                begin=time.perf_counter()
                try:response=original(**request)
                except Exception as exc:
                    sink('responses',dict(request_index=idx,error=type(exc).__name__+': '+str(exc),elapsed_sec=time.perf_counter()-begin))
                    raise
                raw=response.model_dump(mode='json');usage=raw.get('usage') or {}
                context=context_probe() if context_probe else {'source':'mock'}
                sink('responses',dict(at=now(),request_index=idx,elapsed_sec=time.perf_counter()-begin,response=copy.deepcopy(raw),
                     done_reason=st['last_wire'].get('done_reason'),done_reason_present=st['last_wire'].get('done_reason_present',False),
                     finish_reason=raw['choices'][0]['finish_reason'],input_tokens=usage.get('prompt_tokens'),output_tokens=usage.get('completion_tokens'),context=context))
                msg=raw['choices'][0]['message'] or {};calls=msg.get('tool_calls') or []
                sink('proposals',dict(request_index=idx,count=len(calls),calls=[dict(position=i,id=c['id'],name=c['function']['name'],
                     arguments=c['function']['arguments']) for i,c in enumerate(calls)]))
                kind='MULTI_CALL' if len(calls)>1 else 'SINGLE_CALL' if calls else 'EMPTY_RESPONSE' if not str(msg.get('content') or '').strip() and not msg.get('function_call') else 'TEXT_OR_LEGACY'
                sink('inspections',dict(request_index=idx,kind=kind,calls=copy.deepcopy(calls)))
                return response          # unchanged object
            self.chat.completions.create=observed
    openai.OpenAI=ObservedOpenAI
    return st

def install_execution_observer(sink,st):
    """Wrap ExecutionEngine._intercept_tool_call: call the original unchanged, then record. Import after install_observer."""
    from evaluation.core.sandbox import ExecutionEngine
    original=ExecutionEngine._intercept_tool_call
    counter={'n':0}
    def recorded(self,tool_name,arguments):
        counter['n']+=1;args_before=copy.deepcopy(arguments);t0=now()
        result,status=original(self,tool_name,arguments)
        sink('executed',dict(seq=counter['n'],request_index=st['request_index'],name=tool_name,arguments=args_before,
                             result=copy.deepcopy(result),perturbation_status=status,started_at=t0,finished_at=now()))
        return result,status
    ExecutionEngine._intercept_tool_call=recorded
    return original

def build_ledger(dest):
    """Join proposals with executed records. Official agent executes only position 0 of each response."""
    props=jsonl(dest/'proposals.jsonl');execd=jsonl(dest/'executed.jsonl');ledger=[];ei=0
    for p in props:
        for c in p['calls']:
            try:parsed=json.loads(c['arguments']) if c['arguments'] else {}
            except ValueError:parsed=None
            row=dict(request_index=p['request_index'],position=c['position']+1,native_id=c['id'],name=c['name'],raw_arguments=c['arguments'],
                     parsed_arguments=parsed,executed=False,status='NOT_EXECUTED_OFFICIAL_FIRST_CALL_ONLY' if c['position']>0 else 'NOT_EXECUTED')
            if c['position']==0 and ei<len(execd) and execd[ei]['request_index']==p['request_index'] and execd[ei]['name']==c['name']:
                e=execd[ei];ei+=1;res=e['result']
                row.update(executed=True,sandbox_result=res,provider_result=res,status='EXECUTED_ERROR' if isinstance(res,dict) and 'error' in res else 'EXECUTED_OK',
                           tool_validation_error=isinstance(res,dict) and res.get('error')=='Validation failed',executed_seq=e['seq'],
                           arguments_as_executed=e['arguments'],args_identical_to_proposal=e['arguments']==parsed,
                           perturbation_status=e.get('perturbation_status'))
            ledger.append(row)
    assert ei==len(execd),'every executed call must match a first-position proposal'
    return ledger

def worker(tid,mode):
    d=plan();assert tid in d['task_order'] and mode in ('P0','P1','P2')
    for name,value in d['source_sha256'].items():assert sha(Path(name))==value
    for name,value in d['package_versions'].items():assert importlib.metadata.version(name)==value
    dest=OUT/mode/'runs'/tid;dest.mkdir(parents=True,exist_ok=True)
    marker=dest/'RUN.json';assert not marker.exists(),'Do not regenerate a started task'
    info=dict(task_id=tid,perturbation_mode=mode,started_at=now(),status='started',fresh=True,mode='official_first_call_only',model=MODEL,model_digest=DIGEST,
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
        sys.path.insert(0,str(REPO))
        install_execution_observer(sink,st)
        from evaluation.scripts.run_eval import evaluate_single_task
        from evaluation.utils import ResultSaver
        from evaluation.core import JudgeSystem
        saver=ResultSaver(base_dir=str(OUT/'results'),model=MODEL,agent_type='fc',task_category='c1')
        assert not saver.inference_exists(tid,mode)
        result=evaluate_single_task(task,cfg,cfg['data']['tools_dir'],None,saver)
        guard['network']=False
        if 'error' in result:raise RuntimeError('official runner error: '+str(result['error']))
        trace=result['inference_data']
        verdict=JudgeSystem(llm_client=None,template_dir=cfg['data']['template_dir']).judge(task,trace)
        evaluation=saver.save_evaluation(tid,mode,verdict)
        ledger=build_ledger(dest);save(dest/'CALL_LEDGER.json',ledger)
        resp=jsonl(dest/'responses.jsonl');ev=jsonl(dest/'inspections.jsonl')
        stdout_fault=bool(resp and 'error' in resp[-1])
        finals=[m.get('content') for m in trace['messages'] if m.get('type')=='final_answer']
        info.update(status='finished',stop_reason=('EMPTY_RESPONSE_RETRY_EXHAUSTED' if finals and str(finals[-1]).startswith('Error: Model repeatedly returned empty')
                    else 'TRANSPORT_ERROR' if finals and str(finals[-1]).startswith('Error during execution') else 'FINAL_ANSWER' if finals else 'MAX_ROUNDS'),
                    official_pass=verdict['pass'],official_verdict_usable=not stdout_fault,common_environment_fault=stdout_fault,
                    inference_path=str(saver.inferences_dir/f'{tid}_{mode}_inference.json'),
                    evaluation_path=str(evaluation),SDK_requests=len(jsonl(dest/'requests.jsonl')),wire_requests=len(jsonl(dest/'wire_requests.jsonl')),
                    proposed_calls=len(ledger),sandbox_dispatches=sum(r['executed'] for r in ledger),dropped_calls=sum(not r['executed'] for r in ledger),
                    multi_responses=sum(e['kind']=='MULTI_CALL' for e in ev),empty_responses=sum(e['kind']=='EMPTY_RESPONSE' for e in ev),
                    tool_validation_errors=sum(bool(r.get('tool_validation_error')) for r in ledger))
        assert Path(info['inference_path']).exists()
    except BaseException as exc:
        info.update(status='worker_error',error=type(exc).__name__+': '+str(exc),traceback=traceback.format_exc(),common_environment_fault=True)
        traceback.print_exc()
    finally:
        guard['network']=False;info.update(finished_at=now(),elapsed_sec=time.perf_counter()-begin)
        save(marker,info);print(json.dumps(info,ensure_ascii=False),flush=True)
    return 2 if info.get('common_environment_fault') else 0

def run():
    d=plan();assert read(OUT/'MOCK_RESULTS.json')['all_passed'] and read(OUT/'MOCK_P1_RESULTS.json')['all_passed'] and read(OUT/'MOCK_P2_RESULTS.json')['all_passed']
    assert len(d['task_order'])==12 and not (OUT/'RUN_STATE.json').exists(),'Never rerun started experiment'
    head=subprocess.check_output(['git','--no-optional-locks','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()
    assert head==d['commit'] and not subprocess.check_output(['git','--no-optional-locks','-C',str(REPO),'status','--porcelain'],text=True).strip()
    order=[('P2',t) for t in d['task_order']]   # P2 only (P0/P1 already run in p1_pilot_14b_official_20261111; read-only there)
    state=dict(started_at=now(),status='running',planned=[f'{t}_{m}' for m,t in order],completed=[]);save(OUT/'RUN_STATE.json',state)
    for mode,tid in order:
        dest=OUT/mode/'runs'/tid;dest.mkdir(parents=True,exist_ok=True)
        state['current']=f'{tid}_{mode}';save(OUT/'RUN_STATE.json',state);print(now(),'START',tid,mode,flush=True)
        with (dest/'stdout.log').open('x') as log:
            r=subprocess.run([str(ROOT/'.venv/bin/python'),'-B','-s',str(OUT/'official_observed.py'),'worker',tid,mode],
                             cwd=OUT,env={'PATH':'/usr/bin:/bin','PYTHONHASHSEED':'0'},stdout=log,stderr=subprocess.STDOUT)
        state['completed'].append(dict(task_id=tid,mode=mode,exit_code=r.returncode));print(now(),'END',tid,mode,r.returncode,flush=True)
        if r.returncode:state['status']='stopped_environment_fault';break
    else:state['status']='completed'
    state['finished_at']=now();save(OUT/'RUN_STATE.json',state)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['run','worker']);p.add_argument('task_id',nargs='?');p.add_argument('mode',nargs='?');a=p.parse_args()
    run() if a.action=='run' else sys.exit(worker(a.task_id,a.mode))
