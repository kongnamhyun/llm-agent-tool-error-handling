"""Per-run record integrity check (called by strategy_observed.run after every worker). Any failure stops the run loop.
Checks only that the implementation recorded and delivered what it should; it never inspects or alters model behaviour.
Plan amendment 1 (2026-11-14): the whole-trace note search is replaced by note_audit (i)(ii)(iii); model echoes of a delivered note are flags.
strongrule_c1_14b_20261123 (2026-11-23): s5h_checks added for the S5h harness stop (and: no harness_termination record in other conditions);
everything else unchanged (S5h follows the S2 rules through STR.base('S5h')=='S2')."""
import base64
import json
from pathlib import Path
from support import read,jsonl
import strategies as STR

NO_NOTE_CONDITIONS=('S0a','S0b')

def _strings(x,path=''):
    if isinstance(x,str):yield path,x
    elif isinstance(x,dict):
        for k,v in x.items():yield from _strings(v,f'{path}.{k}' if path else str(k))
    elif isinstance(x,list):
        for i,v in enumerate(x):yield from _strings(v,f'{path}[{i}]')

def _wire_pairs(dest):
    """(wire_index, request body, response message) pairs; a response is paired with the request of the same wire_index."""
    reqs={r['wire_index']:json.loads(base64.b64decode(r['body_base64'])) for r in jsonl(dest/'wire_requests.jsonl')}
    out=[]
    for r in jsonl(dest/'wire_responses.jsonl'):
        try:msg=json.loads(base64.b64decode(r['body_base64']))['choices'][0]['message']
        except Exception:msg={}
        out.append((r['wire_index'],reqs.get(r['wire_index']),msg))
    return out

def note_audit(dest,strategy,trace=None):
    """Plan amendment 1 (2026-11-14, DIAGNOSIS_INTEGRITY_070.md). Returns (failures, flags) for harness-note text in the official trace.
    (i)  note text in any non-assistant message (tool, user, ...) or any other trace field -> failure (the trace must keep raw results only);
    (ii) note text in an assistant message is allowed only as model-generated text: the string field (content or metadata.thought) must be
         byte-identical to the content of a wire response whose request had already delivered a note-bearing tool message (for tool_call
         arguments: same name and parsed arguments as a tool call of such a response); otherwise -> failure. Allowed cases -> flag model_echoed_note;
    (iii) no-note conditions (S0a, S0b): any note text in the trace -> failure."""
    N=STR.NOTE_PREFIX
    if trace is None:trace=read(Path(read(dest/'RUN.json')['inference_path']))
    if N not in json.dumps(trace,ensure_ascii=False):return [],[]
    if strategy in NO_NOTE_CONDITIONS:return [f'note text found in official trace of no-note condition {strategy}'],[]
    f=[];flags=[]
    for k,v in trace.items():
        if k!='messages' and N in json.dumps(v,ensure_ascii=False):f.append(f'note text in official trace field {k}')
    pairs=_wire_pairs(dest)
    after_note=[(w,msg) for w,req,msg in pairs if req and any(m.get('role')=='tool' and N in str(m.get('content')) for m in req['messages'])]
    for i,m in enumerate(trace['messages']):
        if N not in json.dumps(m,ensure_ascii=False):continue
        if m.get('role')!='assistant':f.append(f"note text in official trace {m.get('role')} message[{i}]");continue
        hits=[(p,s) for p,s in _strings(m) if N in s]
        if not hits:
            f.append(f'note text in official trace assistant message[{i}] outside a string value')
        for p,s in hits:
            if p in ('content','metadata.thought'):
                src=[w for w,msg in after_note if msg.get('content')==s]
            elif p.startswith('tool_call.'):
                tc=m['tool_call'];src=[]
                for w,msg in after_note:
                    for c in msg.get('tool_calls') or []:
                        try:same=c['function']['name']==tc.get('name') and json.loads(c['function']['arguments'] or '{}')==tc.get('arguments')
                        except (ValueError,KeyError,TypeError):same=False
                        if same:src.append(w)
            else:src=[]
            if src:flags.append(dict(flag='model_echoed_note',trace_message=i,field=p,wire_index=src[0]))
            else:f.append(f'note text in official trace assistant message[{i}].{p} not traceable to a model response after a delivered note')
    return f,flags

def echo_flags(dest,strategy):
    """model_echoed_note flags of a finished unit (empty when the unit has failures from note_audit)."""
    fails,flags=note_audit(dest,strategy);return [] if fails else flags

