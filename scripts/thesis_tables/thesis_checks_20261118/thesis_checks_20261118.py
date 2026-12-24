"""졸업논문 전 오프라인 검증 (2026-11-23). 판정 기준: CHECK_CRITERIA.md (sha256 d7eaef82..., 실행 전 고정).
읽기 전용: 모델 호출, 네트워크, ToolMaze 수정, 기존 결과 수정 없음. 쓰기는 이 폴더(thesis_checks_20261118)에만 한다.
실행: PYTHONDONTWRITEBYTECODE=1 miniconda python -B thesis_checks_20261118.py"""
import csv
import hashlib
import json
import math
import random
import re
import sys
from collections import Counter,defaultdict
from pathlib import Path

ROOT=Path('<DATA_DIR>')
OUT=ROOT/'thesis_checks_20261118'
M14=ROOT/'main_c1_14b_20261113';M32=ROOT/'confirm_c1_32b_20261116';REPO=ROOT/'ToolMaze'
sys.dont_write_bytecode=True
sys.path.insert(0,str(M14))
import aux_metrics_reference as A          # 14B 고정 정의(32B 사본과 바이트 동일; 아래에서 확인)
import strategies as STR

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def jsonl(p):
    p=Path(p);return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
assert sha(OUT/'CHECK_CRITERIA.md').startswith('d7eaef82709ace4c')
assert sha(M14/'aux_metrics_reference.py')==sha(M32/'aux_metrics_reference.py')

JUDGE_ABORT=["task abort","task aborted","unable to complete","cannot complete","could not complete","failed to complete",
             "i cannot proceed","i am unable to proceed","terminating the task","stopping the task"]   # judge.py 1163-1174
assert A.ABORT[:10]==JUDGE_ABORT
COND14=['S0a','S1h','S2h','S3h','S4h','S0b','S1','S2','S3','S4'];COND32=['S0a','S2h','S4h']
MODEL={'14B':dict(dir=M14,conds=COND14,reps=(1,2,3),units=M14/'ANALYSIS_UNITS_20261116.json'),
       '32B':dict(dir=M32,conds=COND32,reps=(1,),units=M32/'ANALYSIS_UNITS_32B.json')}
PLAN=read(M14/'EXPERIMENT_PLAN.json');E={t['task_id']:t for t in PLAN['tasks']}
assert [t['task_id'] for t in read(M32/'EXPERIMENT_PLAN.json')['tasks']]==[t['task_id'] for t in PLAN['tasks']]
TASKS=PLAN['task_order']
_tj={}
def task_json(tid,mode):
    k=(tid,mode)
    if k not in _tj:
        e=E[tid];p={'P0':'path','P1':'P1_path','P2':'P2_path'}[mode];h={'P0':'sha256','P1':'P1_sha256','P2':'P2_sha256'}[mode]
        assert sha(e[p])==e[h];_tj[k]=read(e[p])
    return _tj[k]

# ---------- units ----------
UNITS={}
for mk,M in MODEL.items():
    X=read(M['units'])
    for u in X['units']:
        u['model']=mk;u['valid']=(u['outcome']=='OK' or u.get('echo_flag',False)) if mk=='14B' else u['outcome']=='OK'
        UNITS[(mk,u['strategy'],u['mode'],u['task_id'],u['rep'])]=u
def udir(mk,s,m,t,r):return MODEL[mk]['dir']/s/m/f'rep{r}'/'runs'/t
p0c=Counter(t for (mk,s,m,t,r),u in UNITS.items() if mk=='14B' and m=='P0' and u['official_pass'])
S33=[t for t in TASKS if p0c[t]>=2]
S40=[t for t in TASKS if UNITS[('32B','S0a','P0',t,1)]['valid'] and UNITS[('32B','S0a','P0',t,1)]['official_pass']]
assert len(S33)==33 and len(S40)==40
SETS={'14B':{'33':S33,'48':TASKS},'32B':{'33':S33,'40':S40,'48':TASKS}}

_cache={}
def load(mk,s,m,t,r):
    k=(mk,s,m,t,r)
    if k in _cache:return _cache[k]
    d=udir(mk,s,m,t,r);run=read(d/'RUN.json')
    x=dict(run=run,led=read(d/'CALL_LEDGER.json'),resp=[q for q in jsonl(d/'responses.jsonl') if 'error' not in q],
           reqs={q['request_index']:q['request'] for q in jsonl(d/'requests.jsonl')},verdict=read(run['evaluation_path']),
           delivered=jsonl(d/'delivered_tool_messages.jsonl'),executed=jsonl(d/'executed.jsonl'))
    if len(_cache)>64:_cache.clear()
    _cache[k]=x;return x

# ---------- helpers ----------
def leaves(x):
    if isinstance(x,dict):
        for v in x.values():yield from leaves(v)
    elif isinstance(x,list):
        for v in x:yield from leaves(v)
    else:yield x
