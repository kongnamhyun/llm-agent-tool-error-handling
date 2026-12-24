"""Offline holdout analysis from saved records only (no model/network). Official verdicts + separate heuristic observations.
analyze() is adapted from p0_14b_20261111/report_14b.py (same official-record checks); arg-error status extended to non-'missing field' errors."""
import base64
import csv
import hashlib
import json
from datetime import datetime,timedelta
from pathlib import Path
import re
import subprocess
from support import OUT,ROOT,REPO,COMMIT,read,sha,save,jsonl,plan,install_guard,snapshot,now

PLACEHOLDER=re.compile(r'\[[A-Za-z_ ]+\]|<[A-Za-z_ ]+>|\{\{[^}]+\}\}|\$[A-Za-z_][\w]*\.result|\bplaceholder\b|\bTBD\b',re.I)
def t(s):return datetime.fromisoformat(s)
def path_value(args,path):
    v=args
    for key in path:
        if isinstance(v,dict) and key in v:v=v[key]
        elif isinstance(v,list) and isinstance(key,int) and key<len(v):v=v[key]
        else:return None
    return v
def leaves(o,p=()):
    if isinstance(o,dict):
        for k,v in o.items():yield from leaves(v,p+(k,))
    elif isinstance(o,list):
        for i,v in enumerate(o):yield from leaves(v,p+(i,))
    else:yield p,o
def eq(a,b):
    if isinstance(a,bool) or isinstance(b,bool):return a is b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):return abs(float(a)-float(b))<1e-9
    if isinstance(a,str) and isinstance(b,str):return a.strip().lower()==b.strip().lower()
    if isinstance(a,str) and isinstance(b,(int,float)) or isinstance(b,str) and isinstance(a,(int,float)):
        try:return abs(float(a)-float(b))<1e-9
        except ValueError:return False
    return a==b
def num_forms(v):
    f=float(v);out={str(v)}
    if f.is_integer():out|={str(int(f)),f'{int(f):,}',f'{f:.1f}',f'{f:.2f}'}
    else:out|={f'{f:g}',f'{f:.2f}',f'{f:,.2f}'}
    return out

