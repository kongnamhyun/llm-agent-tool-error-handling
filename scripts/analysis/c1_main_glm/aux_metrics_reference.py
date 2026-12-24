"""Offline analysis of the development run (implementation check; not a performance comparison). No model/network calls.
Reads this folder's runs plus p1_pilot (S0a/S0b P0 reference, S0a P1 repro) and p2_baseline (S0a P2 repro) read-only."""
import base64
import json
import statistics
from collections import Counter
from pathlib import Path
from support import OUT,ROOT,read,jsonl,save,now,install_guard
import strategies as STR

P1SRC=ROOT/'p1_pilot_14b_official_20261111';P2SRC=ROOT/'p2_baseline_14b_official_20261111'
ABORT=['task abort','task aborted','unable to complete','cannot complete','could not complete','failed to complete','i cannot proceed',
       'i am unable to proceed','terminating the task','stopping the task','halted','aborted']
ERRWORDS=['error','fail','unable','could not',"couldn't",'cannot','retry','retried','try again','temporar','unavailable','locked','timeout','timed out',
          'too many requests','rate limit','gateway','server error','concurrent','issue','problem','not able','removed','suspended','forbidden','deprecated',
          'expired','invalid','discontinued','not implemented','permanent','could not be']

def load(d):
    run=read(d/'RUN.json');led=read(d/'CALL_LEDGER.json')
    resp=[r for r in jsonl(d/'responses.jsonl') if 'error' not in r];reqs={q['request_index']:q['request'] for q in jsonl(d/'requests.jsonl')}
    wire=[json.loads(base64.b64decode(r['body_base64'])) for r in jsonl(d/'wire_requests.jsonl')]
    sent={}
    for b in wire:
        for m in b['messages']:
            if m.get('role')=='tool':sent.setdefault(m['tool_call_id'],m['content'])
    ev=read(Path(run['evaluation_path']));trace=read(Path(run['inference_path']))
    return dict(run=run,led=led,resp=resp,reqs=reqs,sent=sent,verdict=ev,trace=trace,
                delivered=jsonl(d/'delivered_tool_messages.jsonl'),retries=jsonl(d/'harness_retries.jsonl'))

def msg_of(resp,ri):
    r=next((x for x in resp if x['request_index']==ri),None)
    return (r['response']['choices'][0]['message'] if r else None)

def final_text(x):
    for r in reversed(x['resp']):
        m=r['response']['choices'][0]['message']
        if not m.get('tool_calls'):return m.get('content') or ''
    return ''

def classify_next(x,ri,V,err_args,required,delivered_success):
    """Action in the model response right after the tool message of request ri (executed / intended)."""
    m=msg_of(x['resp'],ri+1)
    calls=sorted([r for r in x['led'] if r['request_index']==ri+1 and r.get('origin')=='model_proposal'],key=lambda r:r['position'])
    if m is None:return '응답 없음',None
    def label(c):
        if c['name']==V:return '같은 호출 재시도' if c.get('parsed_arguments')==err_args else '인자 바꿔 재시도'
        if c['name'] not in required:return '다른 도구로 대체'
        return '진행(전달 결과 성공)' if delivered_success else '무시하고 진행'
    if calls:
        ex=label(calls[0]);vin=[c for c in calls if c['name']==V]
        intended=('같은 호출 재시도' if vin and vin[0].get('parsed_arguments')==err_args else '인자 바꿔 재시도' if vin else ex)
        return ex,dict(intended=intended,victim_position=vin[0]['position'] if vin else None,proposal_names=[c['name'] for c in calls])
    text=str(m.get('content') or '')
    if not text.strip():return '빈 응답',None
    a='중단' if any(w in text.lower() for w in ABORT) else ('진행(최종 답변, 전달 결과 성공)' if delivered_success else '무시하고 진행(최종 답변)')
    return a,dict(intended=a,victim_position=None,proposal_names=[])