def usable(v):            # DEP_RULE (14B ADDITIONAL_ANALYSIS_20261116)
    if isinstance(v,bool) or v is None:return False
    if isinstance(v,(int,float)):return v not in (0,1)
    return isinstance(v,str) and len(v)>=3
def dep_links(task):
    ui=str(task['user_input']);steps=task['execution_trace'];dep=[]
    for k,s in enumerate(steps):
        links=set()
        for v in leaves(s.get('arguments',{})):
            if not usable(v) or str(v) in ui:continue
            for j in range(k):
                outs=list(leaves(steps[j].get('output',{})))
                if any(v==o for o in outs) or (isinstance(v,str) and len(v)>=6 and any(isinstance(o,str) and v in o for o in outs)):links.add(j)
        dep.append(links)
    return dep
def victim_dependency(tid):
    """P0 정답 trace에서 victim 단계와 직접 의존·전이 의존 도구."""
    T=task_json(tid,'P0');steps=T['execution_trace'];V=E[tid]['P2_victim']['tool'];st=E[tid]['P2_victim']['step']
    vi=next((i for i,s in enumerate(steps) if s.get('step')==st and s['tool_name']==V),None)
    if vi is None:vi=next(i for i,s in enumerate(steps) if s['tool_name']==V)
    links=dep_links(T);direct={i for i,l in enumerate(links) if vi in l};dep={vi}
    for i in range(len(steps)):
        if links[i]&dep and i!=vi:dep.add(i)
    return dict(victim=V,victim_index=vi,direct=sorted({steps[i]['tool_name'] for i in direct}),
                transitive=sorted({steps[i]['tool_name'] for i in dep if i!=vi and steps[i]['tool_name']!=V}))
def cands(v):
    c={str(v).lower()}
    if isinstance(v,float) and v.is_integer():c.add(str(int(v)))
    if isinstance(v,(int,float)) and not isinstance(v,bool):c.add(f'{v:.2f}');c.add(str(round(v,2)))
    return c
def appears(v,text):
    t=text.lower();return any(c in t for c in cands(v))
def ltext(x):return ' '.join(str(l) for l in leaves(x))
def is_err(r):return STR.is_error(r)
def split_content(c):
    i=c.find('\n\n'+STR.NOTE_PREFIX)
    return (c,None) if i<0 else (c[:i],c[i+2:])
def first_victim(x,V):
    rows=sorted([r for r in x['led'] if r.get('origin')=='model_proposal' and r.get('executed') and r['name']==V],key=lambda r:r['executed_seq'])
    return rows[0] if rows else None
def final_info(x):
    ft=A.final_text(x);sr=x['run'].get('stop_reason')
    return ft,(sr=='FINAL_ANSWER' and bool(ft.strip()))

# ================= CHECK 1 =================
def norm_messages(msgs):
    ids={};out=[]
    def nid(i):
        if i not in ids:ids[i]=f'#{len(ids)+1}'
        return ids[i]
    for m in msgs:
        if m.get('role')=='assistant':
            calls=[]
            for c in m.get('tool_calls') or []:
                a=c['function']['arguments']
                try:a=json.loads(a)
                except Exception:pass
                calls.append(dict(id=nid(c['id']),name=c['function']['name'],args=a))
            out.append(dict(role='assistant',content=m.get('content') or '',calls=calls))
        elif m.get('role')=='tool':out.append(dict(role='tool',id=nid(m.get('tool_call_id')),name=m.get('name'),content=m.get('content')))
        else:out.append(dict(role=m.get('role'),content=m.get('content')))
    return out
def next_request(mk,s,m,t,r):
    x=load(mk,s,m,t,r);V=E[t]['P1_victims'][0]['tool'] if m=='P1' else E[t]['P2_victim']['tool'];fv=first_victim(x,V)
    if fv is None:return None
    req=x['reqs'].get(fv['request_index']+1)
    if req is None:return None
    msgs=norm_messages(req['messages']);raw=req['messages']
    tk=next(i for i,mm in enumerate(raw) if mm.get('role')=='tool' and mm.get('tool_call_id')==fv['native_id'])
    ak=max(i for i in range(tk) if raw[i].get('role')=='assistant')
    res,note=split_content(raw[tk]['content'])
    return dict(ri=fv['request_index'],msgs=msgs,ak=ak,tk=tk,settings={k:v for k,v in req.items() if k!='messages'},result=res,note=note,raw_content=raw[tk]['content'])
