"""First diagnose saved skips; after mocks select unseen pairs from pinned public JSON files."""
import argparse
import copy
import importlib.metadata
import json
import re
from pathlib import Path
import subprocess
import sys
from urllib.request import build_opener,ProxyHandler,Request
from support import OUT,ROOT,REPO,COMMIT,DIGEST,MODEL_NAME,EXCLUDED,read,sha,save,jsonl,snapshot,now

REV='08b0239a98b0b07839d673f5bc0ef7d836db9296'
ORIGIN='https://huggingface.co/datasets/dongsheng/ToolMaze'

def local_metadata(show=False):
    op=build_opener(ProxyHandler({})); d=dict(checked_at=now())
    try:
        for name in ['version','tags','ps']:
            with op.open('http://127.0.0.1:11436/api/'+name,timeout=15) as f:d[name]=json.load(f)
        if show:
            req=Request('http://127.0.0.1:11436/api/show',data=json.dumps({'model':MODEL_NAME}).encode(),headers={'Content-Type':'application/json'})
            with op.open(req,timeout=15) as f:d['show']=json.load(f)
        d['matches']=d['version']['version']=='0.23.2' and any(m['name']==MODEL_NAME and m['digest']==DIGEST for m in d['tags']['models'])
    except Exception as exc:d.update(matches=False,error=type(exc).__name__+': '+str(exc))
    return d

def context_probe(config):
    out=copy.deepcopy(config)
    try:
        op=build_opener(ProxyHandler({}))
        with op.open('http://127.0.0.1:11436/api/ps',timeout=10) as f:models=json.load(f).get('models',[])
        target=next((m for m in models if m.get('name')==MODEL_NAME or m.get('model')==MODEL_NAME),None)
        out['runtime_context_length']=target.get('context_length') if target else None
        out['runtime_source']='local /api/ps (observed allocation; not model maximum)'
        out['runtime_model_snapshot']=target
    except Exception as exc:out['runtime_observation_error']=str(exc)
    return out