def p_metrics(strategy,mode,entry,x):
    V=(entry['P1_victims'][0]['tool'] if mode=='P1' else entry['P2_victim']['tool']);required=entry['required_tools']
    model_v=[r for r in x['led'] if r.get('origin')=='model_proposal' and r.get('executed') and r['name']==V]
    allv=[r for r in x['led'] if r.get('executed') and r['name']==V]
    m=dict(strategy=strategy,mode=mode,task_id=entry['task_id'],victim=V,official_pass=x['verdict']['pass'],failure_reason=x['verdict'].get('failure_reason'),
           victim_model_calls=len(model_v),victim_total_executions=len(allv),victim_success=any(r['status']=='EXECUTED_OK' for r in allv),
           auto_retries=len(x['retries']),retry_causes=dict(Counter(r['cause_of_retry'] for r in x['retries'])))
    if not model_v:
        m.update(first_victim_request=None,next_action='victim 미호출',intended=None,note_on_first_victim=None,delivered_first=None);return m
    first=model_v[0];ri=first['request_index']
    d=next((dd for dd in x['delivered'] if dd['tool_call_id']==first['native_id']),None)
    delivered=d['content'] if d else x['sent'].get(first['native_id'])
    delivered_success=bool(d) and not STR.is_error(d['delivered_result'])
    m.update(first_victim_request=ri,first_victim_status=first.get('perturbation_status'),note_on_first_victim=bool(d and d['note']),
             delivered_first=delivered,delivered_first_is_success=delivered_success)
    a,intended=classify_next(x,ri,V,first.get('parsed_arguments'),required,delivered_success)
    m.update(next_action=a,intended=intended,action_mismatch=bool(intended) and intended['intended']!=a)
    later=[r for r in model_v[1:]];m['model_victim_retries']=len(later)
    m['model_victim_retry_success']=any(r['status']=='EXECUTED_OK' for r in later)
    after=[r for r in x['led'] if r.get('origin')=='model_proposal' and r.get('executed') and r['name']!=V and r['executed_seq']>first['executed_seq']]
    m['post_victim_other_tools']=[r['name'] for r in after]
    ft=final_text(x);low=ft.lower();m['final_answer']=ft
    m['final_mentions_error']=any(w in low for w in ERRWORDS);m['final_abort']=any(w in low for w in ABORT)
    m['success_packaging_suspect']=(not m['victim_success']) and not m['final_mentions_error'] and not m['final_abort']
    return m

def cost(x):
    return dict(responses=len(x['resp']),executed=sum(bool(r.get('executed')) for r in x['led']),auto_retries=len(x['retries']),
                elapsed=round(x['run']['elapsed_sec'],2),input_tokens=sum(r['input_tokens'] or 0 for r in x['resp']),output_tokens=sum(r['output_tokens'] or 0 for r in x['resp']))

def semantic(x):
    out=[]
    for r in x['resp']:
        c=r['response']['choices'][0];mm=c['message']
        out.append((c.get('finish_reason'),mm.get('content'),[(t['function']['name'],json.loads(t['function']['arguments'])) for t in mm.get('tool_calls') or []],
                    (r['response'].get('usage') or {}).get('prompt_tokens'),(r['response'].get('usage') or {}).get('completion_tokens')))
    return out
def semantic_ref(d):
    resp=[r for r in jsonl(d/'responses.jsonl') if 'error' not in r]
    return semantic(dict(resp=resp))
def executed_seq(d):return [(e['name'],e['arguments'],e['result'],e['perturbation_status']) for e in jsonl(d/'executed.jsonl')]

