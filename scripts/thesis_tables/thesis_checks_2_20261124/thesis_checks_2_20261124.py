"""오프라인 검증 2 (2026-11-24). 판정 기준: CHECK_CRITERIA_2.md (sha256 f9843843..., 실행 전 고정).
읽기 전용: 모델 호출, 네트워크, ToolMaze 수정, 기존 결과 수정 없음. 쓰기는 이 폴더에만 한다.
실행: PYTHONDONTWRITEBYTECODE=1 miniconda python -B thesis_checks_2_20261124.py"""
import csv
import hashlib
import importlib.util
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode=True

ROOT=Path('<DATA_DIR>')
OUT=ROOT/'thesis_checks_2_20261124'
M14=ROOT/'main_c1_14b_20261113';M32=ROOT/'confirm_c1_32b_20261116';S5=ROOT/'strongrule_c1_14b_20261123';TC=ROOT/'thesis_checks_20261118'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def jsonl(p):
    p=Path(p);return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
assert sha(OUT/'CHECK_CRITERIA_2.md').startswith('f9843843a9a05101')

spec=importlib.util.spec_from_file_location('thesis_checks',TC/'thesis_checks_20261118.py');tc=importlib.util.module_from_spec(spec);spec.loader.exec_module(tc)
STR=tc.STR;E=tc.E;TASKS=tc.TASKS;S33=tc.S33;S40=tc.S40;is_err=tc.is_err
COND14=['S0a','S1h','S2h','S3h','S4h','S0b','S1','S2','S3','S4','S5h'];COND32=['S0a','S2h','S4h']

# ---------- 단위 목록 ----------
UN={}
for u in read(M14/'ANALYSIS_UNITS_20261116.json')['units']:
    if u['phase']=='main':UN[('14B',u['strategy'],u['mode'],u['task_id'],u['rep'])]=dict(u,valid=u['outcome']=='OK' or u['echo_flag'],dir=M14)
X5=read(S5/'ANALYSIS_UNITS_S5H.json')
for u in X5['units']:
    if u['phase']=='main':UN[('14B','S5h',u['mode'],u['task_id'],u['rep'])]=dict(u,valid=u['outcome']=='OK',dir=S5)
for u in read(M32/'ANALYSIS_UNITS_32B.json')['units']:
    if u['phase']=='main':UN[('32B',u['strategy'],u['mode'],u['task_id'],u['rep'])]=dict(u,valid=u['outcome']=='OK',dir=M32)
def udir(k):
    mk,s,m,t,r=k;return UN[k]['dir']/s/m/f'rep{r}'/'runs'/t
_c={}
def L(k):
    if k in _c:return _c[k]
    d=udir(k);run=read(d/'RUN.json');led=read(d/'CALL_LEDGER.json')
    org={x['executed_seq']:x for x in led if x.get('executed')}
    ex=sorted(jsonl(d/'executed.jsonl'),key=lambda z:z['seq'])
    for z in ex:z['origin']=org.get(z['seq'],{}).get('origin')
    x=dict(run=run,led=led,ex=ex,verdict=read(run['evaluation_path']),resp=[q for q in jsonl(d/'responses.jsonl') if 'error' not in q])
    if len(_c)>200:_c.clear()
    _c[k]=x;return x
def victim(t,m):return E[t]['P1_victims'][0]['tool'] if m=='P1' else E[t]['P2_victim']['tool']
def final_text(x):
    try:return tc.A.final_text(dict(resp=x['resp'],run=x['run'])) or ''
    except Exception:return ''
def norm_args(a):
    if isinstance(a,str):
        try:return json.loads(a)
        except Exception:return a
    return a

# ================= A =================
def resp_list(x):
    o=[]
    for r in x['resp']:
        m=r['response']['choices'][0]['message']
        o.append((m.get('content') or '',[(c['function']['name'],norm_args(c['function']['arguments'])) for c in m.get('tool_calls') or []]))
    return o
def first_diff_type(a,b):
    ca,cb=a[1],b[1]
    if bool(ca)!=bool(cb):return '호출 유무 다름'
    if ca and ca[0]!=cb[0]:return '실행 호출 다름'
    if ca[1:]!=cb[1:]:return '폐기 호출만 다름'
    if a[0]!=b[0]:return '텍스트만 다름'
    return '판단 어려움(차이 없음)'
