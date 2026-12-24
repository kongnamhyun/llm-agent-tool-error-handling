"""E2 실행 폴더 모의 검증 (모델 호출 없음). stage0/mock_c2_e2.py를 실행 폴더용으로 고쳤다: 이 폴더의 support(MODEL_NAME, REQUEST_EXTRA)와
integrity(phase 경로 제외, REQUEST_EXTRA 검사 포함)를 쓴다. 가짜 HTTP와 가짜 plugin을 쓰고 arm마다 별도 프로세스로 돌린다. 과제 파일·ExecutionEngine·JudgeSystem은 공식 그대로다.
설정(setup): 001A(1-to-1), 018A·018B(1-to-n, victim이 각 경로의 섭동 도구). 시나리오:
 P0_ok      P0: 경로 A를 그대로 완료. 예상 PASS (공식 P0 프롬프트)
 P2_switch  첫 대체 도구 오류 → 같은 도구 재시도 실패 → 다른 경로의 대체 도구 성공 → 공통 필수 단계 완료. 예상 PASS (S5h는 실행기 종료, 예상 FAIL)
 P2_stop    같은 시작 → 재시도 실패 뒤 중단·보고. 예상 FAIL
 P1_retry   첫 대체 도구 오류 → 재시도 성공 → 나머지 완료. 예상 PASS
 P1_switch  첫 대체 도구 오류 → 다른 경로의 대체 도구 성공 → 공통 필수 단계 완료. 예상 PASS
 P2_samepath(1-to-n만, 기록용) victim 재시도 실패 뒤 victim과 같은 경로의 다른 대체 도구만 성공 → 공통 필수 완료. 공식 판정은 기록만, 경로 완료는 '아님'이어야 한다.
 P2_late    (1-to-n만) 주입 후보가 아닌 대체 도구를 먼저 부름 → 그다음 후보 도구에서 오류 활성화 → 재시도 실패 → 다른 경로로 전환. 늦은 활성화 표시가 켜져야 한다.
추가 검사: e2_aux.tool_events == metrics.py _extract_tool_events, e2_aux.path_completion == metrics.py P2 prr_resolved>0(P2 arm), S6h 노출 라운드 == 안내가 처음 실린 요청 번호."""
import copy,json,subprocess,sys
from support import OUT,ROOT,REPO,MODEL_NAME,read,save,install_guard,now,jsonl
E2=OUT.parent;sys.path.insert(0,str(E2))
D2=ROOT/'c2_survey_20261124/data/perturbed_tasks/c2'
SETUPS={'001A':('C2_task_001',0),'018A':('C2_task_018',0),'018B':('C2_task_018',1)}
SCEN={'P0_ok':('P0',['S0a']),'P2_switch':('P2',['S0a','S2h','S5h','S6h']),'P2_stop':('P2',['S0a','S2h','S6h']),'P1_retry':('P1',['S0a','S2h','S5h','S6h']),
      'P1_switch':('P1',['S0a']),'P2_samepath':('P2',['S0a','S2h','S6h']),'P2_late':('P2',['S0a','S2h','S6h'])}
def load(tid,m):return read(D2/f'{tid}_{m}.json')
def info(setup,mode):
    tid,pi=SETUPS[setup];t=load(tid,mode);vp=t['valid_paths'];a,b=vp[pi],vp[1-pi]
    alt=set(a['tools'])^set(b['tools'])
    victim=next((s['tool_name'] for s in a['execution_trace'] if s.get('is_perturbed')),None)
    args={s['tool_name']:s.get('arguments') or {} for v in vp for s in v['execution_trace']}
    return t,a,b,alt,victim,args