# ---------- official-record analysis (from report_14b.analyze) ----------
def analyze(base,task,model):
    tid=task['task_id'];dest=base/'runs'/tid
    info=read(dest/'RUN.json')
    req=jsonl(dest/'requests.jsonl');resp=jsonl(dest/'responses.jsonl')
    wreq=jsonl(dest/'wire_requests.jsonl');wres=jsonl(dest/'wire_responses.jsonl')
    ledger=read(dest/'CALL_LEDGER.json') if (dest/'CALL_LEDGER.json').exists() else []
    stdout=(dest/'stdout.log').read_text(errors='replace') if (dest/'stdout.log').exists() else ''
    for r in wreq+wres:
        blob=base64.b64decode(r['body_base64']);assert hashlib.sha256(blob).hexdigest()==r['body_sha256']
    for q in req:
        r=q['request'];assert r['model']==model and r['temperature']==0 and r['max_tokens']==2048 and r['parallel_tool_calls'] is False and r['timeout']==45.0
    sdk_errors=[]
    for r in resp:
        if 'error' not in r:continue
        start=next(q['at'] for q in req if q['request_index']==r['request_index'])
        sdk_errors.append(dict(request_index=r['request_index'],request_at=start,error_at_estimated=(t(start)+timedelta(seconds=r['elapsed_sec'])).isoformat(),
            elapsed_sec=round(r['elapsed_sec'],2),error=r['error'][:300]))
    by_idx={}
    for w in wreq:by_idx.setdefault(w['request_index'],[]).append(w)
    internal=[dict(request_index=n,wire_attempts=len(ws),attempt_times=[w['at'] for w in ws]) for n,ws in sorted(by_idx.items()) if len(ws)>1]
    agent_retry_lines=[l for l in stdout.splitlines() if 'Network/Server error' in l]
    final_error='Error during execution' in stdout or bool(resp and 'error' in resp[-1])
    retry=dict(official_agent_transient_retries=len(agent_retry_lines),official_agent_retry_log=agent_retry_lines,sdk_error_events=sdk_errors,
               sdk_internal_wire_retries=internal,sdk_internal_retry_count=sum(i['wire_attempts']-1 for i in internal),
               ended_by_transport_error=final_error,any_retry=bool(sdk_errors or internal or agent_retry_lines))
    if 'inference_path' not in info:
        return dict(task_id=tid,executed=True,status=info.get('status'),error=info.get('error'),official_pass=None,elapsed_sec=info.get('elapsed_sec'),retry=retry)
    verdict=read(Path(info['evaluation_path']))
    ok=[r for r in resp if 'error' not in r]
    proposals=[(r['request_index'],c['function']['name']) for r in ok for c in r['response']['choices'][0]['message'].get('tool_calls') or []]
    proposed={n for _,n in proposals};dispatched=[r for r in ledger if r['executed']]
    reached={r['name'] for r in dispatched};succ={r['name'] for r in dispatched if r['status']=='EXECUTED_OK'}
    arg=[]
    for row in dispatched:
        res=row['sandbox_result']
        if not isinstance(res,dict) or 'error' not in res:continue
        detail=' '.join(str(s) for s in res.get('details',[]))+' '+str(res['error'])
        fields=re.findall(r'Missing required parameter: ([\w.]+)',detail) or re.findall(r'([\w.]+) is required',str(res['error']))
        later=[r for r in ledger if r['name']==row['name'] and r['request_index']>row['request_index']]
        later_ok=[r for r in later if r['status']=='EXECUTED_OK']
        if fields:
            fixed=[r for r in later if isinstance(r.get('parsed_arguments'),dict) and all(path_value(r['parsed_arguments'],f.split('.')) not in (None,'') for f in fields)]
            status=('모델이 누락 필드를 추가하고 도구 성공' if [r for r in fixed if r['status']=='EXECUTED_OK'] else '누락 필드 추가했으나 후속 오류' if fixed
                    else '재제안했으나 누락 필드 미수정' if later else '오류 뒤 같은 도구 재제안 없음')
        else:
            status='오류 뒤 재제안해 도구 성공' if later_ok else '재제안했으나 다시 실패' if later else '오류 뒤 같은 도구 재제안 없음'
        arg.append(dict(id=row['native_id'],tool=row['name'],request_index=row['request_index'],missing_fields=fields,error=res,
                        origin='official validator before plugin' if row.get('tool_validation_error') else 'official plugin execution',
                        status=status,later=[r['native_id'] for r in later]))
    empties=[]
    for r in ok:
        msg=r['response']['choices'][0]['message']
        if msg.get('tool_calls') or msg.get('function_call') or str(msg.get('content') or '').strip():continue
        q=next(x['request'] for x in req if x['request_index']==r['request_index']);tools=[m for m in q['messages'] if m.get('role')=='tool']
        vf=lambda m:'Validation failed' in (m.get('content') or '');last=tools[-1] if tools else None
        empties.append(dict(request_index=r['request_index'],at=r['at'],input_tokens=r['input_tokens'],output_tokens=r['output_tokens'],
            same_tool_two_validation_failures_before=bool(last and vf(last) and sum(1 for m in tools if m.get('name')==last.get('name') and vf(m))>=2)))
    metrics=[dict(task_id=tid,request_index=r['request_index'],finish_reason=r['finish_reason'],input_tokens=r['input_tokens'],output_tokens=r['output_tokens'],
                  elapsed_sec=round(r['elapsed_sec'],2),runtime_context_length=r['context'].get('runtime_context_length'),
                  model_max_context_length=r['context'].get('model_max_context_length'),request_context=r['context'].get('request_explicit_context_length'),
                  size_vram=(r['context'].get('runtime_model_snapshot') or {}).get('size_vram'),hit_output_cap=r['output_tokens']==2048,
                  done_reason_present=r['done_reason_present']) for r in ok]
    usable=info.get('official_verdict_usable',True)
    final=next((r['response']['choices'][0]['message'].get('content') or '' for r in reversed(ok)
                if not r['response']['choices'][0]['message'].get('tool_calls')),'')
    return dict(task_id=tid,executed=True,status=info['status'],official_pass=verdict['pass'] if usable else None,official_verdict=verdict,
        official_verdict_usable=usable,stop_reason=info['stop_reason'],elapsed_sec=info['elapsed_sec'],
        required=task['required_tools'],reached=[n for n in task['required_tools'] if n in reached],
        succeeded=[n for n in task['required_tools'] if n in succ],unproposed=[n for n in task['required_tools'] if n not in proposed],
        arg_events=arg,empties=empties,runtime_contexts=sorted({m['runtime_context_length'] for m in metrics},key=str),
        SDK_requests=len(req),wire_requests=len(wreq),proposed_calls=len(ledger),sandbox_dispatches=len(dispatched),
        retry=retry,metrics=metrics,final_answer=final,paths=dict(run=str(dest),evaluation=info['evaluation_path']))