LEVELS=['L1 텍스트','L2 폐기 호출','L3 실행','L4 주입 오류 노출','L5 최종 판정']
def part_a():
    R=read(S5/'S5H_RESULTS.json')['p1_path'];out={}
    for setname in ('primary','all48'):
        rows=[]
        for p in R[setname]:
            if not p['category'].startswith('비결정성'):continue
            t,r=p['task_id'],p['rep'];ka,kb=('14B','S5h','P1',t,r),('14B','S2h','P1',t,r);xa,xb=L(ka),L(kb)
            ra,rb=resp_list(xa),resp_list(xb);k=p['first_diff_response']
            pa=sum(z.get('perturbation_status')=='perturbed' for z in xa['ex']);pb=sum(z.get('perturbation_status')=='perturbed' for z in xb['ex'])
            fl={'L1 텍스트':[c for c,_ in ra]!=[c for c,_ in rb],'L2 폐기 호출':[cl[1:] for _,cl in ra]!=[cl[1:] for _,cl in rb],
                'L3 실행':[(z['name'],z['arguments'],z['result']) for z in xa['ex']]!=[(z['name'],z['arguments'],z['result']) for z in xb['ex']],
                'L4 주입 오류 노출':(pa>0)!=(pb>0),'L5 최종 판정':UN[ka]['official_pass']!=UN[kb]['official_pass']}
            deep=next((lv for lv in reversed(LEVELS) if fl[lv]),'판단 어려움')
            rows.append(dict(task_set=setname,task_id=t,rep=r,first_diff_response=k,first_diff_type=first_diff_type(ra[k],rb[k]) if k is not None and k<len(ra) and k<len(rb) else '판단 어려움',
                             deepest=deep,flags='+'.join(lv.split()[0] for lv in LEVELS if fl[lv]) or '-',**{lv:fl[lv] for lv in LEVELS},
                             perturbed_S5h=pa,perturbed_S2h=pb,S5h_pass=UN[ka]['official_pass'],S2h_pass=UN[kb]['official_pass'],
                             inputs_equal_before_first_diff=p.get('inputs_equal_before_first_diff'),
                             req1_wire_sha_equal=wire1(ka)==wire1(kb),settings_equal=settings_all(ka)==settings_all(kb) if True else None,
                             S5h_responses=len(ra),S2h_responses=len(rb),S5h_stop=xa['run'].get('stop_reason'),S2h_stop=xb['run'].get('stop_reason')))
        out[setname]=rows
    return out
def wire1(k):
    w=[x for x in jsonl(udir(k)/'wire_requests.jsonl') if str(x['request_index'])=='1']
    return w[0]['body_sha256'] if w else None
def settings_all(k):
    return sorted({json.dumps({kk:v for kk,v in q['request'].items() if kk!='messages'},sort_keys=True) for q in jsonl(udir(k)/'requests.jsonl')})
def gpu_fields(s,uuid):
    """gpu_before는 nvidia-smi CSV(GPU 4개)다. 서버 GPU UUID 행을 골라 이름·UUID·총 메모리를 비교한다. 드라이버·CUDA 버전은 기록에 없다."""
    lines=[l.split(', ') for l in s.strip().splitlines()];hdr=lines[0];row=next((l for l in lines[1:] if l[1]==uuid),None)
    f=dict(zip(hdr,row)) if row else {}
    return {'name':f.get('name'),'uuid':f.get('uuid'),'memory_total':f.get('memory.total [MiB]'),'driver':None,'cuda':None,'gpu_list':[l[1] for l in lines[1:]]}