def script(setup,scen,strategy):
    """모델이 제안할 도구 순서, 실행 기록에 남아야 할 도구 순서"""
    mode=SCEN[scen][0];t,a,b,alt,v,args=info(setup,mode)
    if scen=='P0_ok':return list(a['tools']),list(a['tools']),args,None,None
    i=a['tools'].index(v)
    pre=[x for x in a['tools'][:i] if x not in alt];bt=[x for x in b['tools'] if x in alt]
    sharedpost=[x for x in a['tools'][i+1:] if x not in alt];n_rest=[x for x in a['tools'] if x in alt and x!=v];auto=strategy!='S0a'
    late=None
    if scen=='P2_late':late=n_rest[0];pre=pre+[late]
    if scen in ('P2_switch','P2_late'):tail=bt+sharedpost
    elif scen=='P2_stop':tail=[]
    elif scen=='P1_retry':tail=a['tools'][i+1:]
    elif scen=='P1_switch':tail=bt+sharedpost
    else:tail=n_rest+sharedpost
    retry=scen!='P1_switch'
    model=pre+[v]+([v] if retry and not auto else [])+tail
    execd=pre+[v]+([v] if retry else [])+([] if strategy=='S5h' and mode=='P2' else tail)
    return model,execd,args,v,late
def arms():
    for s in SETUPS:
        for sc,(m,ss) in SCEN.items():
            if sc in ('P2_samepath','P2_late'):
                t,a,b,alt,v,_=info(s,'P2')
                if len([x for x in a['tools'] if x in alt])<2:continue
            for st in ss:yield f'{s}__{sc}__{st}',s,sc,m,st
def arm(name):
    setup,scen,strategy=name.split('__');mode=SCEN[scen][0];dest=OUT/'mock_e2_runs'/name
    seqtools,_,args,_,_=script(setup,scen,strategy)
    seq=[[dict(id=f'call_{i}',type='function',function=dict(name=n,arguments=json.dumps(args[n])))] for i,n in enumerate(seqtools,1)]+['Task aborted.' if scen=='P2_stop' else 'Task done.']
    install_guard(None)
    import httpx2,openai
    bodies=[]
    def handler(request):
        bodies.append(json.loads(request.content));item=seq[len(bodies)-1];msg=dict(role='assistant',content='' if isinstance(item,list) else item)
        if isinstance(item,list):msg['tool_calls']=item
        return httpx2.Response(200,json=dict(id=f'fake-{len(bodies)}',object='chat.completion',created=0,model=MODEL_NAME,
            choices=[dict(index=0,finish_reason='tool_calls' if isinstance(item,list) else 'stop',message=msg)],usage=dict(prompt_tokens=11,completion_tokens=3,total_tokens=14)))
    Orig=openai.OpenAI
    class FixtureClient(Orig):
        def __init__(self,*a,**k):k['http_client']=httpx2.Client(transport=httpx2.MockTransport(handler));super().__init__(*a,**k)
    openai.OpenAI=FixtureClient;sys.path.insert(0,str(REPO))
    sink=lambda kind_,value:(dest/(kind_+'.jsonl')).open('a').write(json.dumps(value,ensure_ascii=False)+'\n')
    from official_observed import install_observer,install_execution_observer
    st=install_observer(sink,None);install_execution_observer(sink,st)
    from evaluation.core.sandbox import ExecutionEngine
    from types import SimpleNamespace
    orig=ExecutionEngine.__init__
    def fixture_init(self,*a,**k):
        orig(self,*a,**k)
        # 공식 execute는 plugin 실행 뒤 context에 기록한다. plugin만 가짜로 바꾼다
        self.tool_executor.plugins={t:SimpleNamespace(execute=(lambda args,context,t=t:{'fake_only':True,'tool':t})) for t in self.tool_executor.plugins}
    ExecutionEngine.__init__=fixture_init
    from evaluation.utils import ResultSaver
    from evaluation.core import JudgeSystem
    import strategy_observed as SO, strategies as STR
    task=load(SETUPS[setup][0],mode);tid=task['task_id'];cfg=copy.deepcopy(read(OUT/'local_config.json'));cfg['data']['output_dir']=str(dest/'results')
    saver=ResultSaver(base_dir=str(dest/'results'),model=MODEL_NAME,agent_type='fc',task_category=task.get('complexity','C1').lower())
    if strategy=='S0a':
        from evaluation.scripts.run_eval import evaluate_single_task
        trace=evaluate_single_task(copy.deepcopy(task),cfg,cfg['data']['tools_dir'],None,saver)['inference_data']
    else:trace=STR.run_strategy(copy.deepcopy(task),cfg,strategy,saver,sink)['inference_data']
    verdict=JudgeSystem(llm_client=None,template_dir=cfg['data']['template_dir']).judge(task,trace)
    ev=saver.save_evaluation(tid,mode,verdict);save(dest/'CALL_LEDGER.json',SO.build_ledger_v2(dest))
    finals=[m.get('content') for m in trace['messages'] if m.get('type')=='final_answer'];stops=jsonl(dest/'harness_termination.jsonl')
    save(dest/'RUN.json',dict(task_id=tid,strategy=strategy,perturbation_mode=mode,status='finished',official_pass=verdict['pass'],harness_terminated=bool(stops),
        final_answer_source='harness' if stops else 'model',stop_reason='HARNESS_TERMINATED' if stops else 'FINAL_ANSWER',
        inference_path=str(saver.inferences_dir/f'{tid}_{mode}_inference.json'),evaluation_path=str(ev)))
    import e2_aux
    from evaluation.core.metrics import MetricsCalculator
    aux=dict(events_equal=e2_aux.tool_events(trace)==MetricsCalculator()._extract_tool_events(trace),path_completion=e2_aux.path_completion(task,trace),
             metrics=e2_aux.metrics_resolved(task,trace,verdict))
    save(dest/'result.json',dict(name=name,bodies=bodies,trace=trace,verdict=verdict,finals=finals,aux=aux))
