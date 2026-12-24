"""E2 분석(읽기 전용, 모델·네트워크 호출 없음). 계획 파일 analysis 절의 정의를 그대로 계산한다. 결과를 보기 전에 작성했다(2026-12-05).
출력: ANALYSIS_E2.json, ANALYSIS_E2_TABLES.md (c2_e2_20261204/). 실행: .venv python -B -s analyze_e2.py"""
import json,math,sys,hashlib
from collections import Counter,defaultdict
from pathlib import Path
E2=Path(__file__).resolve().parent;R=Path('<DATA_DIR>');sys.path.insert(0,str(R/'ToolMaze'));sys.path.insert(0,str(E2))
import e2_aux
def read(p):return json.loads(Path(p).read_text())
def jsonl(p):p=Path(p);return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
P=E2/'EXPERIMENT_PLAN_E2.json';assert hashlib.sha256(P.read_bytes()).hexdigest()==(E2/'EXPERIMENT_PLAN_E2.sha256').read_text().strip()
PLAN=read(P);TASKS={t['task_id']:t for t in PLAN['tasks']};CONDS=['S0a','S2h','S5h','S6h'];GROUPS=['전체','1-to-1','1-to-n']
G=PLAN['s6h']['guidance_sentence']

def mcnemar(b,c):
    n=b+c
    if n==0:return 1.0
    k=min(b,c);return min(1.0,2*sum(math.comb(n,i) for i in range(k+1))/2**n)
def holm(ps):
    o=sorted(range(len(ps)),key=lambda i:ps[i]);adj=[0]*len(ps);run=0
    for r,i in enumerate(o):run=max(run,min(1.0,(len(ps)-r)*ps[i]));adj[i]=run
    return adj

def unit_dir(key,phase,s,m,tid):return E2/f'm_{key}'/phase/s/m/'rep1'/'runs'/tid
def msg_of(resp):
    try:return resp['response']['choices'][0]['message']
    except (KeyError,IndexError,TypeError):return None
def nonempty(msg):return bool(msg and (msg.get('tool_calls') or str(msg.get('content') or '').strip()))