def check(dest,strategy,expected=None):
    f=[]
    run=read(dest/'RUN.json')
    if run.get('status')!='finished':return [f"run status {run.get('status')}: {run.get('error')}"]
    # main: the unit recorded in RUN.json must be the planned unit (task, strategy, mode, phase, rep) and its paths must carry rep<k>
    if expected:
        f+=[f'RUN.json {k}={run.get(k)!r} != planned {v!r}' for k,v in expected.items() if run.get(k)!=v]
        rp=f"rep{expected['rep']}"
        from support import OUT
        rb=OUT/'results'/expected['phase']/expected['strategy']/rp   # model2: phase in path
        if dest!=OUT/expected['phase']/expected['strategy']/expected['perturbation_mode']/rp/'runs'/expected['task_id']:f.append('unit directory is not the planned rep path')
        if not (Path(run['inference_path']).is_relative_to(rb) and Path(run['evaluation_path']).is_relative_to(rb)):f.append('result files are not under the planned rep path')
    led=read(dest/'CALL_LEDGER.json') if (dest/'CALL_LEDGER.json').exists() else None
    if led is None:return ['CALL_LEDGER.json missing']
    execd=jsonl(dest/'executed.jsonl');retries=jsonl(dest/'harness_retries.jsonl');dl=jsonl(dest/'delivered_tool_messages.jsonl')
    trace=read(Path(run['inference_path']))
    tcalls=[m for m in trace['messages'] if m.get('type')=='tool_call'];tres=[m['content'] for m in trace['messages'] if m.get('role')=='tool']
    if len(tcalls)!=len(execd):f.append(f'trace tool_calls {len(tcalls)} != executed {len(execd)}')
    if tres!=[e['result'] for e in execd]:f.append('trace tool results differ from executed raw results')
    f+=note_audit(dest,strategy,trace)[0]      # plan amendment 1 (2026-11-14): replaces the whole-trace note search, see note_audit
    if any(not e.get('perturbation_status') for e in execd):f.append('missing perturbation_status')
    model_exec=[r for r in led if r.get('origin')=='model_proposal' and r.get('executed')]
    retry_rows=[r for r in led if r.get('origin')=='harness_auto_retry']
    if len(retry_rows)!=len(retries):f.append('ledger retry rows != harness_retries.jsonl')
    if STR.base(strategy) not in ('S1','S2') and retries:f.append('auto retries in a non-retry strategy')
    if any(r.get('cause_of_retry') not in ('perturbed','validation','other') for r in retries):f.append('retry without valid cause')
    wire=[json.loads(base64.b64decode(r['body_base64'])) for r in jsonl(dest/'wire_requests.jsonl')]
    wire_tools={}
    for b in wire:
        for m in b['messages']:
            if m.get('role')=='tool':wire_tools.setdefault(m['tool_call_id'],m['content'])
    # v2: every request's system message must be byte-identical to the expected official prompt
    # (P0 mode, S0b and S1..S4: official P0 prompt; P1/P2 with S0a and S1h..S4h: official perturbation prompt)
    import sys
    from support import REPO
    if str(REPO) not in sys.path:sys.path.insert(0,str(REPO))
    from evaluation.agents.openai_agent import OpenAIAgent
    mode=run.get('perturbation_mode')
    expected=(OpenAIAgent._build_perturbation_system_message(None) if mode!='P0' and STR.official_prompt(strategy)
              else OpenAIAgent._build_p0_system_message(None))
    if not wire:f.append('no wire requests')
    from support import REQUEST_EXTRA          # model2: 모든 wire 요청에 REQUEST_EXTRA가 있어야 한다(14B는 빈 dict)
    if any(b.get(k)!=v for b in wire for k,v in REQUEST_EXTRA.items()):f.append('wire request without REQUEST_EXTRA (reasoning_effort none)')
    if any(b['messages'][0].get('role')!='system' or b['messages'][0].get('content')!=expected for b in wire):f.append('system prompt differs from expected official prompt')
    if strategy=='S0a':
        if dl:f.append('S0a must not use StrategyAgent')
        if STR.NOTE_PREFIX in json.dumps(wire,ensure_ascii=False):f.append('note found in S0a requests')
        return f
    if len(dl)!=len(model_exec):f.append(f'delivered messages {len(dl)} != model-issued executed calls {len(model_exec)}')
    per_call={}
    for r in retries:per_call.setdefault(len(per_call),r)
    for i,d in enumerate(dl):
        if not d['content'].startswith(d['body']) or d['body']!=json.dumps(d['delivered_result'],ensure_ascii=False):f.append(f'delivered[{i}] body mismatch')
        err=STR.is_error(d['first_result'])
        if strategy=='S0b' and d['note']:f.append(f'delivered[{i}] S0b has a note')
        if STR.base(strategy) in ('S1','S2'):
            if bool(d['note'])!=(d['auto_retries']>0):f.append(f'delivered[{i}] note/retry mismatch')
            if err and d['auto_retries']==0:f.append(f'delivered[{i}] error without auto retry')
            if d['auto_retries']>STR.MAX_AUTO_RETRIES[STR.base(strategy)]:f.append(f'delivered[{i}] too many retries')
        if STR.base(strategy) in ('S3','S4'):
            if bool(d['note'])!=err:f.append(f'delivered[{i}] note/error mismatch')
            if d['note'] and (STR.base(strategy)=='S4')!=d['note'].endswith(STR.T_S4_OPTIONS):f.append(f'delivered[{i}] options line rule')
        if d['tool_call_id'] in wire_tools and wire_tools[d['tool_call_id']]!=d['content']:f.append(f'delivered[{i}] differs from what was sent')
    last_needs=[d for d in dl if d['tool_call_id'] not in wire_tools]
    if len(last_needs)>1:f.append('more than one delivered message never sent to the model')
    f+=s5h_checks(dest,strategy,run,trace,led,dl,wire_tools)
    f+=s6h_checks(dest,strategy,dl,wire)
    return f