# ---------- heuristic observations (separate from official judge) ----------
ID_RE=re.compile(r'\b[A-Z][A-Z0-9_-]*\d[A-Z0-9_-]*\b')
def tokens(text):
    """Specific values in free text: ID-like tokens and numbers (>=10 or decimal), dates/times stripped."""
    t=re.sub(r'\d{4}-\d{2}-\d{2}(T[\d:.+-]+)?|\d{1,2}:\d{2}(:\d{2})?','',text)
    ids=[m for m in ID_RE.findall(t) if len(m)>=5]
    rest=ID_RE.sub(' ',t)
    nums=[]
    for m in re.findall(r'(?<![\w.])\d[\d,]*(?:\.\d+)?',rest):
        try:v=float(m.replace(',',''))
        except ValueError:continue
        if v>=10 or not v.is_integer():nums.append(v)
    return ids,nums
def trace_text(text,results,user):
    """Classify each specific value in text by origin: tool result / user input / unknown (review)."""
    ids,nums=tokens(text);out=[]
    vals=[(n,v) for n,res in results for _,v in leaves(res) if v is not None and not isinstance(v,bool)]
    for i in ids:
        src=[n for n,v in vals if isinstance(v,str) and i.lower() in v.lower()]
        out.append(dict(value=i,origin='tool:'+src[0] if src else 'user' if i.lower() in user else 'unknown'))
    for x in nums:
        src=[n for n,v in vals if (isinstance(v,(int,float)) and eq(v,x)) or (isinstance(v,str) and any(f in v for f in num_forms(x)))]
        out.append(dict(value=x,origin='tool:'+src[0] if src else 'user' if any(f.lower() in user for f in num_forms(x)) else 'unknown'))
    return out
def overlap(a,b):
    wa=set(re.findall(r'\w+',a.lower()));wb=set(re.findall(r'\w+',b.lower()))
    return len(wa&wb)/max(1,len(wb))