def env_table(pairs):
    P14=read(M14/'EXPERIMENT_PLAN.json');P5=read(S5/'EXPERIMENT_PLAN_S5H.json');E14=read(M14/'ENVIRONMENT_CHECK.json');E5=read(S5/'ENVIRONMENT_CHECK.json')
    rows=[]
    def add(item,src,a,b,status=None):rows.append(dict(item=item,source=src,S2h_1113=a if isinstance(a,(str,int,float,bool)) or a is None else json.dumps(a,ensure_ascii=False)[:300],
                                                     S5h_1123=b if isinstance(b,(str,int,float,bool)) or b is None else json.dumps(b,ensure_ascii=False)[:300],status=status or ('같음 확인' if a==b else '다름')))
    add('모델 digest','계획 model_digest',P14['model_digest'],P5['model_digest'])
    da={UN[('14B','S2h','P1',t,r)] and L(('14B','S2h','P1',t,r))['run'].get('model_digest') for t,r in pairs};db={L(('14B','S5h','P1',t,r))['run'].get('model_digest') for t,r in pairs}
    add('모델 digest','대상 쌍 RUN.json model_digest(값 집합)',sorted(da),sorted(db))
    def ps_digest(k):
        s=read(udir(k)/'SERVER_BEFORE.json');ps=s.get('ps') or {}
        return sorted({m.get('digest') for m in ps.get('models',[])}) if isinstance(ps,dict) else None
    sa={json.dumps(ps_digest(('14B','S2h','P1',t,r))) for t,r in pairs};sb={json.dumps(ps_digest(('14B','S5h','P1',t,r))) for t,r in pairs}
    add('모델 digest','대상 쌍 SERVER_BEFORE ps digest(값 집합)',sorted(sa),sorted(sb))
    add('Ollama 버전','계획 ollama_version',P14['ollama_version'],P5['ollama_version'])
    add('Ollama 버전','ENVIRONMENT_CHECK version',E14['version'],E5['version'])
    va={json.dumps(read(udir(('14B','S2h','P1',t,r))/'SERVER_BEFORE.json').get('version')) for t,r in pairs};vb={json.dumps(read(udir(('14B','S5h','P1',t,r))/'SERVER_BEFORE.json').get('version')) for t,r in pairs}
    add('Ollama 버전','대상 쌍 SERVER_BEFORE version(값 집합)',sorted(va),sorted(vb))
    add('서버 환경 변수(기록된 3개)','ENVIRONMENT_CHECK selected_nonsecret_context_settings',E14['selected_nonsecret_context_settings'],E5['selected_nonsecret_context_settings'])
    add('서버 환경 변수(그 밖)','기록 없음',None,None,'확인 못함(기록 없음)')
    add('서버 PID','계획 server.pid / ENVIRONMENT_CHECK server_pid',[P14['server']['pid'],E14['server_pid']],[P5['server']['pid'],E5['server_pid']])
    ga,gb=gpu_fields(E14['gpu_before'],P14['server']['gpu']),gpu_fields(E5['gpu_before'],P5['server']['gpu'])
    add('GPU 목록(UUID)','ENVIRONMENT_CHECK gpu_before',ga['gpu_list'],gb['gpu_list'])
    for f in ('name','uuid','memory_total','driver','cuda'):add(f'GPU {f}','ENVIRONMENT_CHECK gpu_before',ga[f],gb[f],None if ga[f] is not None and gb[f] is not None else '확인 못함(기록 없음)')
    add('GPU(계획)','계획 server.gpu',P14['server']['gpu'],P5['server']['gpu'])
    add('요청 파라미터','계획 settings',P14['settings'],P5['settings'])
    sa=set();sb=set()
    for t,r in pairs:sa.update(settings_all(('14B','S2h','P1',t,r)));sb.update(settings_all(('14B','S5h','P1',t,r)))
    add('요청 파라미터','대상 쌍 전 요청의 SDK 인자(messages 제외, 값 집합 크기)',len(sa),len(sb),'같음 확인' if sa==sb else '다름')
    add('요청 파라미터','대상 쌍마다 SDK 인자 집합이 같은 쌍 수',sum(settings_all(('14B','S2h','P1',t,r))==settings_all(('14B','S5h','P1',t,r)) for t,r in pairs),len(pairs),'같음 확인' if all(settings_all(('14B','S2h','P1',t,r))==settings_all(('14B','S5h','P1',t,r)) for t,r in pairs) else '다름')
    n1=sum(wire1(('14B','S2h','P1',t,r))==wire1(('14B','S5h','P1',t,r)) for t,r in pairs)
    add('프롬프트 바이트','대상 쌍 request 1 wire body_sha256 같은 쌍 수',n1,len(pairs),'같음 확인' if n1==len(pairs) else '다름')
    add('패키지 버전','계획 package_versions',P14['package_versions'],P5['package_versions'])
    add('클라이언트 설정','대상 쌍 client.jsonl(sdk_max_retries, base_url)',sorted({json.dumps({k:v for k,v in jsonl(udir(('14B','S2h','P1',t,r))/'client.jsonl')[0].items() if k!='at'}) for t,r in pairs}),
        sorted({json.dumps({k:v for k,v in jsonl(udir(('14B','S5h','P1',t,r))/'client.jsonl')[0].items() if k!='at'}) for t,r in pairs}))
    for item in ('Ollama 내부 런타임 상태(KV 캐시, 배치 구성)','CUDA 커널·라이브러리 버전(기록 외)','서버 시작 후 경과·모델 로드 횟수','같은 GPU의 다른 프로세스','PYTHONHASHSEED 외 실행 프로세스 환경'):
        add(item,'기록 없음',None,None,'확인 못함(기록 없음)')
    add('ToolMaze 커밋·코드','계획 commit',P14['commit'],P5['commit'])
    return rows

