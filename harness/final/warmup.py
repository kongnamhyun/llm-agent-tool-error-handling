"""model2_nemotron3nano_20261126: confirm_c1_32b_20261116/warmup.py 복사본. 모델 이름·계획 파일만 MODEL_NAME/PLAN_FILE로 바꿨다(trial 직전, P0_baseline 직전).
warm-up 1회(로드 전용) (2026-11-17, 사용자 승인 1안의 1항; 이번 32B 실험에 한해 허용).
본실행 시작 직전과 resume 직전에 한 번씩 실행한다:
  1) 서버 확인(동결된 PID·GPU·model digest; strategy_observed.server_check와 같은 함수). GPU 메모리는 실행 스크립트가 이 전후로 WARMUP_GPU.log에 기록한다
     (이 스크립트는 install_guard로 자식 프로세스를 막으므로 nvidia-smi를 직접 부르지 않는다)
  2) POST 127.0.0.1:11436/api/generate {"model":MODEL_NAME} — prompt 없음, options·keep_alive 없음(서버 기본값 그대로) → 모델 로드만, 생성 없음
     응답이 done=true, done_reason='load', 빈 response인지 확인
  3) GET /api/ps 로 qwen2.5:32b가 동결 digest로 로드되었는지, 런타임 컨텍스트 길이가 계획값과 같은지 확인
결과는 WARMUP_LOG.jsonl에 한 줄씩 덧붙인다(기존 줄은 바꾸지 않음). 하나라도 실패하면 exit 1 → 실행 스크립트가 본실행을 시작하지 않는다.
사용: python warmup.py launch|resume"""
import json
import sys
import time
import urllib.request
from support import OUT,DIGEST,MODEL_NAME,MODEL_KEY,PLAN_FILE,read,append,now,sha,install_guard

def main(purpose):
    install_guard(11436)
    import strategy_observed as SO
    plan=read(OUT/PLAN_FILE);plan={**plan,**plan['models'][MODEL_KEY]};w=plan['execution_procedure']['warmup'];srv=plan['server']
    rec=dict(purpose=purpose,at=now(),plan_sha256=sha(OUT/PLAN_FILE))
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    ok=False
    try:
        err=SO.server_check(srv);rec['server_check']=err or 'ok';assert err is None,err
        with op.open('http://127.0.0.1:11436/api/ps',timeout=15) as f:rec['ps_before']=[(m.get('name'),m.get('digest'),m.get('context_length')) for m in json.load(f).get('models',[])]
        body=json.dumps(w['request_body']).encode();assert json.loads(body)=={'model':MODEL_NAME}
        req=urllib.request.Request('http://127.0.0.1:11436/api/generate',data=body,headers={'Content-Type':'application/json'})
        t0=time.perf_counter()
        with op.open(req,timeout=w['request_timeout_sec']) as f:resp=json.load(f)
        rec['load_seconds']=round(time.perf_counter()-t0,2);rec['generate_response']=resp
        assert resp.get('done') is True and resp.get('done_reason')=='load' and not resp.get('response'),'not a load-only response'
        with op.open('http://127.0.0.1:11436/api/ps',timeout=15) as f:ps=json.load(f).get('models',[])
        m=next((x for x in ps if x.get('name')==MODEL_NAME),None);rec['ps_after']=m
        assert m is not None,MODEL_NAME+' not loaded'
        assert m.get('digest')==DIGEST,'loaded digest differs'
        assert m.get('context_length')==w['expected_runtime_context_length'],f"runtime context {m.get('context_length')} != {w['expected_runtime_context_length']}"
        ok=True
    except Exception as e:rec['error']=type(e).__name__+': '+str(e)
    rec.update(ok=ok,finished_at=now());append(OUT/'WARMUP_LOG.jsonl',rec)
    print(json.dumps({k:v for k,v in rec.items() if k!='generate_response'},ensure_ascii=False))
    return 0 if ok else 1

if __name__=='__main__':
    assert len(sys.argv)==2 and sys.argv[1] in ('P0','resume');sys.exit(main(sys.argv[1]))