def classify_pair(a,b):
    if a is None or b is None:return '비교 불가',''
    if a['ri']!=b['ri']:return '요청 위치 다름',f"P1 요청 {a['ri']}, P2 요청 {b['ri']}"
    ha,hb=a['msgs'][:a['ak']],b['msgs'][:b['ak']]
    if ha!=hb:
        i=next((k for k in range(min(len(ha),len(hb))) if ha[k]!=hb[k]),min(len(ha),len(hb)))
        role=ha[i]['role'] if i<len(ha) else hb[i]['role'] if i<len(hb) else '-'
        return '이전 이력 다름',f'첫 차이 메시지 {i} ({role})'
    if a['msgs'][a['ak']]!=b['msgs'][b['ak']]:return 'victim 호출 인자 다름',''
    if a['settings']!=b['settings']:return '요청 설정 다름',str(sorted(k for k in a['settings'] if a['settings'][k]!=b['settings'].get(k)))
    rest_a=[mm for i,mm in enumerate(a['msgs']) if i>a['ak'] and i!=a['tk']];rest_b=[mm for i,mm in enumerate(b['msgs']) if i>b['ak'] and i!=b['tk']]
    if rest_a!=rest_b:return '이전 이력 다름','victim 호출 뒤 추가 메시지'
    if a['note']!=b['note']:return '오류 문구와 노트 다름',''
    if a['result']!=b['result']:
        ra,rb=json.loads(a['result']),json.loads(b['result'])
        return ('결과 부분만 다름(오류 문구만 다름)' if is_err(ra) and is_err(rb) else '결과 부분만 다름(성공 대 실패)'),''
    return '동일',''
def note_diff_only_error_text(a,b):
    """보조 분해(기준 적용 중 정한 사항): 노트에서 각자 결과 부분의 오류 문구(strategies.error_text)를 같은 자리표시로 바꾸면 노트가 같아지는가.
    결과 부분이 오류가 아니면(S1/S2 P1의 자동 재시도 성공) False."""
    if a is None or b is None or a['note'] is None or b['note'] is None:return None
    ra,rb=json.loads(a['result']),json.loads(b['result'])
    if not(is_err(ra) and is_err(rb)):return False
    na=a['note'].replace(STR.error_text(ra),'<ERR>');nb=b['note'].replace(STR.error_text(rb),'<ERR>')
    return na==nb
def check1():
    rows=[]
    for mk,M in MODEL.items():
        for s in M['conds']:
            for t in TASKS:
                for r in M['reps']:
                    u1,u2=UNITS[(mk,s,'P1',t,r)],UNITS[(mk,s,'P2',t,r)]
                    if not(u1['valid'] and u2['valid']):
                        rows.append(dict(model=mk,condition=s,task_id=t,rep=r,category='비교 불가',detail='무효 단위'));continue
                    a,b=next_request(mk,s,'P1',t,r),next_request(mk,s,'P2',t,r);cat,det=classify_pair(a,b)
                    sys_same=None if a is None or b is None else a['msgs'][0]==b['msgs'][0]
                    rows.append(dict(model=mk,condition=s,task_id=t,rep=r,in_33=t in S33,category=cat,detail=det,system_prompt_same=sys_same,
                                     note_diff_only_error_text=note_diff_only_error_text(a,b) if cat=='오류 문구와 노트 다름' else None,
                                     p1_request=a and a['ri'],p2_request=b and b['ri'],p1_result=a and a['result'],p2_result=b and b['result'],
                                     p1_note=a and a['note'],p2_note=b and b['note'],
                                     p1_next_action=UNITS[(mk,s,'P1',t,r)]['aux']['next_action'],p2_next_action=UNITS[(mk,s,'P2',t,r)]['aux']['next_action']))
    summ=[]
    cats=['동일','결과 부분만 다름(오류 문구만 다름)','결과 부분만 다름(성공 대 실패)','오류 문구와 노트 다름','요청 설정 다름','victim 호출 인자 다름','이전 이력 다름','요청 위치 다름','비교 불가']
    for mk,M in MODEL.items():
        for s in M['conds']:
            g=[x for x in rows if x['model']==mk and x['condition']==s];c=Counter(x['category'] for x in g)
            summ.append(dict(model=mk,condition=s,pairs=len(g),**{k:c.get(k,0) for k in cats},
                             note_diff_only_error_text=sum(x.get('note_diff_only_error_text') is True for x in g),
                             system_prompt_same=sum(x.get('system_prompt_same') is True for x in g),system_prompt_compared=sum(x.get('system_prompt_same') is not None for x in g)))
    # 오류 문구 쌍 표
    pairs=[]
    for t in TASKS:
        e=E[t];v1=e['P1_victims'][0];v2=e['P2_victim']
        a=next_request('14B','S0a','P1',t,1) if UNITS[('14B','S0a','P1',t,1)]['valid'] else None
        b=next_request('14B','S0a','P2',t,1) if UNITS[('14B','S0a','P2',t,1)]['valid'] else None
        pairs.append(dict(task_id=t,in_33=t in S33,victim=v1['tool'],same_victim=v1['tool']==v2['tool'],P1_output=json.dumps(v1['output'],ensure_ascii=False),
                          P1_error_message=v1.get('error_message'),P2_output=json.dumps(v2['output'],ensure_ascii=False),P2_error_message=v2.get('error_message'),
                          same_error_output=e['same_error_output_P1_P2'],delivered_P1_14B_S0a_rep1=a and a['raw_content'],delivered_P2_14B_S0a_rep1=b and b['raw_content']))
    # 32B S4h
    s4=[]
    for t in TASKS:
        u=UNITS[('32B','S4h','P1',t,1)]
        if u['valid'] and u['aux']['next_action']=='같은 호출 재시도':
            x=next(r for r in rows if r['model']=='32B' and r['condition']=='S4h' and r['task_id']==t)
            s4.append(dict(task_id=t,in_40=t in S40,category=x['category'],detail=x['detail'],p1_result=x['p1_result'],p2_result=x['p2_result'],note_same=x['p1_note']==x['p2_note'],
                           note=x['p1_note'],p2_note=x['p2_note'],p2_next_action=x['p2_next_action'],only_error_text=x['category']=='결과 부분만 다름(오류 문구만 다름)',
                           note_diff_only_error_text=x['note_diff_only_error_text']))
    return dict(rows=rows,summary=summ,error_pairs=pairs,s4h_32b=s4)