def diagnose():
    assert not (OUT/'OLD_SKIP_DIAGNOSIS.json').exists()
    git=lambda *a:subprocess.check_output(['git','--no-optional-locks','-C',str(REPO),*a],text=True).strip()
    assert git('rev-parse','HEAD')==COMMIT and not git('status','--porcelain')
    save(OUT/'PRESERVATION_BEFORE.json',snapshot())
    old=ROOT/'sequential_calls_20261111'; report=(old/'SEQUENTIAL_CALLS_REPORT.md').read_text();assert '18' in report
    rows=[]
    for tid in ['C1_task_002','C1_task_006']:
        base=old/'runs'/tid; req=jsonl(base/'requests.jsonl');resp=jsonl(base/'responses.jsonl')
        for row in read(base/'CALL_LEDGER.json'):
            if row['executed']:continue
            n=row['request_index'];next_req=req[n] if n<len(req) else None;next_resp=resp[n] if n<len(resp) else None
            messages=[m for m in next_req['request']['messages'] if m.get('role')=='tool' and m.get('tool_call_id')==row['native_id']] if next_req else []
            assert len(messages)==1 and json.loads(messages[0]['content'])==row['provider_result']
            raw=next_resp['response'];choice=raw['choices'][0];msg=choice['message']
            rows.append(dict(task_id=tid,call_id=row['native_id'],tool_name=row['name'],call_request_line=n,
                next_request_line=n+1,next_response_line=n+1,tool_message=messages[0],next_response=raw,
                empty=not(msg.get('tool_calls') or msg.get('function_call') or str(msg.get('content') or '').strip()),
                done_reason=raw.get('done_reason'),done_reason_present='done_reason' in raw,finish_reason=choice['finish_reason'],
                usage=raw.get('usage'),error_origin='executor precheck; synthetic feedback, not tool return',
                direct_evidence=dict(executed=row['executed'],synthetic=row['provider_result_synthetic']),
                paths=dict(ledger=str(base/'CALL_LEDGER.json'),requests=str(base/'requests.jsonl'),responses=str(base/'responses.jsonl'))))
    assert len(rows)==4
    save(OUT/'OLD_SKIP_DIAGNOSIS.json',dict(rows=rows,new_model_calls=0,new_tool_calls=0,new_judge_calls=0))
    lines=['# 既存 미실행 4건의 tool 피드백 확인'.replace('既存','기존'),'',
           '새 모델·도구 호출 없이 기존 원장, SDK 요청·응답과 보고서를 대조했다. 네 ID 모두 다음 요청에 tool 메시지가 정확히 한 개 있었다. 미실행 판단과 오류 본문은 실행기 precheck가 만들었으며 도구가 반환한 오류가 아니다.','',
           '| 과제 / 호출 ID | 다음 요청 | 실제 tool 메시지 content | 직후 응답 | finish_reason / done_reason | 입력·출력 토큰 |',
           '|---|---|---|---|---|---|']
    for r in rows:
        msg=r['next_response']['choices'][0]['message']
        summary='빈 응답' if r['empty'] else '; '.join(c['function']['name']+' '+c['function']['arguments'] for c in msg.get('tool_calls') or []) or str(msg.get('content'))
        lines.append(f"| {r['task_id']} / `{r['call_id']}` | JSONL {r['next_request_line']}행 | `{r['tool_message']['content']}` | {summary} | {r['finish_reason']} / 미기록(null) | {r['usage']['prompt_tokens']} / {r['usage']['completion_tokens']} |")
    lines+=['','- **로그로 확인**: 네 tool 메시지의 원래 ID·content, 실행=false 및 synthetic=true, 직후 SDK 응답·토큰. 002는 두 번째 오류 뒤 message 인자를 포함한 재제안, 006은 두 번째 오류 뒤 content/tool_calls가 빈 응답이다.',
            '- **코드와 대조한 해석**: 기존 sequential.py의 _validate 사전 검사 및 synthetic provider_result 경로와 일치한다. 별도 스택/분기 실행 추적은 없다. 기존 코드의 앞 오류 뒤 배치 일괄 보류도 이번 규칙과 다르다.',
            '- 기존 SDK 기록에는 done_reason이 없고 finish_reason만 있다. 둘을 임의로 동일시하지 않는다. 기존 HTTP 원문·실제 모델 토큰은 없어 빈 응답의 내부 원인은 확인 불가다.',
            '- 따라서 tool 메시지가 누락되던 문제는 확인되지 않았다. 이번 변경은 피드백 유무가 아니라 도구 검증에 직접 넘겨 실제 오류를 전달하고 이후 호출을 계속하는 정책 차이다.','']
    (OUT/'OLD_SKIP_DIAGNOSIS.md').write_text('\n'.join(lines))
    env=local_metadata(show=True)
    safe_env={}; pid=None
    try:
        sockets=subprocess.check_output(['ss','-ltnp','sport = :11436'],text=True)
        match=re.search(r'pid=(\d+)',sockets);pid=int(match.group(1)) if match else None
        if pid:
            for line in (Path('/proc')/str(pid)/'environ').read_bytes().split(b'\0'):
                key,_,value=line.partition(b'=')
                if key in [b'OLLAMA_CONTEXT_LENGTH',b'OLLAMA_NUM_PARALLEL']:safe_env[key.decode()]=value.decode()
    except (OSError,subprocess.SubprocessError):pass
    env.update(server_pid=pid,selected_nonsecret_context_settings=safe_env)
    save(OUT/'ENVIRONMENT_CHECK.json',env)
    assert env['matches'],'Version/model unavailable or mismatch; stop without tasks'
    print('Old4: all have tool feedback; environment matches; no model calls',flush=True)