def s6h_checks(dest,strategy,dl,wire):
    """c2_e2_20261204: S6h 안내 문장은 자동 재시도도 실패한 전달 메시지의 노트 끝에만 있고, 다른 곳(성공한 재시도, 다른 조건, 그 이전 요청)에는 없다."""
    f=[];G=STR.T_S6_GUIDE;recs=jsonl(dest/'s6h_guidance.jsonl')
    want=[d['tool_call_id'] for d in dl if strategy=='S6h' and d['auto_retries']>0 and STR.is_error(d['delivered_result'])]
    for i,d in enumerate(dl):
        exp=STR.T_S2+('\n'+STR.T_S2_FAILED+('\n'+G if strategy=='S6h' else '') if STR.is_error(d['delivered_result']) else '') if d['auto_retries'] else None
        if strategy in ('S2h','S5h','S6h') and d['note']!=exp:f.append(f'delivered[{i}] note text differs from the template')
        if (G in (d['content'] or ''))!=(d['tool_call_id'] in want):f.append(f'delivered[{i}] S6h guidance exposure rule')
    if [r['tool_call_id'] for r in recs]!=want:f.append('s6h_guidance.jsonl differs from failed retries')
    first={}
    for n,b in enumerate(wire,1):
        for m in b['messages']:
            if m.get('role')=='tool' and G in str(m.get('content')):
                first.setdefault(m['tool_call_id'],n)
                if m['tool_call_id'] not in want:f.append('S6h guidance sent on an unexpected tool message')
            elif m.get('role') in ('system','user') and G in str(m.get('content')):f.append('S6h guidance in a system/user message')
    return f

def s5h_checks(dest,strategy,run,trace,led,dl,wire_tools):
    """S5h (strongrule_c1_14b_20261123): the harness stop happens exactly when an automatic retry also failed; the failed-retry tool message
    is never sent to the model; no model request after the terminating call; the only final answer is the fixed text built from the tool name
    and the retry's error text; RUN.json marks harness_terminated / final_answer_source='harness'. Other conditions: no termination record."""
    f=[];stops=jsonl(dest/'harness_termination.jsonl')
    if strategy!='S5h':
        return ['harness_termination record in a non-S5h condition'] if stops or run.get('harness_terminated') else []
    failed=[d for d in dl if d['auto_retries']>0 and STR.is_error(d['delivered_result'])]
    if len(stops)>1 or len(failed)!=len(stops):f.append(f'S5h: failed automatic retries {len(failed)} != harness terminations {len(stops)}')
    if not stops:
        if run.get('harness_terminated') or run.get('final_answer_source')=='harness':f.append('S5h: RUN.json marks a termination without record')
        return f
    st=stops[0]
    if not dl or dl[-1]['tool_call_id']!=st['tool_call_id'] or not failed or failed[0] is not dl[-1]:f.append('S5h: termination is not on the last delivered message')
    if st['tool_call_id'] in wire_tools:f.append('S5h: failed-retry tool message was sent to the model')
    finals=[m.get('content') for m in trace['messages'] if m.get('type')=='final_answer']
    if finals!=[st['final_answer']]:f.append('S5h: trace final answer is not the fixed harness text')
    if st['final_answer']!=STR.T_S5_STOP.format(tool_name=st['tool'],error=STR.error_text(st['retry_result'])):f.append('S5h: fixed text mismatch')
    if run.get('harness_terminated') is not True or run.get('final_answer_source')!='harness' or run.get('stop_reason')!='HARNESS_TERMINATED':f.append('S5h: RUN.json harness fields')
    row=next((r for r in led if r.get('origin')=='model_proposal' and r.get('native_id')==st['tool_call_id']),None)
    reqs=jsonl(dest/'requests.jsonl')
    if row is None or not reqs or max(q['request_index'] for q in reqs)!=row['request_index']:f.append('S5h: model request after the harness termination')
    return f