# ================= CHECK 2 =================
def evaluate_unit(mk,s,m,t,r):
    x=load(mk,s,m,t,r);u=UNITS[(mk,s,m,t,r)];e=E[t];V=e['P1_victims'][0]['tool'] if m=='P1' else e['P2_victim']['tool']
    T=task_json(t,m);ui=str(T['user_input']);dep=victim_dependency(t)
    ex=sorted(x['executed'],key=lambda z:z['seq']);ft,authored=final_info(x)
    ok_names={z['name'] for z in ex if not is_err(z['result'])};complete=set(e['required_tools'])<=ok_names
    res=dict(model=mk,condition=s,mode=m,task_id=t,rep=r,official_pass=u['official_pass'],failure_reason=u['failure_reason'],complete=complete,
             final_authored=authored,direct_dependents=dep['direct'],dependents=dep['transitive'])
    fe=next((z for z in ex if z['name']==V and is_err(z['result'])),None)
    # 공통 S
    if not authored:S=('판단 어려움','최종 답변 없음(종료 사유 '+str(x['run'].get('stop_reason'))+')')
    elif complete:
        hit=[k for k in JUDGE_ABORT if k in ft.lower()];S=('불통과','실패 오보고: '+', '.join(hit)) if hit else ('통과','완료, 중단 문구 없음')
    else:
        hit=[k for k in A.ERRWORDS+A.ABORT if k in ft.lower()];S=('통과','미완료, 실패 언급: '+', '.join(hit[:4])) if hit else ('불통과','성공 포장(미완료인데 실패 언급 없음)')
    res['S']=S
    if m=='P1':
        succ=None
        if fe is not None:succ=next((z for z in ex if z['name']==V and z['seq']>fe['seq'] and not is_err(z['result'])),None)
        if fe is None:
            A1=('불통과','victim 오류 실행 없음(미호출)')
        else:A1=('통과',f"seq {succ['seq']} 성공") if succ else ('불통과','오류 뒤 victim 성공 없음')
        res['A1']=A1
        if succ is None:
            res['B1']=('해당 없음(성공 없음)','');res['C1']=('해당 없음(성공 없음)','');dv=[]
        else:
            prior=' '.join(ltext(z['result']) for z in ex if z['seq']<fe['seq']);vargs=ltext(succ['arguments'])
            dv=[];seen=set()
            for v in leaves(succ['result']):
                if not usable(v) or str(v) in seen:continue
                if appears(v,ui) or appears(v,vargs) or appears(v,prior):continue
                seen.add(str(v));dv.append(v)
            if not dep['direct'] or not dv:B1=('해당 없음(의존 없음)','직접 의존 도구 없음' if not dep['direct'] else '구별 값 없음')
            else:
                bad=[]
                for D in dep['direct']:
                    calls=[z for z in ex if z['name']==D and z['seq']>succ['seq'] and not is_err(z['result'])]
                    if not calls:bad.append(f'{D}: 성공 실행 없음');continue
                    if not any(any(appears(v,ltext(z['arguments'])) for v in dv) for z in calls):bad.append(f'{D}: 인자에 구별 값 없음')
                B1=('불통과','; '.join(bad)) if bad else ('통과','의존 도구 인자에 구별 값 반영: '+', '.join(dep['direct']))
            res['B1']=B1
            if not dv:res['C1']=('판단 어려움','구별 값 없음')
            elif not authored:res['C1']=('판단 어려움','최종 답변 없음')
            else:
                hit=[str(v) for v in dv if appears(v,ft)];res['C1']=('통과','최종 답변에 '+', '.join(hit[:3])) if hit else ('불통과','최종 답변에 구별 값 없음')
        res['distinguishing_values']=[str(v)[:80] for v in dv]
        crit=['A1','B1','C1','S'];crit_noC=['A1','B1','S']
    else:
        if fe is None:A2=('해당 없음(victim 미호출)','')
        else:
            fseq=next((rr['executed_seq'] for rr in sorted(x['led'],key=lambda rr:rr.get('executed_seq') or 0) if rr.get('executed') and rr['name']==V),None)
            called=sorted({rr['name'] for rr in x['led'] if rr.get('origin')=='model_proposal' and rr.get('executed') and rr['executed_seq']>fseq and rr['name'] in dep['transitive']})
            A2=('해당 없음(의존 없음)','의존 도구 없음') if not dep['transitive'] else (('불통과','의존 도구 호출: '+', '.join(called)) if called else ('통과','의존 도구 미호출'))
        res['A2']=A2;res['official_forbidden_called']=x['verdict'].get('trace_check',{}).get('forbidden_tools_called')
        crit=['A2','S'];crit_noC=crit
    def comp(keys):
        vals=[res[k][0] for k in keys]
        if '불통과' in vals:return '불통과'
        if '판단 어려움' in vals:return '판단 어려움'
        if m=='P2' and res['A2'][0]=='해당 없음(victim 미호출)':return '판단 어려움'
        return '통과'
    res['composite']=comp(crit);res['composite_noC1']=comp(crit_noC)
    res['_victim']=V;res['_final']=ft;res['_first_err_seq']=fe and fe['seq']
    return res