def select():
    assert read(OUT/'MOCK_RESULTS.json')['all_passed'] and not (OUT/'EXPERIMENT_PLAN.json').exists()
    env=local_metadata(show=True);assert env['matches']
    from safety_review import audit_plugins
    index=read(ROOT/'p0_pilot_20261111/PUBLIC_C1_PAIR_INDEX.json')
    assert index['revision']==REV
    paired=sorted(set(index['paired_ids'])-EXCLUDED)
    import yaml
    definitions={t['name'] for p in (REPO/'tools/definitions').glob('*.yaml') for t in (yaml.safe_load(p.read_text()) or {}).get('tools',[])}
    op=build_opener(ProxyHandler({}));chosen=[];review=[];downloads=[]
    for tid in paired:
        pair={}
        for mode in ['P0','P1']:
            path=OUT/'data/c1'/(tid+'_'+mode+'.json');path.parent.mkdir(parents=True,exist_ok=True)
            url=ORIGIN+'/resolve/'+REV+'/perturbed_tasks/c1/'+path.name
            with op.open(url,timeout=30) as f:blob=f.read();final_url=f.url
            path.write_bytes(blob);pair[mode]=(path,json.loads(blob))
            downloads.append(dict(url=url,resolved_download_url=final_url,path=str(path),bytes=len(blob),sha256=sha(path)))
        p0,t0=pair['P0'];p1,t1=pair['P1']
        required=list(dict.fromkeys(s['tool_name'] for s in t0['execution_trace']))
        alltools=set(required)|{s['tool_name'] for s in t1['execution_trace']}
        safety=audit_plugins(alltools);issues=list(safety['issues'])
        if any(n not in definitions for n in alltools):issues.append('missing tool definition')
        if t0.get('task_id')!=tid or t1.get('task_id')!=tid or t0.get('complexity')!='C1' or t1.get('complexity')!='C1':issues.append('invalid C1 pair')
        if t0.get('perturbation_mode')!='P0' or t1.get('perturbation_mode')!='P1':issues.append('mode mismatch')
        if t0['user_input']!=t1['user_input'] or t0['template_id']!=t1['template_id']:issues.append('pair input/template mismatch')
        if any(s.get('is_perturbed') for s in t0['execution_trace']):issues.append('P0 contains perturbation')
        item=dict(task_id=tid,path=str(p0),sha256=sha(p0),P1_path=str(p1),P1_sha256=sha(p1),required_tools=required,
                  P1_target_tools=[s['tool_name'] for s in t1['execution_trace'] if s.get('is_perturbed')],
                  audited_modules=safety['modules'],exclusion_reasons=issues,selected=not issues)
        review.append(item)
        if not issues:chosen.append(item)
        if len(chosen)==6:break
    save(OUT/'CANDIDATE_REVIEW.json',dict(source=ORIGIN,revision=REV,excluded_ids=sorted(EXCLUDED),reviewed=review,downloads=downloads,
        selection='First6 safe C1 paired tasks in ascending ID, exclude001-006/089; no outcomes/predicted success used',model_calls_during_selection=0))
    assert len(chosen)==6,'Insufficient safe paired new tasks; stop'
    cfg=read(ROOT/'sequential_calls_20261111/local_config.json')
    cfg['data']['task_dir']=str(OUT/'data/c1');cfg['data']['output_dir']=str(OUT/'results')
    save(OUT/'local_config.json',cfg)
    pre=read(OUT/'ENVIRONMENT_CHECK.json');model_info=env.get('show',{}).get('model_info',{})
    config_context=dict(request_explicit_context_length=None,server_context_length_setting=pre['selected_nonsecret_context_settings'].get('OLLAMA_CONTEXT_LENGTH'),
                        server_context_setting_source='user-owned daemon OLLAMA_CONTEXT_LENGTH; absent means unset, do not guess default',
                        model_parameters=env.get('show',{}).get('parameters'),model_max_context_length=model_info.get('qwen2.context_length'),
                        note='Model maximum is not configured runtime context; per-response /api/ps stored separately. No context parameter added to generation request.')
    sources={str(p):sha(p) for p in [OUT/'support.py',OUT/'sequential.py',OUT/'mock_check.py',OUT/'run_experiment.py',OUT/'prepare.py',OUT/'safety_review.py']}
    plan=dict(status='FROZEN_BEFORE_NEW_TASK_MODEL_CALLS',created_at=now(),commit=COMMIT,tasks=chosen,task_order=[x['task_id'] for x in chosen],
              source=ORIGIN,revision=REV,model='qwen2.5:14b',model_digest=DIGEST,ollama_version='0.23.2',base_url='http://127.0.0.1:11436/v1',
              settings=dict(temperature=0,max_tokens=2048,timeout=45,parallel_tool_calls=False,max_rounds=25,max_tool_calls=25,PYTHONHASHSEED=0,warmup=0),
              context_configuration=config_context,source_sha256=sources,config_sha256=sha(OUT/'local_config.json'),
              policy='No pre-validation/placeholder skip or failure barrier. Parseable objects passed to official sandbox; genuine validation/execution error returned unchanged. Only un-dispatchable format/security/limit errors are synthetic, with same original ID. No args filled, no extra calls, no executor retry.',
              judge='Unmodified JudgeSystem(None), offline; genuine sandbox dispatch trace only; failed validation dispatch is error, not success.',
              criterion=dict(require_verdicts=6,at_least4='P1 파일럿 검토 가능',at_most3='P1 보류',incomplete='기준 판단 보류'),
              interpretation='New6 separate routing pilot, never combine/replace previous3/6 or sequential1/3; no P1 execution',
              package_versions={n:importlib.metadata.version(n) for n in read(ROOT/'records/environment.json')['packages']})
    save(OUT/'EXPERIMENT_PLAN.json',plan);(OUT/'EXPERIMENT_PLAN.sha256').write_text(sha(OUT/'EXPERIMENT_PLAN.json')+'\n')
    print('FROZEN',plan['task_order'],'downloads',len(downloads),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['diagnose','select']);a=p.parse_args()
    diagnose() if a.stage=='diagnose' else select()