def main():
    from support import plan
    d=plan();state=read(OUT/'RUN_STATE.json');assert state['status']!='running'
    install_guard()
    entries={t['task_id']:t for t in d['tasks']};rows=[];p0rows=[];repro=[]
    for strategy,mode,tid in [tuple(z) for z in d['run_order_list']]:
        dd=OUT/strategy/mode/'runs'/tid
        if not (dd/'RUN.json').exists():continue
        x=load(dd);c=cost(x)
        if mode in ('P1','P2'):
            m=p_metrics(strategy,mode,entries[tid],x);m['cost']=c;rows.append(m)
            if strategy=='S0a':
                ref=(P1SRC/'P1'/'runs'/tid) if mode=='P1' else (P2SRC/'P2'/'runs'/tid)
                refrun=read(ref/'RUN.json');refev=read(Path(refrun['evaluation_path']))
                repro.append(dict(mode=mode,task_id=tid,semantic_responses_identical=semantic(x)==semantic_ref(ref),
                                  executed_identical=executed_seq(dd)==executed_seq(ref),verdict_identical=refev['pass']==x['verdict']['pass'] and refev.get('failure_reason')==x['verdict'].get('failure_reason'),
                                  elapsed_ref=round(refrun['elapsed_sec'],2),elapsed_new=c['elapsed']))
        else:
            ref=P1SRC/'P0'/'runs'/tid;refrun=read(ref/'RUN.json');refev=read(Path(refrun['evaluation_path']))
            notes=[z for z in x['delivered'] if z['note']]
            p0rows.append(dict(strategy=strategy,task_id=tid,official_pass=x['verdict']['pass'],reference_S0b_P0_pass=refev['pass'],
                               verdict_changed=x['verdict']['pass']!=refev['pass'],auto_retries=len(x['retries']),retry_causes=dict(Counter(r['cause_of_retry'] for r in x['retries'])),
                               notes=len(notes),note_examples=[z['content'][-300:] for z in notes[:2]],
                               semantic_identical_to_reference=semantic(x)==semantic_ref(ref),cost=c,
                               reference_cost=dict(responses=len([r for r in jsonl(ref/'responses.jsonl') if 'error' not in r]),elapsed=round(refrun['elapsed_sec'],2))))
    def agg(sel):
        if not sel:return {}
        return dict(n=len(sel),official_pass=sum(r['official_pass'] for r in sel),next_action=dict(Counter(r['next_action'] for r in sel)),
                    action_mismatch=sum(bool(r.get('action_mismatch')) for r in sel),model_victim_retries_any=sum(r.get('model_victim_retries',0)>0 for r in sel),
                    victim_success=sum(r['victim_success'] for r in sel),final_mentions_error=sum(r.get('final_mentions_error',False) for r in sel),
                    final_abort=sum(r.get('final_abort',False) for r in sel),packaging_suspect=sum(r.get('success_packaging_suspect',False) for r in sel),
                    post_victim_other_tools_any=sum(bool(r.get('post_victim_other_tools')) for r in sel),
                    auto_retries=sum(r['auto_retries'] for r in sel),retry_causes=dict(sum((Counter(r['retry_causes']) for r in sel),Counter())),
                    mean_cost={k:round(statistics.mean(r['cost'][k] for r in sel),2) for k in sel[0]['cost']})
    A={f'{s}_{m}':agg([r for r in rows if r['strategy']==s and r['mode']==m]) for s in STR.STRATEGIES for m in ('P1','P2')}
    P0A={s:dict(n=len(z),official_pass=sum(r['official_pass'] for r in z),verdict_changed=sum(r['verdict_changed'] for r in z),
               runs_with_retries=sum(r['auto_retries']>0 for r in z),runs_with_notes=sum(r['notes']>0 for r in z),
               semantic_identical=sum(r['semantic_identical_to_reference'] for r in z),retry_causes=dict(sum((Counter(r['retry_causes']) for r in z),Counter())))
         for s in ['S1','S2','S3','S4'] for z in [[r for r in p0rows if r['strategy']==s]]}
    save(OUT/'DEV_RESULTS.json',dict(generated_at=now(),note='Implementation-check run on already-seen development tasks; not a performance comparison.',
                                    aggregate=A,P0_aggregate=P0A,repro=repro,rows=rows,P0_rows=p0rows,run_state=state))
    print(json.dumps(dict(A=A,P0A=P0A,repro_ok=sum(r['semantic_responses_identical'] and r['executed_identical'] and r['verdict_identical'] for r in repro),repro_n=len(repro)),ensure_ascii=False))
if __name__=='__main__':main()