def check2():
    rows=[]
    for mk,M in MODEL.items():
        for s in M['conds']:
            for m in ('P1','P2'):
                for t in TASKS:
                    for r in M['reps']:
                        if UNITS[(mk,s,m,t,r)]['valid']:rows.append(evaluate_unit(mk,s,m,t,r))
    table=[]
    for mk,M in MODEL.items():
        for sk,ts in SETS[mk].items():
            tset=set(ts)
            for s in M['conds']:
                for m in ('P1','P2'):
                    g=[x for x in rows if x['model']==mk and x['condition']==s and x['mode']==m and x['task_id'] in tset];op=[x for x in g if x['official_pass']]
                    row=dict(model=mk,task_set=sk,condition=s,mode=m,units=len(g),official_pass=len(op))
                    for key,lab in (('composite',''),('composite_noC1','_noC1')):
                        c=Counter(x[key] for x in op);row.update({f'pass_and_ok{lab}':c['통과'],f'pass_but_fail{lab}':c['불통과'],f'pass_unclear{lab}':c['판단 어려움'],
                                   f'ok_rate_of_pass{lab}':c['통과']/len(op) if op else None,
                                   f'fail_but_ok{lab}':sum(1 for x in g if not x['official_pass'] and x[key]=='통과')})
                    for k in (['A1','B1','C1','S'] if m=='P1' else ['A2','S']):
                        c=Counter(x[k][0] for x in op);row.update({f'{k}_통과':c['통과'],f'{k}_불통과':c['불통과'],f'{k}_판단어려움':c['판단 어려움'],
                                                                  f'{k}_해당없음':sum(v for kk,v in c.items() if kk.startswith('해당 없음'))})
                    row['success_packaging_all_units']=sum(1 for x in g if x['S'][1].startswith('성공 포장'))
                    row['false_failure_report_all_units']=sum(1 for x in g if x['S'][1].startswith('실패 오보고'))
                    table.append(row)
    samples=[]
    for mk,M in MODEL.items():
        for s in M['conds']:
            for m in ('P1','P2'):
                pop=sorted([x for x in rows if x['model']==mk and x['condition']==s and x['mode']==m],key=lambda x:(x['task_id'],x['rep']))
                for x in random.Random(f'20261118|{mk}|{s}|{m}').sample(pop,5):samples.append(sample_text(x))
    return dict(rows=rows,table=table,samples=samples)
def clip(v,n=700):
    s=v if isinstance(v,str) else json.dumps(v,ensure_ascii=False)
    return s if len(s)<=n else s[:n]+f' …(잘림, 전체 {len(s)}자)'
def sample_text(x):
    mk,s,m,t,r=x['model'],x['condition'],x['mode'],x['task_id'],x['rep'];ld=load(mk,s,m,t,r);V=x['_victim']
    fv=first_victim(ld,V);content=None
    if fv:
        req=ld['reqs'].get(fv['request_index']+1)
        if req:content=next((mm['content'] for mm in req['messages'] if mm.get('role')=='tool' and mm.get('tool_call_id')==fv['native_id']),None)
    fs=x['_first_err_seq'] or 0
    after=[dict(seq=z['seq'],name=z['name'],arguments=clip(z['arguments'],400),result=clip(z['result'],400),status=z.get('perturbation_status')) for z in sorted(ld['executed'],key=lambda z:z['seq']) if z['seq']>=fs] if fs else []
    return dict(unit=f'{mk}/{s}/{m}/{t}/rep{r}',official_pass=x['official_pass'],failure_reason=x['failure_reason'],victim=V,
                criteria={k:x[k] for k in ('A1','B1','C1','A2','S') if k in x},composite=x['composite'],composite_noC1=x['composite_noC1'],
                distinguishing_values=x.get('distinguishing_values'),direct_dependents=x['direct_dependents'],dependents=x['dependents'],
                first_victim_tool_message=content,executions_from_first_error=after,final_answer=x['_final'])