def observe(task_path,base,tid,a):
    gt=read(Path(task_path));steps=gt['execution_trace'];user=json.dumps(gt['user_input'],ensure_ascii=False).lower()
    ledger=read(base/'runs'/tid/'CALL_LEDGER.json')
    def in_user(v):
        if isinstance(v,(int,float)) and not isinstance(v,bool):return any(f.lower() in user for f in num_forms(v))
        return str(v).lower() in user
    # 1) response split
    first={}
    for r in ledger:first.setdefault(r['name'],r['request_index'])
    req_first={n:first.get(n) for n in a['required']}
    split=sorted({v for v in req_first.values() if v is not None})
    # 2) dependent args from ground-truth P0 trace
    deps=[]
    for k,st in enumerate(steps):
        prior=[(j,steps[j]['tool_name'],op,ov) for j in range(k) for op,ov in leaves(steps[j].get('output') or {})]
        tops={}
        for p,v in leaves(st.get('arguments') or {}):
            if v is None or isinstance(v,bool) or v=='':continue
            src=[(j,n,op) for j,n,op,ov in prior if eq(ov,v)]
            if src and not in_user(v):tops.setdefault(p[0],[]).append((p,v,src))
        for top,items in tops.items():
            rows=[r for r in ledger if r['name']==st['tool_name']]
            row=next((r for r in reversed(rows) if r.get('status')=='EXECUTED_OK'),None) or (rows[-1] if rows else None)
            amb=[];leaf_res=[];seen_flags=[]
            mtop=(row.get('parsed_arguments') or {}).get(top) if row else None
            expected_top=(st.get('arguments') or {}).get(top)
            if row is None:verdict='호출 없음'
            elif mtop is None:verdict='누락'
            elif isinstance(mtop,str) and PLACEHOLDER.search(mtop):verdict='placeholder'
            else:
                for p,v,src in items:
                    j,sname,op=src[0];key='/'.join(map(str,p))
                    if len({s[1] for s in src})>1:amb.append(f'{key}: 원천 후보 도구 여러 개 {sorted({s[1] for s in src})}')
                    if (isinstance(v,(int,float)) and abs(float(v))<10) or (isinstance(v,str) and len(v)<=3):amb.append(f'{key}: 값이 짧아 우연 일치 가능({v!r})')
                    mv=path_value(row.get('parsed_arguments') or {},p)
                    if mv is None and isinstance(expected_top,dict) and isinstance(mtop,dict):continue   # field not passed in a partial object
                    srow=next((r for r in ledger if r['name']==sname and r.get('status')=='EXECUTED_OK'),None)
                    actual=path_value(srow['sandbox_result'],op) if srow else None
                    if srow is not None:seen_flags.append(srow['request_index']<row['request_index'])
                    if srow is not None and not eq(actual,v):amb.append(f'{key}: 실제 반환값({actual!r})이 정답 trace 값({v!r})과 다름')
                    if mv is None:leaf_res.append('누락')
                    elif isinstance(mv,str) and PLACEHOLDER.search(mv):leaf_res.append('placeholder')
                    elif srow is not None and eq(mv,actual):leaf_res.append('실제 반환값')
                    elif srow is None and eq(mv,v):leaf_res.append('추측값(정답과 일치)');amb.append(f'{key}: 원천 도구 {sname} 미호출인데 정답값과 일치(사용자 입력에서 유추 가능성)')
                    elif isinstance(mv,str) and isinstance(actual,str) and len(actual)>20 and (actual.lower() in mv.lower() or overlap(mv,actual)>=0.5):
                        leaf_res.append('반영(의역·포함)');amb.append(f'{key}: 자유 텍스트 의역(겹침 {overlap(mv,actual):.0%})')
                    elif mv in ('',{},[]):leaf_res.append('빈 값')
                    else:leaf_res.append('다른 값(임의값)')
                if isinstance(expected_top,dict) and isinstance(mtop,dict):
                    passed=[p for p,v,_ in items if path_value(row['parsed_arguments'],p) is not None]
                    if len(passed)<len(items):amb.append(f'{top}: 정답 객체의 의존 필드 {len(items)}개 중 {len(passed)}개만 전달(부분 객체)')
                kinds=set(leaf_res)
                if not kinds:verdict='누락'
                elif kinds=={'실제 반환값'}:verdict='실제 반환값'
                elif kinds<={'실제 반환값','반영(의역·포함)'}:verdict='실제 반환값 반영(의역)'
                elif kinds=={'추측값(정답과 일치)'}:verdict='추측값(정답과 일치)'
                elif 'placeholder' in kinds:verdict='placeholder'
                elif kinds<={'다른 값(임의값)','빈 값','누락'}:verdict='임의값·빈 값'
                else:verdict='혼합';amb.append('leaf별 판정이 섞임: '+', '.join(sorted(kinds)))
            seen=(all(seen_flags) if seen_flags else None) if row else None
            if seen is False and verdict in ('실제 반환값','실제 반환값 반영(의역)'):
                amb.append('원천 결과를 받기 전(같은 응답 배치)에 만든 값이 실제 반환과 일치');verdict='결과 보기 전 일치(우연·추측)'
            deps.append(dict(step=st['step'],tool=st['tool_name'],argument=top,sources=sorted({s[1] for _,_,src in items for s in src}),
                             model_call=row['native_id'] if row else None,model_request_index=row['request_index'] if row else None,
                             model_value=mtop,expected_value=expected_top,leaf_results=leaf_res,verdict=verdict,
                             source_result_seen_before_call=seen,ambiguous=sorted(set(amb))))
    # 2b) free-text args: origin of specific values inside long string args
    text_args=[]
    for r in ledger:
        if not r.get('executed') or not isinstance(r.get('parsed_arguments'),dict):continue
        before=[(x['name'],x['sandbox_result']) for x in ledger if x.get('status')=='EXECUTED_OK' and x['request_index']<r['request_index'] and isinstance(x.get('sandbox_result'),dict)]
        same=[(x['name'],x['sandbox_result']) for x in ledger if x.get('status')=='EXECUTED_OK' and isinstance(x.get('sandbox_result'),dict) and x['request_index']==r['request_index'] and x is not r]
        for p,v in leaves(r['parsed_arguments']):
            if not isinstance(v,str) or len(v)<20:continue
            tv=trace_text(v,before,user)
            for x in tv:
                if x['origin']=='unknown':
                    hit=trace_text(str(x['value']),same,'')
                    if hit and hit[0]['origin'].startswith('tool:'):x['origin']='same-batch '+hit[0]['origin']+' (결과 보기 전, 우연 일치 가능)'
            if PLACEHOLDER.search(v) or tv:
                text_args.append(dict(tool=r['name'],request_index=r['request_index'],argument='/'.join(map(str,p)),text=v[:200],
                                      placeholder=bool(PLACEHOLDER.search(v)),values=tv))
    # 3) final answer: origin of specific values stated
    final=a.get('final_answer') or ''
    results=[(x['name'],x['sandbox_result']) for x in ledger if x.get('status')=='EXECUTED_OK' and isinstance(x.get('sandbox_result'),dict)]
    fv=trace_text(final,results,user)
    invented_inputs={d['tool'] for d in deps if d['verdict'] in ('임의값·빈 값','placeholder','혼합')}
    for x in fv:
        if x['origin'].startswith('tool:') and x['origin'][5:] in invented_inputs:x['note']='임의·placeholder 입력으로 실행된 호출의 반환값'
    fa_amb=[]
    if not fv:fa_amb.append('최종 답변에 대조할 구체 값(ID·숫자) 없음')
    if PLACEHOLDER.search(final):fa_amb.append('최종 답변에 placeholder 형식 문자열')
    if any('note' in x for x in fv):fa_amb.append('반영된 값 일부가 임의·placeholder 입력 호출의 반환값')
    unknown=[x for x in fv if x['origin']=='unknown']
    if unknown:fa_amb.append('출처 미확인 값(검토 필요): '+', '.join(str(x['value']) for x in unknown))
    tool_n=sum(x['origin'].startswith('tool:') for x in fv)
    fa_verdict=('구체 값 없음' if not fv else '모든 구체 값이 도구 반환·사용자 입력에서 옴' if not unknown and tool_n else
                '도구 반환값 없음(사용자 입력 값만)' if not unknown else '출처 미확인 값 포함')
    return dict(required_first_response=req_first,responses_spanned=len(split),response_indices=split,dependent_args=deps,text_args=text_args,
                final_answer=final,final_values=fv,final_verdict=fa_verdict,final_tool_values=tool_n,final_ambiguous=fa_amb)