# ================= B =================
def part_b():
    out=[]
    for t,r in (('C1_task_056',1),('C1_task_057',3)):
        for s in ('S5h','S2h'):
            k=('14B',s,'P1',t,r);x=L(k);V=victim(t,'P1')
            vex=[dict(seq=z['seq'],origin=z['origin'],arguments=z['arguments'],result=z['result'],perturbed=z.get('perturbation_status')=='perturbed',error=is_err(z['result'])) for z in x['ex'] if z['name']==V]
            out.append(dict(unit=f'{s}/P1/{t}/rep{r}',victim=V,victim_executions=vex,
                            all_executions=[dict(seq=z['seq'],name=z['name'],origin=z['origin'],arguments=z['arguments'],result=z['result'],perturbed=z.get('perturbation_status')=='perturbed') for z in x['ex']],
                            stop_reason=x['run'].get('stop_reason'),official_pass=UN[k]['official_pass'],failure_reason=UN[k]['failure_reason'],final_answer=final_text(x)[:1500],
                            harness_final=(UN[k].get('termination') or {}).get('final_answer')))
    facts=[]
    for t,r in (('C1_task_056',1),('C1_task_057',3)):
        a=next(o for o in out if o['unit']==f'S5h/P1/{t}/rep{r}');b=next(o for o in out if o['unit']==f'S2h/P1/{t}/rep{r}')
        def retry_err(o):
            v=o['victim_executions'];i=next((j for j,z in enumerate(v) if z['perturbed']),None)
            return None if i is None or i+1>=len(v) else v[i+1]
        ra,rb=retry_err(a),retry_err(b)
        def model_recalls(o):
            v=o['victim_executions'];i=next((j for j,z in enumerate(v) if z['perturbed']),None)
            if i is None:return []
            prev=v[i]['arguments'];res=[]
            for z in v[i+1:]:
                if z['origin']=='model_proposal':res.append(dict(seq=z['seq'],args_changed=norm_args(z['arguments'])!=norm_args(prev),error=z['error']));
                prev=z['arguments']
            return res
        facts.append(dict(task_id=t,rep=r,victim=a['victim'],
                          S5h_first_perturbed=next((z for z in a['victim_executions'] if z['perturbed']),None),S2h_first_perturbed=next((z for z in b['victim_executions'] if z['perturbed']),None),
                          first_call_args_same=(next((z['arguments'] for z in a['victim_executions'] if z['perturbed']),None)==next((z['arguments'] for z in b['victim_executions'] if z['perturbed']),None)),
                          S5h_harness_retry=ra,S2h_harness_retry=rb,
                          same_retry_error=(ra is not None and rb is not None and ra['error'] and rb['error'] and STR.error_text(ra['result'])==STR.error_text(rb['result'])),
                          S5h_model_recalls=model_recalls(a),S2h_model_recalls=model_recalls(b),
                          S5h_stop=a['stop_reason'],S2h_stop=b['stop_reason'],S5h_pass=a['official_pass'],S2h_pass=b['official_pass'],
                          S5h_failure_reason=a['failure_reason'],S2h_failure_reason=b['failure_reason']))
    return dict(units=out,facts=facts)