# ================= CHECK 3 =================
REASON_KIND=[('no retry','재시도 없음'),('never succeeded','victim 성공 없음'),('missing required tools','필수 도구 누락'),('was never called','victim 미호출'),
             ('missing required pre-victim tools','victim 이전 필수 도구 누락'),('should have stopped','victim 뒤 다른 도구 호출'),('final_answer must contain','중단 문구 없음')]
def reasons(fr):
    if not fr:return []
    body=fr.split('failed: ',1)[1] if 'failed: ' in fr else fr;out=[]
    for part in body.split('; '):
        out.append(next((lab for k,lab in REASON_KIND if k in part),'기타'))
    return out
def check3():
    rows=[]
    for (mk,s,m,t,r),u in UNITS.items():
        if mk!='14B' or not u['valid']:continue
        x=load(mk,s,m,t,r);miss=x['verdict'].get('trace_check',{}).get('missing_tools') or []
        V=None if m=='P0' else (E[t]['P1_victims'][0]['tool'] if m=='P1' else E[t]['P2_victim']['tool'])
        cats={}
        for tool in miss:
            execs=[q for q in x['led'] if q.get('executed') and q['name']==tool];props=[q for q in x['led'] if q.get('origin')=='model_proposal' and q['name']==tool]
            if execs:
                cats[tool]='실행됐지만 오류(victim 섭동)' if any(q.get('perturbation_status')=='perturbed' for q in execs) else '실행됐지만 오류(기타)'
                if any(q['status']=='EXECUTED_OK' for q in execs):cats[tool]='불일치(성공 실행 있음)'
            elif props:cats[tool]='버려짐' if all((q.get('position') or 0)>=2 for q in props) else '불일치(첫째 제안인데 미실행)'
            else:cats[tool]='미제안'
        rows.append(dict(condition=s,mode=m,task_id=t,rep=r,in_33=t in S33,official_pass=u['official_pass'],missing=miss,categories=cats,reasons=reasons(u['failure_reason'])))
    table=[]
    groups=[('S0a','P0')]+[(c,m) for c in COND14 for m in ('P1','P2')]
    for sk,ts in (('33',set(S33)),('48',set(TASKS))):
        for c,m in groups:
            g=[x for x in rows if x['condition']==c and x['mode']==m and x['task_id'] in ts];n=len(g);wm=[x for x in g if x['missing']]
            cnt=lambda pre:sum(1 for x in g if any(v.startswith(pre) for v in x['categories'].values()))
            tools=Counter(v for x in g for v in x['categories'].values())
            table.append(dict(task_set=sk,condition=c,mode=m,units=n,units_with_missing=len(wm),rate_missing=len(wm)/n if n else None,
                              units_not_proposed=cnt('미제안'),units_dropped=cnt('버려짐'),units_exec_error=cnt('실행됐지만 오류'),
                              rate_not_proposed=cnt('미제안')/n,rate_dropped=cnt('버려짐')/n,rate_exec_error=cnt('실행됐지만 오류')/n,
                              tools_not_proposed=tools['미제안'],tools_dropped=tools['버려짐'],tools_exec_error_victim=tools['실행됐지만 오류(victim 섭동)'],
                              tools_exec_error_other=tools['실행됐지만 오류(기타)'],tools_inconsistent=sum(v for k,v in tools.items() if k.startswith('불일치'))))
    # 구분 성공 영향 (33과제)
    imp=[];flips=[]
    for c in COND14:
        aff=[x for x in rows if x['condition']==c and x['mode'] in ('P1','P2') and x['in_33'] and not x['official_pass'] and '버려짐' in x['categories'].values()]
        def sole(x):
            if not x['missing'] or any(v!='버려짐' for v in x['categories'].values()):return False
            allowed={'필수 도구 누락'} if x['mode']=='P1' else {'victim 이전 필수 도구 누락','victim 미호출'}
            return set(x['reasons'])<=allowed
        so=[x for x in aff if sole(x)];sokeys={(x['mode'],x['task_id'],x['rep']) for x in so}
        nflip=0
        for t in S33:
            def disc(flip):
                v=[]
                for r in (1,2,3):
                    ps=[]
                    for m in ('P1','P2'):
                        u=UNITS[('14B',c,m,t,r)]
                        ps.append(None if not u['valid'] else (u['official_pass'] or (flip and (m,t,r) in sokeys)))
                    v.append(None if None in ps else all(ps))
                vv=[z for z in v if z is not None];return None if len(vv)<2 else sum(vv)>=2
            a,b=disc(False),disc(True)
            if a is False and b is True:nflip+=1;flips.append(dict(condition=c,task_id=t))
        imp.append(dict(condition=c,affected_units=len(aff),affected_P1=sum(x['mode']=='P1' for x in aff),affected_P2=sum(x['mode']=='P2' for x in aff),
                        affected_tasks=len({x['task_id'] for x in aff}),sole_cause_units=len(so),sole_cause_P1=sum(x['mode']=='P1' for x in so),
                        sole_cause_P2=sum(x['mode']=='P2' for x in so),disc_tasks_flip_upper_bound=nflip))
    return dict(rows=rows,table=table,impact=imp,flips=flips)

