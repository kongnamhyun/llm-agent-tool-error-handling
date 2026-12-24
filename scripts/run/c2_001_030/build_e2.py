"""E2 실행 폴더 생성(모델 호출 없음). 모델별 폴더 m_14b, m_glm, m_nemo를 만든다.
코드 출처: stage0(strongrule_c1_14b_20261123 복사 + S6h)와 model2_nemotron3nano_20261126(모델 상수, REQUEST_EXTRA, phase 경로, reasoning_seen).
바꾼 곳은 모두 아래 sub() 호출에 있다. 각 치환은 원문에 정확히 한 번 있어야 한다(아니면 중단). 세 폴더의 코드는 support.py의 모델 상수 4줄만 다르다."""
import hashlib,json,shutil,sys
from pathlib import Path
E2=Path(__file__).resolve().parent;R=Path('<DATA_DIR>')
S0=E2/'stage0';NEMO=R/'model2_nemotron3nano_20261126'
MODELS={'14b':dict(name='qwen2.5:14b',digest='7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6',extra={},
                   extra_note='14B 기존 실험과 같이 추가 인자 없음'),
        'glm':dict(name='glm-4.7-flash:q4_K_M',digest='4475827791a269b02c8ec49b1c3bc1abb5846bacf3fae015b75d33986322d8f6',extra={'reasoning_effort':'none'},
                   extra_note='model2_glm47flash_20261125와 같음(사용자 결정 2026-11-25, 추론 비활성화)'),
        'nemo':dict(name='nemotron-3-nano:30b-a3b-q4_K_M',digest='b725f11174073334edd0c2ff396b8d4e66d7dab22a5a63717ccad5a08a270cf1',extra={'reasoning_effort':'none'},
                    extra_note='model2_nemotron3nano_20261126과 같음(사용자 결정 2026-11-25, 추론 비활성화)')}

def sub(text,old,new,name):
    assert text.count(old)==1,f'{name}: {old[:60]!r} count {text.count(old)}'
    return text.replace(old,new)