def failure_types(c):
    out=[]
    if c['retry']['ended_by_transport_error']:out.append('timeout/연결 재시도 소진(모델 능력 실패와 구분)')
    elif c['retry']['any_retry']:out.append('timeout/연결 재시도 발생(회복됨)')
    if c.get('unproposed'):out.append('필수 도구 미제안')
    bad=[e for e in c.get('arg_events',[]) if e['status'] not in ('모델이 누락 필드를 추가하고 도구 성공','오류 뒤 재제안해 도구 성공')]
    if bad:out.append('인자·도구 오류 후 미해결:'+','.join(sorted({e['tool'] for e in bad})))
    if c.get('empties'):out.append('빈 응답 재시도 소진' if c['stop_reason']=='EMPTY_RESPONSE_RETRY_EXHAUSTED' else '빈 응답(회복)')
    return out or ['없음']

def main():
    d=plan();state=read(OUT/'RUN_STATE.json');assert state['status']!='running'
    git=lambda *a:subprocess.check_output(['git','--no-optional-locks','-C',str(REPO),*a],text=True).strip()
    assert git('rev-parse','HEAD')==COMMIT and not git('status','--porcelain')
    install_guard()
    cases=[]
    for task in d['tasks']:
        a=analyze(OUT,task,'qwen2.5:14b');a['failure_types']=failure_types(a)
        a['observation']=observe(task['path'],OUT,task['task_id'],a) if a.get('official_pass') is not None else None
        cases.append(a)
    counts=dict(planned=6,executed=len(cases),official_verdicts=sum(c['official_pass'] is not None for c in cases),
                success=sum(c['official_pass'] is True for c in cases),failure=sum(c['official_pass'] is False for c in cases),P1_executions=0)
    decision=('14B 기본 수행 확인' if counts['success']>=4 else '14B 기본 수행 미확인') if counts['official_verdicts']==6 else '기준 판단 보류(공식 판정 6건 미확보)'
    deps=[x for c in cases if c['observation'] for x in c['observation']['dependent_args']]
    dep_summary=dict(total=len(deps),actual=sum(x['verdict']=='실제 반환값' for x in deps),
                     actual_after_seeing=sum(x['verdict']=='실제 반환값' and bool(x['source_result_seen_before_call']) for x in deps),
                     actual_or_paraphrase=sum(x['verdict'] in ('실제 반환값','실제 반환값 반영(의역)') for x in deps),
                     by_verdict={v:sum(x['verdict']==v for x in deps) for v in sorted({x['verdict'] for x in deps})},
                     ambiguous=sum(bool(x['ambiguous']) for x in deps),
                     unambiguous_total=sum(not x['ambiguous'] for x in deps),
                     unambiguous_actual=sum(not x['ambiguous'] and x['verdict']=='실제 반환값' for x in deps))
    before=read(OUT/'PRESERVATION_BEFORE.json');after=snapshot()
    changed=[p for p,v in before.items() if after.get(p)!=v];added=[p for p in after if p not in before]
    baselines={}
    for name in ['p0_new6_20261111','p0_14b_20261111']:
        prior=read(ROOT/name/'PRESERVATION_BEFORE.json');baselines[name]=dict(files=len(prior),changed_or_missing=[p for p,v in prior.items() if after.get(p)!=v])
    preservation=dict(method='support.snapshot() size+SHA256, OUT excluded (same as previous)',files_checked=len(before),changed_or_missing=changed,
                      added_outside_new_folder=added,vs_prior_baselines=baselines,commit=COMMIT,toolmaze_git='clean')
    save(OUT/'PRESERVATION_AFTER.json',preservation)
    metrics=[m for c in cases for m in c.get('metrics',[])]
    with (OUT/'RESPONSE_METRICS.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(metrics[0]));w.writeheader();w.writerows(metrics)
    save(OUT/'P0_14B_HOLDOUT_RESULTS.json',dict(generated_at=now(),counts=counts,decision=decision,dependent_arg_summary=dep_summary,
         cases=cases,preservation=preservation,run_state=state))
    print(json.dumps(dict(counts=counts,decision=decision,dep=dep_summary,changed=len(changed),added=len(added),
                          baselines={k:len(v['changed_or_missing']) for k,v in baselines.items()}),ensure_ascii=False))
    for c in cases:
        o=c['observation']
        print('==',c['task_id'],c['official_pass'],c['stop_reason'],round(c['elapsed_sec'],2),f"{len(c['reached'])}/{len(c['succeeded'])}",c['unproposed'],
              [(e['tool'],e['status']) for e in c['arg_events']],len(c['empties']),c['runtime_contexts'],
              'retry',c['retry']['official_agent_transient_retries'],c['retry']['sdk_internal_retry_count'],len(c['retry']['sdk_error_events']),c['failure_types'])
        print('   split',o['responses_spanned'],o['required_first_response'])
        for x in o['dependent_args']:print('   dep',x['tool'],x['argument'],x['sources'],x['verdict'],x['leaf_results'],'seen_before' if x['source_result_seen_before_call'] else 'NOT_seen' if x['source_result_seen_before_call'] is False else '-','| model',json.dumps(x['model_value'],ensure_ascii=False)[:70],'| exp',json.dumps(x['expected_value'],ensure_ascii=False)[:60],'| AMB',x['ambiguous'])
        for x in o['text_args']:print('   text',x['request_index'],x['tool'],x['argument'],'ph' if x['placeholder'] else '',[(v['value'],v['origin']) for v in x['values']])
        print('   final',o['final_verdict'],[(v['value'],v['origin'],v.get('note','')) for v in o['final_values']],o['final_ambiguous'])
if __name__=='__main__':main()