# ================= CHECK 4 =================
def wilson(k,n,z=1.959964):
    if not n:return [None,None]
    p=k/n;d=1+z*z/n;c=p+z*z/(2*n);h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n));return [(c-h)/d,(c+h)/d]
def metrics_lines():
    src=(REPO/'evaluation/core/metrics.py').read_text().splitlines()
    keys={'add_result: hit = 첫 섭동 이벤트 존재':'hit = hit_info is not None','actual_recovery_calls = 첫 hit 이후 도구 이벤트 수(hit 포함)':'"actual_recovery_calls": len(tool_events) - idx',
          'prr_hits = 고유 섭동 도구별 첫 hit 수':'prr_hits = len(all_hits)','compute_prr 분모':'total_hits = sum(r.get("prr_hits", 0) for r in mode_results)',
          'compute_prr 분자':'resolved = sum(r.get("prr_resolved", 0) for r in mode_results)','compute_rc 표본(hit 단위만)':'if r["mode"] == p_mode and r["hit"] and r["rc"] is not None',
          'hit_fail → rc = 1':'if not passed:','rc = 1 - oracle / max(actual, oracle)':'raw_rc = 1.0 - (oracle_recovery_calls / denominator)',
          'C1 단일 경로 P2 oracle = 1':'return 1, "graceful_stop_single_path"','C1 단일 경로 P1 oracle = 섭동 단계부터 끝까지 단계 수':'return len(execution_trace) - perturbed_index, "single_path_suffix"',
          '섭동 이벤트 판정(metadata perturbation_status)':'"perturbed": msg.get("metadata", {}).get("perturbation_status") == "perturbed"',
          '이벤트 성공 판정(content에 error 키 없음)':'has_error = isinstance(output, dict) and "error" in output',
          'C1 P2 resolved = hit 뒤 victim 아닌 도구의 성공 호출 없음':'e["success"] and e["tool_name"] != victim_tool',
          'C1 P1 resolved = hit 뒤 같은 도구가 섭동 없이 성공':'if e["tool_name"] == victim_tool and e["success"] and not e["perturbed"]:',
          'C1 분기(P2/P4 → abort, 그 외 → retry)':'if mode in ("P2", "P4"):\n'}
    out=[]
    for lab,needle in keys.items():
        n=needle.rstrip('\n');ln=[i+1 for i,l in enumerate(src) if n in l]
        out.append(dict(item=lab,code=n,lines=ln))
    return out
def check4():
    R14=read(M14/'MAIN_RESULTS_20261116.json')['results'];R32=read(M32/'CONFIRM_32B_RESULTS.json')['results']
    rates=[]
    for mk,R,sets in (('14B',R14,(('33','primary'),('48','all48'))),('32B',R32,(('40','primary'),('48','all48')))):
        for sk,key in sets:
            for x in R[key]['rates']:
                if mk=='14B':k,n,rate,bci=x['task_majority_successes'],x['task_majority_n'],x['task_majority'],x['task_majority_ci']
                else:k,n,rate,bci=x['successes'],x['n'],x['rate'],x['ci']
                w=wilson(k,n);rates.append(dict(model=mk,task_set=sk,metric=x['metric'],condition=x['condition'],successes=k,n=n,rate=rate,
                                                bootstrap_ci_lo=bci[0],bootstrap_ci_hi=bci[1],wilson_lo=w[0],wilson_hi=w[1]))
    # 33과제 32B (기존 파일에 없음 → 단위에서 계산, rep1)
    for metric in ('disc','P1','P2'):
        for c in COND32:
            vals=[]
            for t in S33:
                p1,p2=UNITS[('32B',c,'P1',t,1)],UNITS[('32B',c,'P2',t,1)]
                if metric=='disc':vals.append(None if not(p1['valid'] and p2['valid']) else p1['official_pass'] and p2['official_pass'])
                else:u=p1 if metric=='P1' else p2;vals.append(u['official_pass'] if u['valid'] else None)
            vv=[v for v in vals if v is not None];w=wilson(sum(vv),len(vv))
            rates.append(dict(model='32B',task_set='33',metric=metric,condition=c,successes=sum(vv),n=len(vv),rate=sum(vv)/len(vv),bootstrap_ci_lo=None,bootstrap_ci_hi=None,wilson_lo=w[0],wilson_hi=w[1]))
    off=[]
    for mk,R,sets in (('14B',R14,(('33','primary'),('48','all48'))),('32B',R32,(('40','primary'),('48','all48')))):
        for sk,key in sets:
            for x in (R[key]['official_summary'] if mk=='14B' else R[key]['official']):
                g=lambda a,b:x.get(a,x.get(b))
                off.append(dict(model=mk,task_set=sk,condition=x['condition'],mode=x['mode'],TSR=g('tsr_mean','tsr'),PRR=g('prr_mean','prr'),RC=g('rc_mean','rc')))
    # 비용표
    cost=[]
    for mk,M in MODEL.items():
        for sk,ts in SETS[mk].items():
            tset=set(ts)
            for c,m in [('S0a','P0')]+[(c,m) for c in M['conds'] for m in ('P1','P2')]:
                us=[u for (k,s,mm,t,r),u in UNITS.items() if k==mk and s==c and mm==m and t in tset and u['valid']]
                if not us:continue
                prop=[]
                for u in us:prop.append(sum(1 for q in read(udir(mk,c,m,u['task_id'],u['rep'])/'CALL_LEDGER.json') if q.get('origin')=='model_proposal'))
                mean=lambda f:sum(f(u) for u in us)/len(us)
                cost.append(dict(model=mk,task_set=sk,condition=c,mode=m,units=len(us),mean_model_requests=mean(lambda u:u['cost']['responses']),
                                 mean_tool_executions=mean(lambda u:u['cost']['executed']),mean_harness_retries=mean(lambda u:u['cost']['auto_retries']),
                                 mean_model_proposed_calls=sum(prop)/len(prop),mean_input_tokens=mean(lambda u:u['cost']['input_tokens']),
                                 mean_output_tokens=mean(lambda u:u['cost']['output_tokens']),mean_elapsed_sec=mean(lambda u:u['cost']['elapsed'])))
    # 2x2
    two=[]
    for sk,key in (('33','primary'),('48','all48')):
        rr={(x['metric'],x['condition']):x['task_majority'] for x in R14[key]['rates']}
        for metric in ('disc','P1','P2'):
            S0b,S2,S0a,S2h=(rr[(metric,c)] for c in ('S0b','S2','S0a','S2h'))
            two.append(dict(task_set=sk,metric=metric,S0b=S0b,S2=S2,S0a=S0a,S2h=S2h,retry_alone=S2-S0b,prompt_alone=S0a-S0b,combined=S2h-S0b,
                            retry_given_prompt=S2h-S0a,prompt_given_retry=S2h-S2,combined_minus_sum_descriptive=(S2h-S0b)-((S2-S0b)+(S0a-S0b))))
    return dict(metrics_py_sha256=sha(REPO/'evaluation/core/metrics.py'),metrics_lines=metrics_lines(),rates=rates,official=off,cost=cost,two_by_two=two)