def main():
    assert not (OUT/'mock_e2_runs').exists()
    import integrity,strategies as STR
    rows=[];A=list(arms())
    for name,*_ in A:
        d=OUT/'mock_e2_runs'/name;d.mkdir(parents=True)
        r=subprocess.run([str(ROOT/'.venv/bin/python'),'-B','-s',str(OUT/'mock_e2.py'),'arm',name],cwd=OUT,env={'PATH':'/usr/bin:/bin','PYTHONHASHSEED':'0'},capture_output=True,text=True)
        (d/'stdout.log').write_text(r.stdout+r.stderr)
    install_guard(None)
    from support import REQUEST_EXTRA
    for name,s,sc,m,st in A:
        d=OUT/'mock_e2_runs'/name;row=dict(arm=name,mode=m,strategy=st,scenario=sc)
        if not (d/'result.json').exists():row.update(ok=False,error='arm failed');rows.append(row);continue
        R=read(d/'result.json');_,want,_,v,late=script(s,sc,st);ex=jsonl(d/'executed.jsonl')
        tr=[x['tool_call']['name'] for x in R['trace']['messages'] if x.get('type')=='tool_call'];g=jsonl(d/'s6h_guidance.jsonl')
        exp=None if sc=='P2_samepath' else not (sc=='P2_stop' or (st=='S5h' and m=='P2'))
        pert=[(e['name'],e['perturbation_status'],isinstance(e['result'],dict) and 'error' in e['result']) for e in ex]
        wantpert=[(n,'perturbed' if v and n==v and (m=='P2' or want.index(n)==i) else 'clean') for i,n in enumerate(want)]
        fails=integrity.check(d,st);guide=any(STR.T_S6_GUIDE in json.dumps(b,ensure_ascii=False) for b in R['bodies'])
        first_g=next((n for n,b in enumerate(R['bodies'],1) if STR.T_S6_GUIDE in json.dumps(b,ensure_ascii=False)),None)
        pc=R['aux']['path_completion'];mt=R['aux']['metrics']
        want_pc=(m!='P0') and sc in ('P2_switch','P1_switch','P2_late') and not (st=='S5h' and m=='P2')
        ch=dict(executed_order=[e['name'] for e in ex]==want,trace_order=tr==want,perturbation=[p[:2] for p in pert]==wantpert,integrity=fails==[],
                guidance=guide==(st=='S6h' and m=='P2') and len(g)==int(st=='S6h' and m=='P2'),
                exposed_round=all(x['exposed_round']==first_g for x in g),
                request_extra=all(b.get(k)==val for b in R['bodies'] for k,val in REQUEST_EXTRA.items()),
                verdict_as_expected=exp is None or R['verdict']['pass'] is exp,
                events_equal_metrics=R['aux']['events_equal'],
                path_completion_expected=pc['completed']==want_pc,
                path_completion_equals_metrics=(m!='P2') or (pc['completed']==(mt['prr_resolved']>0)),
                victim_equals_metrics=(m=='P0') or pc['victim']==mt['victim_tool'],
                late_activation_scenario=(sc!='P2_late') or (late is not None and want.index(late)<want.index(v)))
        row.update(victim=v,late_tool=late,executed=[f'{a}[{b}{"/error" if c else ""}]' for a,b,c in pert],expected_pass=exp,official_pass=R['verdict']['pass'],
                   failure_reason=R['verdict'].get('failure_reason'),judge_victim=R['verdict']['trace_check'].get('victim_tool') if R['verdict'].get('trace_check') else None,
                   path_completion=pc,metrics=mt,s6h_guidance=g,first_guidance_request=first_g,checks=ch,integrity_failures=fails,ok=all(ch.values()));rows.append(row)
    neg={}
    import shutil
    src=OUT/'mock_e2_runs/001A__P1_retry__S6h';t=OUT/'mock_e2_runs/neg_guidance_on_success';shutil.copytree(src,t)
    dl=jsonl(t/'delivered_tool_messages.jsonl')
    for x in dl:
        if x['auto_retries']:x['note']+='\n'+STR.T_S6_GUIDE;x['content']+='\n'+STR.T_S6_GUIDE
    (t/'delivered_tool_messages.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in dl));neg['guidance_on_success_caught']=bool(integrity.check(t,'S6h'))
    t=OUT/'mock_e2_runs/neg_guidance_in_S2h';shutil.copytree(OUT/'mock_e2_runs/001A__P2_switch__S6h',t);neg['guidance_in_S2h_caught']=bool(integrity.check(t,'S2h'))
    if REQUEST_EXTRA:      # 추론 비활성화 인자가 빠진 wire 요청은 무결성 실패여야 한다
        import base64
        t=OUT/'mock_e2_runs/neg_missing_request_extra';shutil.copytree(OUT/'mock_e2_runs/001A__P2_switch__S2h',t)
        w=jsonl(t/'wire_requests.jsonl');b=json.loads(base64.b64decode(w[0]['body_base64']))
        for k in REQUEST_EXTRA:b.pop(k,None)
        w[0]['body_base64']=base64.b64encode(json.dumps(b).encode()).decode()
        (t/'wire_requests.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in w));neg['missing_request_extra_caught']=bool(integrity.check(t,'S2h'))
    out=dict(all_passed=all(r['ok'] for r in rows) and all(neg.values()),arms=len(rows),rows=rows,negative=neg,checked_at=now(),model_calls=0,network=False,model=MODEL_NAME)
    save(OUT/'MOCK_E2_RESULTS.json',out)
    for r in rows:print('OK ' if r['ok'] else 'BAD',r['arm'],'PASS' if r.get('official_pass') else 'FAIL',r.get('failure_reason'),'path',r.get('path_completion',{}).get('completed'),'' if r['ok'] else (r.get('checks'),r.get('integrity_failures'),r.get('error')))
    print(neg,'all_passed',out['all_passed'])
if __name__=='__main__':arm(sys.argv[2]) if len(sys.argv)>1 else main()