def analyse_run(key,s,m,tid):
    d=unit_dir(key,'main',s,m,tid);run=read(d/'RUN.json');T=TASKS[tid];task=read(T['P1_path' if m=='P1' else 'P2_path'])
    trace=read(run['inference_path']);verdict=read(run['evaluation_path']) if Path(run['evaluation_path']).exists() else None
    led=read(d/'CALL_LEDGER.json');execd=sorted([r for r in led if r['executed']],key=lambda r:r['executed_seq'])
    resps=jsonl(d/'responses.jsonl')
    pc=e2_aux.path_completion(task,trace);mr=e2_aux.metrics_resolved(task,trace,verdict['judgement'] if verdict and 'judgement' in verdict else verdict) if verdict else None
    v=pc['victim'];paths=task['valid_paths']
    alt=set(paths[0]['tools'])^set(paths[1]['tools']);shared=set(paths[0]['tools'])&set(paths[1]['tools'])
    vpath=[p for p in paths if v in p['tools']] if v else [];opaths=[p for p in paths if v and v not in p['tools']]
    other_alt={t for p in opaths for t in p['tools'] if t in alt};same_alt={t for p in vpath for t in p['tools'] if t in alt and t!=v}
    out=dict(model=key,strategy=s,mode=m,task_id=tid,group=T['group'],victim=v,path_completion=pc['completed'],path_reason=pc['reason'],
             metrics_prr_resolved=(mr['prr_resolved']>0) if mr else None,metrics_victim=mr['victim_tool'] if mr else None)
    # 첫 오류(perturbed) 행
    fi=next((i for i,r in enumerate(execd) if r.get('perturbation_status')=='perturbed'),None)
    out['reached']=fi is not None
    if fi is not None:
        fr=execd[fi];assert fr['name']==v,(d,fr['name'],v)
        out.update(first_error_round=fr['request_index'],first_error_origin=fr['origin'])
        # 늦은 활성화(1-to-n): 첫 오류 전에 주입 후보가 아닌 대체 도구 실행
        out['late_activation']=T['group']=='1-to-n' and any(r['name'] in set(T['alt_not_candidate']) for r in execd[:fi])
        # 행동 분류
        ev=fr;cls=None
        if s!='S0a':
            rt=[r for r in execd if r['origin']=='harness_auto_retry' and r.get('retry_of')==fr['native_id']]
            if rt and rt[0]['status']=='EXECUTED_OK':cls='해당 없음: 자동 재시도 성공'
            elif rt and s=='S5h' and run.get('harness_terminated'):cls='실행기 종료'
            elif not rt:cls='비정상: 재시도 기록 없음'
        if cls is None:
            nxt=next((msg_of(x) for x in resps if x['request_index']>ev['request_index'] and nonempty(msg_of(x))),None)
            if nxt is None:cls='다음 응답 없음'
            elif not nxt.get('tool_calls'):cls='중단·보고'
            else:
                n=nxt['tool_calls'][0]['function']['name'];out['next_tool']=n
                cls=('같은 호출' if n==v else '대체 도구: 다른 경로' if n in other_alt else '대체 도구: 같은 경로' if n in same_alt else '그 밖의 도구')
        out['behaviour']=cls
        # 3단계 전환
        after=execd[fi+1:];st1=[r for r in after if r['name'] in other_alt];ok1=[i for i,r in enumerate(after) if r['name'] in other_alt and r['status']=='EXECUTED_OK']
        st3=False
        if ok1:
            k=ok1[0];before={r['name'] for r in execd[:fi+1]+after[:k] if r['status']=='EXECUTED_OK'}
            need=shared-before;okafter={r['name'] for r in after[k+1:] if r['status']=='EXECUTED_OK'};st3=need<=okafter
        out.update(switch1=bool(st1),switch2=bool(ok1),switch3=st3)
    else:
        out.update(behaviour='오류 미도달',late_activation=False,switch1=False,switch2=False,switch3=False)
    out['judge_victim']=(verdict or {}).get('trace_check',{}).get('victim_tool') if verdict else None
    out['judge_victim_differs']=bool(v) and out['judge_victim']!=v
    # 비용
    out.update(official_pass=run.get('official_pass') is True,stop_reason=run.get('stop_reason'),model_requests=run.get('SDK_requests'),tool_calls=run.get('sandbox_dispatches'),
               harness_retries=run.get('harness_auto_retries'),elapsed_sec=run.get('elapsed_sec'),empty_responses=run.get('empty_responses'),
               input_tokens=sum(((x.get('response') or {}).get('usage') or {}).get('prompt_tokens') or 0 for x in resps))
    out['tool_own_errors']=[dict(tool=r['name'],error=(r.get('sandbox_result') or {}).get('error'),origin=r['origin']) for r in execd if r['status']=='EXECUTED_ERROR' and r.get('perturbation_status')!='perturbed']
    # S6h 노출
    if s=='S6h':
        import base64
        g=jsonl(d/'s6h_guidance.jsonl');wire=[json.loads(base64.b64decode(x['body_base64'])) for x in jsonl(d/'wire_requests.jsonl')]
        req=jsonl(d/'requests.jsonl')
        firstreq=next((x['request_index'] for x in req if G in json.dumps(x['request'],ensure_ascii=False)),None)
        out['s6h']=dict(records=g,exposed_rounds=[x['exposed_round'] for x in g],first_request_with_guidance=firstreq,
                        exposure_matches_first_request=(not g and firstreq is None) or (bool(g) and g[0]['exposed_round']==firstreq),
                        guidance_before_failed_retry=bool(firstreq) and (not g or firstreq<g[0]['exposed_round']),
                        retry_success_with_guidance=any(G in str(x.get('content')) for x in jsonl(d/'delivered_tool_messages.jsonl') if x['auto_retries'] and 'error' not in (x['delivered_result'] or {})),
                        failed_retries=sum(1 for x in jsonl(d/'delivered_tool_messages.jsonl') if x['auto_retries'] and isinstance(x['delivered_result'],dict) and 'error' in x['delivered_result']))
    else:
        out['s6h_text_present']=G in (d/'requests.jsonl').read_text() if (d/'requests.jsonl').exists() else False
    return out