# ================= C =================
def pre_victim_required(t):
    T=tc.task_json(t,'P0');steps=T['execution_trace'];dep=tc.victim_dependency(t);vi=dep['victim_index']
    first={}
    for i,s in enumerate(steps):first.setdefault(s['tool_name'],i)
    return [x for x in E[t]['required_tools'] if x in first and first[x]<vi]
SR_SUB={'FINAL_ANSWER':'최종 답변','EMPTY_RESPONSE_RETRY_EXHAUSTED':'빈 응답 소진','MAX_ROUNDS':'최대 라운드','HARNESS_TERMINATED':'실행기 종료'}
def classify(k):
    mk,s,m,t,r=k;x=L(k);V=victim(t,m);ex=x['ex'];sr=x['run'].get('stop_reason');fr=UN[k]['failure_reason'] or ''
    req=E[t]['required_tools'];pre=pre_victim_required(t);D=set(tc.victim_dependency(t)['transitive'])
    vex=[z for z in ex if z['name']==V];sub=SR_SUB.get(sr,'기타')
    info=dict(stop_reason=sr,failure_reason=fr)
    if not vex:
        drop=any(q['name']==V and q.get('origin')=='model_proposal' and (q.get('position') or 0)>=2 and not q.get('executed') for q in x['led'])
        lab={'FINAL_ANSWER':'오류 도달 전 최종 답변','EMPTY_RESPONSE_RETRY_EXHAUSTED':'빈 응답 소진','MAX_ROUNDS':'최대 라운드','HARNESS_TERMINATED':'실행기 종료(victim 이외 도구)'}.get(sr,'기타')
        return dict(info,location='1',detail='1a victim 미실행: '+lab,victim_proposal_dropped=drop)
    fe=next((z for z in vex if z.get('perturbation_status')=='perturbed'),None) or next((z for z in vex if is_err(z['result'])),None)
    ok_all={z['name'] for z in ex if not is_err(z['result'])}
    if m=='P1':
        if [p for p in pre if p not in ok_all]:return dict(info,location='1',detail='1b 필수 선행 도구 누락',missing=[p for p in pre if p not in ok_all])
        if fe is None:return dict(info,location='판단 어려움',detail='판단 어려움(victim 오류 없음)')
        retries=[z for z in vex if z['seq']>fe['seq']]
        if not any(not is_err(z['result']) for z in retries):
            if not retries:
                other=any(z['seq']>fe['seq'] for z in ex)
                return dict(info,location='2',detail='2a 재시도 없이 중단: '+sub,other_tools_after=other)
            if any(norm_args(z['arguments'])!=norm_args(fe['arguments']) for z in retries):return dict(info,location='2',detail='2b 인자를 바꾼 재시도',n_retries=len(retries))
            return dict(info,location='2',detail='2c 재시도 실패(같은 인자)',n_retries=len(retries))
        executed={z['name'] for z in ex}
        if [q for q in req if q not in executed]:return dict(info,location='3',detail='3a 이후 필수 도구 미실행: '+sub,missing=[q for q in req if q not in executed])
        if [q for q in req if q not in ok_all]:return dict(info,location='3',detail='3b 이후 필수 도구 실행 오류',missing=[q for q in req if q not in ok_all])
        return dict(info,location='판단 어려움',detail='3c 판단 어려움(경로상 실패 지점 없음)')
    # P2
    first_v=vex[0]['seq']
    okb={z['name'] for z in ex if z['seq']<first_v and not is_err(z['result'])}
    if [p for p in pre if p not in okb]:return dict(info,location='1',detail='1b 필수 선행 도구 누락',missing=[p for p in pre if p not in okb])
    if fe is None:return dict(info,location='판단 어려움',detail='판단 어려움(victim 오류 없음)')
    others=[z for z in ex if z['seq']>fe['seq'] and z['name']!=V]
    if others:
        dep=sorted({z['name'] for z in others if z['name'] in D})
        if dep:return dict(info,location='3',detail='3a 실패 뒤 의존 도구 호출',tools=dep)
        return dict(info,location='3',detail='3b 실패 뒤 비의존 도구 호출',tools=sorted({z['name'] for z in others}))
    recalls=sum(1 for z in vex if z['seq']>fe['seq'] and z['origin']=='model_proposal')
    if sr not in ('FINAL_ANSWER','HARNESS_TERMINATED'):
        lab={'MAX_ROUNDS':'2a 재시도 반복 중 최대 라운드','EMPTY_RESPONSE_RETRY_EXHAUSTED':'2b 오류 뒤 빈 응답 소진'}.get(sr,'2c 기타 종료')
        return dict(info,location='2',detail=lab,model_victim_recalls=recalls)
    if 'final_answer must contain' in fr:return dict(info,location='3',detail='3c 미보고(중단 문구 없음)',model_victim_recalls=recalls)
    return dict(info,location='판단 어려움',detail='판단 어려움(경로상 실패 지점 없음)',model_victim_recalls=recalls)