def build(key):
    m=MODELS[key];D=E2/f'm_{key}';assert not D.exists();D.mkdir()
    # 1) 그대로 복사
    for f in ['strategies.py','safety_review.py']:shutil.copy2(S0/f,D/f)                       # stage0(S6h 포함)
    for f in ['official_observed.py','prepare.py']:shutil.copy2(NEMO/f,D/f)   # MODEL_NAME/REQUEST_EXTRA/phase 경로판
    t=(NEMO/'timeout_flags.py').read_text()
    t=sub(t,"from support import OUT,read,save,now,jsonl,install_guard,PLAN_FILE","from support import OUT,read,save,now,jsonl,install_guard,PLAN_FILE,MODEL_KEY",'tf')
    t=sub(t,"plan=read(OUT/PLAN_FILE);","plan=read(OUT/PLAN_FILE);plan={**plan,**plan['models'][MODEL_KEY]};",'tf')   # c2_e2_20261204
    (D/'timeout_flags.py').write_text(t)
    # 2) support.py (stage0 기준)
    t=(S0/'support.py').read_text()
    t=sub(t,"DIGEST='7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6'\n",
          f"MODEL_KEY={key!r}   # c2_e2_20261204: 이 폴더의 모델\nMODEL_NAME={m['name']!r}\nDIGEST={m['digest']!r}\n"
          f"REQUEST_EXTRA={m['extra']!r}   # {m['extra_note']}\n",'support')
    t=sub(t,"PLAN_FILE='EXPERIMENT_PLAN_S5H.json'        # strongrule_c1_14b_20261123: plan file name given by the user instruction (2026-11-23)\n",
          "PLAN_FILE='../EXPERIMENT_PLAN_E2.json'      # c2_e2_20261204: 세 모델 공통 계획 파일(c2_e2_20261204/). plan()은 models[MODEL_KEY]를 위에 합친다\n",'support')
    t=sub(t,"    assert sha(p)==(OUT/'EXPERIMENT_PLAN_S5H.sha256').read_text().strip()\n    d=read(p)\n",
          "    assert sha(p)==(OUT/PLAN_FILE.replace('.json','.sha256')).read_text().strip()\n    d=read(p);d={**d,**d['models'][MODEL_KEY]}\n",'support')
    (D/'support.py').write_text(t)
    # 3) integrity.py (stage0 기준 + phase 경로 + REQUEST_EXTRA 검사, model2와 같은 줄)
    t=(S0/'integrity.py').read_text()
    t=sub(t,"        rb=OUT/'results'/expected['strategy']/rp\n        if dest!=OUT/expected['strategy']/expected['perturbation_mode']/rp/'runs'/expected['task_id']:",
          "        rb=OUT/'results'/expected['phase']/expected['strategy']/rp   # model2: phase in path\n        if dest!=OUT/expected['phase']/expected['strategy']/expected['perturbation_mode']/rp/'runs'/expected['task_id']:",'integrity')
    t=sub(t,"    if not wire:f.append('no wire requests')\n",
          "    if not wire:f.append('no wire requests')\n    from support import REQUEST_EXTRA          # model2: 모든 wire 요청에 REQUEST_EXTRA가 있어야 한다(14B는 빈 dict)\n"
          "    if any(b.get(k)!=v for b in wire for k,v in REQUEST_EXTRA.items()):f.append('wire request without REQUEST_EXTRA (reasoning_effort none)')\n",'integrity')
    (D/'integrity.py').write_text(t)
    # 4) warmup.py (Nemotron 기준, 목적 이름만)
    t=(NEMO/'warmup.py').read_text()
    t=sub(t,"sys.argv[1] in ('trial','P0_baseline','resume')","sys.argv[1] in ('P0','resume')",'warmup')
    t=sub(t,"from support import OUT,DIGEST,MODEL_NAME,PLAN_FILE,read,append,now,sha,install_guard","from support import OUT,DIGEST,MODEL_NAME,MODEL_KEY,PLAN_FILE,read,append,now,sha,install_guard",'warmup')
    t=sub(t,"plan=read(OUT/PLAN_FILE);","plan=read(OUT/PLAN_FILE);plan={**plan,**plan['models'][MODEL_KEY]};",'warmup')   # c2_e2_20261204: 공통 계획 + 이 모델 항목
    (D/'warmup.py').write_text(t)
    # 5) strategy_observed.py (Nemotron 기준)
    t=(NEMO/'strategy_observed.py').read_text()
    t=sub(t,"timeout_flags.unit_flags is flagged (status stopped_timeout_flag); mock file list.\"\"\"",
          "timeout_flags.unit_flags is flagged (status stopped_timeout_flag); mock file list.\n"
          "c2_e2_20261204 (2026-12-05): S6h; ResultSaver task_category from the task (c2); phases 'P0' and 'main'; main units run only for tasks whose\n"
          "P0 unit passed (otherwise recorded NOT_EXECUTED_P0_NOT_PASSED, never run); after every unit /api/ps size vs size_vram is recorded and the\n"
          "driver stops if they differ (stopped_partial_offload); timeout flags are recorded per unit but do not stop the driver; mock file list.\"\"\"",'so')
    t=sub(t,"task_category='c1')","task_category=task.get('complexity','C1').lower())",'so')
    t=sub(t,"MOCK_FILES=['MOCK_RESULTS.json','MOCK_P1_RESULTS.json','MOCK_P2_RESULTS.json','MOCK_STRATEGIES_RESULTS.json','MOCK_REP_RESULTS.json',\n"
            "            'MOCK_INTEGRITY_AMEND1_RESULTS.json','MOCK_S5H_RESULTS.json','MOCK_GATE_M2_RESULTS.json']\n",
          "MOCK_FILES=['MOCK_E2_RESULTS.json']      # c2_e2_20261204\n"
          "def p0_gate(tid):\n"
          "    \"\"\"c2_e2_20261204: main 단위 실행 조건 = 그 과제의 P0 단위가 UNIT_LOG_P0에 outcome OK로 있고 RUN.json official_pass가 True, official_verdict_usable이 True.\"\"\"\n"
          "    key=unit_key(('P0','S0a','P0',tid,1));rows=[r for r in jsonl(OUT/'UNIT_LOG_P0.jsonl') if r['unit']==key]\n"
          "    rj=unit_dir('P0','S0a','P0',tid,1)/'RUN.json';run=read(rj) if rj.exists() else {}\n"
          "    ok=len(rows)==1 and rows[0]['outcome']=='OK' and run.get('official_pass') is True and run.get('official_verdict_usable') is True\n"
          "    return dict(p0_unit=key,p0_outcome=rows[0]['outcome'] if rows else None,p0_official_pass=run.get('official_pass'),passed=ok)\n"
          "def ps_vram():\n"
          "    \"\"\"c2_e2_20261204: /api/ps에서 이 모델의 size·size_vram (읽기 전용).\"\"\"\n"
          "    try:\n"
          "        op=urllib.request.build_opener(urllib.request.ProxyHandler({}))\n"
          "        with op.open('http://127.0.0.1:11436/api/ps',timeout=10) as f:ms=json.load(f).get('models',[])\n"
          "    except Exception as e:return dict(at=now(),error=type(e).__name__+': '+str(e),found=False,equal=None)\n"
          "    x=next((m for m in ms if m.get('name')==MODEL),None)\n"
          "    if x is None:return dict(at=now(),found=False,equal=None,loaded=[m.get('name') for m in ms])\n"
          "    return dict(at=now(),found=True,size=x.get('size'),size_vram=x.get('size_vram'),equal=x.get('size')==x.get('size_vram'),context_length=x.get('context_length'))\n",'so')
    t=sub(t,"    order=[tuple(x) for x in d['run_order_list'] if x[0]==phase];",
          "    if phase=='main':assert read(OUT/'RUN_STATE_P0.json')['status']=='completed','P0 phase must be completed before main'   # c2_e2_20261204\n"
          "    order=[tuple(x) for x in d['run_order_list'] if x[0]==phase];",'so')
    t=sub(t,"        err=server_check(d['server'])\n",
          "        if phase=='main':                       # c2_e2_20261204: P0 불통과 과제의 단위는 실행하지 않고 그렇게 기록한다\n"
          "            g=p0_gate(tid)\n"
          "            if not g['passed']:\n"
          "                record(dict(unit=key,phase=phase,strategy=strategy,mode=mode,task_id=tid,rep=rep,outcome='NOT_EXECUTED_P0_NOT_PASSED',p0_gate=g,recorded_at=now()))\n"
          "                save(sp,state);continue\n"
          "        err=server_check(d['server'])\n",'so')
    t=sub(t,"                    integrity_failures=fails,outcome=outcome,timeout_flagged=tf['flagged']))\n",
          "                    integrity_failures=fails,outcome=outcome,timeout_flagged=tf['flagged'],timeout_flags=tf,ps_after=(ps:=ps_vram())))\n",'so')
    t=sub(t,"        if tf['flagged']:state.update(status='stopped_timeout_flag',stop_detail=key,timeout_flags=tf);break\n",
          "        if ps['found'] and not ps['equal']:state.update(status='stopped_partial_offload',stop_detail=key,ps_after=ps);break   # c2_e2_20261204\n",'so')
    (D/'strategy_observed.py').write_text(t)
    # 6) local_config.json (stage0 기준, 모델 이름과 출력 폴더)
    c=json.loads((S0/'local_config.json').read_text());c['agent']['model']=m['name'];c['data']['output_dir']=str(D/'results')
    (D/'local_config.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
    # 7) 모의 검증 스크립트(stage0 mock 기반, E2판)
    shutil.copy2(E2/'mock_e2.py',D/'mock_e2.py')
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(D.iterdir()) if f.is_file()}

if __name__=='__main__':
    out={k:build(k) for k in MODELS}
    (E2/'BUILD_E2.json').write_text(json.dumps(dict(models=MODELS,files=out),ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(out,indent=1))