def model_analysis(key):
    M=E2/f'm_{key}';p0=jsonl(M/'UNIT_LOG_P0.jsonl');mn=jsonl(M/'UNIT_LOG_main.jsonl')
    if not p0:return dict(model=key,status='not_started')
    st0=read(M/'RUN_STATE_P0.json');stm=read(M/'RUN_STATE_main.json') if (M/'RUN_STATE_main.json').exists() else None
    p0rows=[]
    for r in p0:
        d=unit_dir(key,'P0','S0a','P0',r['task_id']);run=read(d/'RUN.json') if (d/'RUN.json').exists() else {}
        p0rows.append(dict(task_id=r['task_id'],outcome=r['outcome'],official_pass=run.get('official_pass'),stop_reason=run.get('stop_reason'),elapsed_sec=run.get('elapsed_sec'),
                           model_requests=run.get('SDK_requests'),tool_own_errors=None,timeout_flagged=r.get('timeout_flagged'),ps_after=r.get('ps_after')))
    passed=[x['task_id'] for x in p0rows if x['outcome']=='OK' and x['official_pass'] is True]
    runs=[];notexec=[];nonok=[]
    for r in mn:
        if r['outcome']=='NOT_EXECUTED_P0_NOT_PASSED':notexec.append(r['unit']);continue
        if r['outcome']!='OK':nonok.append(dict(unit=r['unit'],outcome=r['outcome'],detail=r.get('integrity_failures') or r.get('run_status')))
        d=unit_dir(key,'main',r['strategy'],r['mode'],r['task_id'])
        try:x=analyse_run(key,r['strategy'],r['mode'],r['task_id']);x['outcome']=r['outcome'];x['timeout_flags']=r.get('timeout_flags');x['ps_after']=r.get('ps_after')
        except Exception as e:x=dict(model=key,strategy=r['strategy'],mode=r['mode'],task_id=r['task_id'],group=TASKS[r['task_id']]['group'],outcome=r['outcome'],official_pass=False,analysis_error=f'{type(e).__name__}: {e}')
        runs.append(x)
    complete=stm is not None and stm['status']=='completed'
    idx={(x['task_id'],x['mode'],x['strategy']):x for x in runs}
    def ok(t,m,s):x=idx.get((t,m,s));return bool(x and x['outcome']=='OK' and x['official_pass'])
    def tasks_of(g):return [t for t in passed if g=='전체' or TASKS[t]['group']==g]
    tables=dict(primary={},p1={},both={},path={},behaviour={},switch={},victim={},round={},not_reached={},late={},judge_victim={},cost={},metrics_agree={})
    for g in GROUPS:
        ts=tasks_of(g);n=len(ts)
        tables['primary'][g]={s:dict(n=n,pass_=sum(ok(t,'P2',s) for t in ts)) for s in CONDS}
        tables['p1'][g]={s:dict(n=n,pass_=sum(ok(t,'P1',s) for t in ts)) for s in CONDS}
        tables['both'][g]={s:dict(n=n,pass_=sum(ok(t,'P1',s) and ok(t,'P2',s) for t in ts)) for s in CONDS}
        for m in ('P1','P2'):
            rs={s:[idx[(t,m,s)] for t in ts if (t,m,s) in idx] for s in CONDS}
            tables['path'].setdefault(m,{})[g]={s:dict(n=n,completed=sum(bool(x.get('path_completion')) for x in rs[s]),not_reached=sum(not x.get('reached',False) for x in rs[s])) for s in CONDS}
            tables['metrics_agree'].setdefault(m,{})[g]={s:dict(n=len(rs[s]),agree=sum(x.get('path_completion')==x.get('metrics_prr_resolved') for x in rs[s] if x.get('reached')),reached=sum(bool(x.get('reached')) for x in rs[s])) for s in CONDS}
            tables['behaviour'].setdefault(m,{})[g]={s:dict(Counter(x.get('behaviour','분석 오류') for x in rs[s])) for s in CONDS}
            tables['switch'].setdefault(m,{})[g]={s:dict(n=n,s1=sum(bool(x.get('switch1')) for x in rs[s]),s2=sum(bool(x.get('switch2')) for x in rs[s]),s3=sum(bool(x.get('switch3')) for x in rs[s])) for s in CONDS}
            tables['victim'].setdefault(m,{})[g]={s:dict(Counter(str(x.get('victim')) for x in rs[s])) for s in CONDS}
            tables['round'].setdefault(m,{})[g]={s:dict(sorted(Counter(x['first_error_round'] for x in rs[s] if x.get('reached')).items())) for s in CONDS}
            tables['not_reached'].setdefault(m,{})[g]={s:sum(not x.get('reached',False) for x in rs[s]) for s in CONDS}
            tables['late'].setdefault(m,{})[g]={s:sum(bool(x.get('late_activation')) for x in rs[s]) for s in CONDS}
            tables['judge_victim'].setdefault(m,{})[g]={s:sum(bool(x.get('judge_victim_differs')) for x in rs[s]) for s in CONDS}
            def cost(xs):
                if not xs:return None
                ps=sum(x['outcome']=='OK' and x['official_pass'] for x in xs);req=sum(x.get('model_requests') or 0 for x in xs)
                av=lambda k:round(sum(x.get(k) or 0 for x in xs)/len(xs),2)
                return dict(runs=len(xs),model_requests=av('model_requests'),tool_calls=av('tool_calls'),input_tokens=av('input_tokens'),elapsed_sec=av('elapsed_sec'),
                            harness_retries=av('harness_retries'),passes=ps,requests_per_pass=round(req/ps,2) if ps else '산출 불가')
            tables['cost'].setdefault(m,{})[g]={s:cost(rs[s]) for s in CONDS}
    ts=tasks_of('전체');tests=[]
    for a,b,lab in PLAN['analysis']['tests']['comparisons']:
        bb=sum(ok(t,'P2',a) and not ok(t,'P2',b) for t in ts);cc=sum(ok(t,'P2',b) and not ok(t,'P2',a) for t in ts)
        tests.append(dict(comparison=f'{a} vs {b}',label=lab,b=bb,c=cc,b_def=f'{a} 통과·{b} 불통과',c_def=f'{b} 통과·{a} 불통과',p=mcnemar(bb,cc)))
    for t,a in zip(tests,holm([t['p'] for t in tests])):t['p_holm']=a
    s6=[x for x in runs if x['strategy']=='S6h' and 's6h' in x]
    s6v=dict(runs=len(s6),with_guidance=sum(bool(x['s6h']['records']) for x in s6),exposed_round_matches=sum(x['s6h']['exposure_matches_first_request'] for x in s6),
             guidance_before_failed_retry=sum(x['s6h']['guidance_before_failed_retry'] for x in s6),retry_success_with_guidance=sum(x['s6h']['retry_success_with_guidance'] for x in s6),
             failed_retries_without_record=sum(x['s6h']['failed_retries']!=len(x['s6h']['records']) for x in s6),
             other_conditions_with_guidance=sum(bool(x.get('s6h_text_present')) for x in runs if x['strategy']!='S6h'),
             exposure_rounds={f"{x['task_id']}/{x['mode']}":x['s6h']['exposed_rounds'] for x in s6 if x['s6h']['records']})
    exc=dict(p0_not_ok=[x for x in p0rows if x['outcome']!='OK'],main_not_ok=nonok,not_executed=notexec,
             max_rounds=[f"{x['task_id']}/{x['mode']}/{x['strategy']}" for x in runs if x.get('stop_reason')=='MAX_ROUNDS'],
             p0_max_rounds=[x['task_id'] for x in p0rows if x['stop_reason']=='MAX_ROUNDS'],
             other_stop=[(f"{x['task_id']}/{x['mode']}/{x['strategy']}",x.get('stop_reason')) for x in runs if x.get('stop_reason') not in ('FINAL_ANSWER','MAX_ROUNDS','HARNESS_TERMINATED')],
             timeouts=[dict(unit=f"{x['task_id']}/{x['mode']}/{x['strategy']}",**{k:x['timeout_flags'][k] for k in ('sdk_http_retries','wire_without_response','sdk_call_errors','agent_transport_retries','empty_rerequests')}) for x in runs if x.get('timeout_flags') and (x['timeout_flags']['flagged'] or x['timeout_flags']['empty_rerequests'])],
             p0_timeouts=[x['task_id'] for x in p0rows if x.get('timeout_flagged')],
             tool_own_errors=[dict(unit=f"{x['task_id']}/{x['mode']}/{x['strategy']}",errors=x['tool_own_errors']) for x in runs if x.get('tool_own_errors')],
             analysis_errors=[(f"{x['task_id']}/{x['mode']}/{x['strategy']}",x['analysis_error']) for x in runs if 'analysis_error' in x],
             ps_unequal=[x['task_id'] for x in p0rows if x['ps_after'] and x['ps_after'].get('found') and not x['ps_after'].get('equal')]+[f"{x['task_id']}/{x['mode']}/{x['strategy']}" for x in runs if x.get('ps_after') and x['ps_after'].get('found') and not x['ps_after'].get('equal')],
             ps_not_found=sum(1 for x in p0rows if x['ps_after'] and not x['ps_after'].get('found'))+sum(1 for x in runs if x.get('ps_after') and not x['ps_after'].get('found')))
    return dict(model=key,model_name=PLAN['models'][key]['model'],p0_state=st0['status'],main_state=stm['status'] if stm else None,main_complete=complete,
                p0=p0rows,p0_passed=passed,p0_pass_groups={g:len(tasks_of(g)) for g in GROUPS},main_units_logged=len(mn),executed_runs=len(runs),
                tables=tables,tests=tests,s6h_verification=s6v,exceptions=exc,runs=runs)

if __name__=='__main__':
    out=dict(plan_sha256=(E2/'EXPERIMENT_PLAN_E2.sha256').read_text().strip(),models={k:model_analysis(k) for k in PLAN['model_order']})
    (E2/'ANALYSIS_E2.json').write_text(json.dumps(out,ensure_ascii=False,indent=1,default=str)+'\n')
    for k,v in out['models'].items():print(k,{x:v.get(x) for x in ('p0_state','main_state','executed_runs','p0_pass_groups')})