LOCS=['1','2','3','판단 어려움']
def part_c():
    rows=[]
    for k,u in sorted(UN.items(),key=lambda kv:(kv[0][0],(COND14 if kv[0][0]=='14B' else COND32).index(kv[0][1]),kv[0][2],kv[0][3],kv[0][4])):
        if k[2] not in ('P1','P2') or not u['valid'] or u['official_pass']:continue
        mk,s,m,t,r=k;c=classify(k)
        rows.append(dict(model=mk,condition=s,mode=m,task_id=t,rep=r,in_33=t in S33,in_40=t in S40,**c))
    SETS={'14B':{'33':S33,'48':TASKS},'32B':{'40':S40,'33':S33,'48':TASKS}};CONDS={'14B':COND14,'32B':COND32}
    unit_tab=[];detail_tab=[];task_tab=[]
    details=sorted({x['detail'] for x in rows})
    for mk in ('14B','32B'):
        for sk,ts in SETS[mk].items():
            ts=set(ts)
            for s in CONDS[mk]:
                for m in ('P1','P2'):
                    vu=[kk for kk,u in UN.items() if kk[:3]==(mk,s,m) and kk[3] in ts and u['valid']]
                    g=[x for x in rows if x['model']==mk and x['condition']==s and x['mode']==m and x['task_id'] in ts];c=Counter(x['location'] for x in g)
                    unit_tab.append(dict(model=mk,task_set=sk,condition=s,mode=m,valid_units=len(vu),official_fail=len(g),**{f'loc_{l}':c.get(l,0) for l in LOCS}))
                    cd=Counter(x['detail'] for x in g)
                    detail_tab+= [dict(model=mk,task_set=sk,condition=s,mode=m,detail=d,units=n) for d,n in sorted(cd.items())]
                    # 과제 다수결
                    tc_=Counter();nfail=0;nval=0
                    for t in sorted(ts,key=TASKS.index):
                        reps=(1,2,3) if mk=='14B' else (1,)
                        vals=[(r,UN[(mk,s,m,t,r)]) for r in reps if (mk,s,m,t,r) in UN and UN[(mk,s,m,t,r)]['valid']]
                        if mk=='14B' and len(vals)<2:continue
                        if not vals:continue
                        nval+=1;fails=[r for r,u in vals if not u['official_pass']]
                        if (mk=='14B' and len(fails)<2) or (mk=='32B' and not fails):continue
                        nfail+=1;locs=Counter(next(x['location'] for x in g if x['task_id']==t and x['rep']==r) for r in fails)
                        if mk=='32B':tc_[locs.most_common(1)[0][0]]+=1;continue
                        top=[l for l,n in locs.items() if n>=2 and l!='판단 어려움']
                        tc_[top[0] if top else '판단 어려움']+=1
                    task_tab.append(dict(model=mk,task_set=sk,condition=s,mode=m,valid_tasks=nval,task_fail=nfail,**{f'loc_{l}':tc_.get(l,0) for l in LOCS}))
    reps_=[]
    for mk,sk,prefix in (('14B','33',''),('32B','40','32B|')):
        for m in ('P1','P2'):
            for l in ('1','2','3'):
                pop=[x for x in rows if x['model']==mk and x['mode']==m and x['location']==l and (x['in_33'] if sk=='33' else x['in_40'])]
                if not pop:reps_.append(dict(model=mk,mode=m,location=l,unit=None));continue
                x=random.Random(f'{prefix}20261124|{m}|{l}').choice(pop);k=(x['model'],x['condition'],x['mode'],x['task_id'],x['rep']);ld=L(k)
                def clip(v,n=160):
                    s_=v if isinstance(v,str) else json.dumps(v,ensure_ascii=False);return s_ if len(s_)<=n else s_[:n]+'…'
                reps_.append(dict(model=mk,mode=m,location=l,unit=f"{mk}/{x['condition']}/{m}/{x['task_id']}/rep{x['rep']}",detail=x['detail'],victim=victim(x['task_id'],m),
                                  path=[dict(seq=z['seq'],tool=z['name'],origin=z['origin'],args=clip(z['arguments']),result=clip(z['result']),perturbed=z.get('perturbation_status')=='perturbed') for z in ld['ex']],
                                  stop_reason=ld['run'].get('stop_reason'),final_answer=final_text(ld)[:400],failure_reason=x['failure_reason'],population=len(pop)))
    return dict(rows=rows,unit_table=unit_tab,detail_table=detail_tab,task_table=task_tab,representatives=reps_)