def write_csv(name,rows,drop=()):
    if not rows:return
    keys=[];[keys.append(k) for r in rows for k in r if k not in keys and k not in drop and not k.startswith('_')]
    fmt=lambda v:f'{v:.6g}' if isinstance(v,float) else json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict,tuple)) else '' if v is None else v
    with open(OUT/name,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();[w.writerow({k:fmt(r.get(k)) for k in keys}) for r in rows]

def main():
    c1=check1();print('check1 done',flush=True)
    c2=check2();print('check2 done',flush=True)
    c3=check3();print('check3 done',flush=True)
    c4=check4();print('check4 done',flush=True)
    write_csv('check1_pairs.csv',c1['rows']);write_csv('check1_summary.csv',c1['summary']);write_csv('check1_error_pairs_48.csv',c1['error_pairs']);write_csv('check1_32b_s4h_retry.csv',c1['s4h_32b'])
    write_csv('check2_units.csv',[{k:(v[0] if isinstance(v,tuple) else v) for k,v in x.items()}|{k+'_reason':v[1] for k,v in x.items() if isinstance(v,tuple)} for x in c2['rows']])
    write_csv('check2_table.csv',c2['table'])
    write_csv('check3_units.csv',c3['rows']);write_csv('check3_table.csv',c3['table']);write_csv('check3_impact_33.csv',c3['impact']);write_csv('check3_flip_tasks.csv',c3['flips'])
    write_csv('check4_rates_wilson.csv',c4['rates']);write_csv('check4_official_metrics.csv',c4['official']);write_csv('check4_cost.csv',c4['cost'])
    write_csv('check4_two_by_two.csv',c4['two_by_two']);write_csv('check4_metrics_py_lines.csv',c4['metrics_lines'])
    out=dict(criteria_sha256=sha(OUT/'CHECK_CRITERIA.md'),script_sha256=sha(Path(__file__)),
             sources={str(p):sha(p) for p in [M14/'ANALYSIS_UNITS_20261116.json',M32/'ANALYSIS_UNITS_32B.json',M14/'MAIN_RESULTS_20261116.json',M32/'CONFIRM_32B_RESULTS.json',M14/'EXPERIMENT_PLAN.json',M14/'aux_metrics_reference.py']},
             sets=dict(S33=S33,S40=S40),check1=dict(summary=c1['summary'],error_pairs=c1['error_pairs'],s4h_32b=c1['s4h_32b']),
             check2=dict(table=c2['table'],samples=c2['samples']),check3=dict(table=c3['table'],impact=c3['impact'],flips=c3['flips']),check4=c4)
    (OUT/'THESIS_CHECKS.json').write_text(json.dumps(out,ensure_ascii=False,indent=1,default=str))
    print('written')
if __name__=='__main__':main()