def write_csv(name,rows):
    if not rows:return
    keys=[];[keys.append(k) for r in rows for k in r if k not in keys]
    fmt=lambda v:f'{v:.6g}' if isinstance(v,float) else json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict,tuple)) else '' if v is None else v
    with open(OUT/name,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();[w.writerow({k:fmt(r.get(k)) for k in keys}) for r in rows]

def main():
    a=part_a();pairs=[(x['task_id'],x['rep']) for x in a['primary']]
    env=env_table(pairs);print('A done',len(a['primary']),len(a['all48']),flush=True)
    b=part_b();print('B done',flush=True)
    c=part_c();print('C done',len(c['rows']),flush=True)
    summ={}
    for sk,rows in a.items():
        summ[sk]=dict(pairs=len(rows),deepest=dict(Counter(x['deepest'] for x in rows)),first_diff_type=dict(Counter(x['first_diff_type'] for x in rows)),
                      flags=dict(Counter(x['flags'] for x in rows)),cross=dict(Counter(f"{x['first_diff_type']} | {x['deepest']}" for x in rows)),
                      inputs_equal=sum(x['inputs_equal_before_first_diff'] is True for x in rows),req1_wire_equal=sum(x['req1_wire_sha_equal'] for x in rows),
                      settings_equal=sum(x['settings_equal'] for x in rows))
    write_csv('a_pairs_33.csv',a['primary']);write_csv('a_pairs_48.csv',a['all48']);write_csv('a_environment.csv',env)
    write_csv('b_facts.csv',b['facts']);write_csv('c_units.csv',c['rows']);write_csv('c_unit_table.csv',c['unit_table']);write_csv('c_detail_table.csv',c['detail_table'])
    write_csv('c_task_majority_table.csv',c['task_table']);write_csv('c_representatives.csv',c['representatives'])
    out=dict(criteria_sha256=sha(OUT/'CHECK_CRITERIA_2.md'),script_sha256=sha(Path(__file__)),
             sources={str(p):sha(p) for p in [M14/'ANALYSIS_UNITS_20261116.json',S5/'ANALYSIS_UNITS_S5H.json',M32/'ANALYSIS_UNITS_32B.json',S5/'S5H_RESULTS.json',M14/'EXPERIMENT_PLAN.json',S5/'EXPERIMENT_PLAN_S5H.json',TC/'thesis_checks_20261118.py']},
             A=dict(summary=summ,environment=env),B=b,C=dict(unit_table=c['unit_table'],detail_table=c['detail_table'],task_table=c['task_table'],representatives=c['representatives']))
    (OUT/'THESIS_CHECKS_2.json').write_text(json.dumps(out,ensure_ascii=False,indent=1,default=str))
    print(json.dumps(summ,ensure_ascii=False,indent=1))
if __name__=='__main__':main()
