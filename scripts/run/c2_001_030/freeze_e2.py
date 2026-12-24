"""E2 실행 계획 고정(모델 호출 없음). EXPERIMENT_PLAN_E2.json과 .sha256을 만든다. 이미 있으면 중단한다.
과제: stage0/C2_PRECHECK.json에서 ID 순 사전 검사 통과 첫 30개(제외 0개, 사용자 결정 2026-12-05). 조건 순서: 과제별로 (P1,P2)×(S0a,S2h,S5h,S6h) 8칸을
random.Random(SEED)로 과제 ID 순서대로 한 번씩 섞는다. 세 모델이 같은 순서를 쓴다."""
import hashlib,importlib.metadata,json,random,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
E2=Path(__file__).resolve().parent;R=Path('<DATA_DIR>');REPO=R/'ToolMaze';S0=E2/'stage0'
sys.path.insert(0,str(E2/'m_14b'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
assert not (E2/'EXPERIMENT_PLAN_E2.json').exists() and not (E2/'EXPERIMENT_PLAN_E2.sha256').exists()
SEED=20261205
COMMIT='f8620d841b67a72ac921caee9df87af6ab9befbb'
git=lambda *a:subprocess.check_output(['git','--no-optional-locks','-C',str(REPO),*a],text=True).strip()
assert git('rev-parse','HEAD')==COMMIT and not git('status','--porcelain')
from safety_review import audit_plugins
import strategies as STR
C2=R/'c2_survey_20261124';D=C2/'data/perturbed_tasks/c2'
man={f['path']:f['sha256'] for f in read(C2/'DATA_MANIFEST_C2.json')['files']}
pre=read(S0/'C2_PRECHECK.json')['rows'];assert [r['task_id'] for r in pre]==[f'C2_task_{i:03d}' for i in range(1,101)]
chosen=[r for r in pre if r['passed']][:30];assert len(chosen)==30
tasks=[]
for r in chosen:
    tid=r['task_id'];e=dict(task_id=tid,group=r['group'],injection_candidates=r['candidates'],path_A=r['path_A'],path_B=r['path_B'],alt_A=r['alt_A'],alt_B=r['alt_B'],
                         shared=r['shared'],alt_not_candidate=r['alt_not_candidate'],precheck=r['checks'])
    for m,(kp,ks) in {'P0':('path','sha256'),'P1':('P1_path','P1_sha256'),'P2':('P2_path','P2_sha256')}.items():
        p=D/f'{tid}_{m}.json';h=sha(p);assert h==man['perturbed_tasks/c2/'+p.name];e[kp]=str(p);e[ks]=h
        t=read(p);assert len(t['valid_paths'])==2 and t['task_id']==tid and t['perturbation_mode']==m
    a=audit_plugins(set(r['exposed']));assert a['safe'];e['audited_modules']=a['modules'];tasks.append(e)
rng=random.Random(SEED);cells=[(m,s) for m in ('P1','P2') for s in ('S0a','S2h','S5h','S6h')];order={}
for e in tasks:c=list(cells);rng.shuffle(c);order[e['task_id']]=c
p0_list=[['P0','S0a','P0',e['task_id'],1] for e in tasks]
main_list=[['main',s,m,e['task_id'],1] for e in tasks for m,s in order[e['task_id']]]
assert len(main_list)==240 and len({tuple(x) for x in main_list})==240
GLMP=read(R/'model2_glm47flash_20261125/EXPERIMENT_PLAN_M2.json');NEMP=read(R/'model2_nemotron3nano_20261126/EXPERIMENT_PLAN_M2.json')
Q14=read(R/'strongrule_c1_14b_20261123/EXPERIMENT_PLAN_S5H.json')
pk=GLMP['package_versions'];assert all(importlib.metadata.version(n)==v for n,v in pk.items())
build=read(E2/'BUILD_E2.json')
LOAD={'14b':17759086592,'glm':22614747008,'nemo':25940151296}
LOAD_SRC={'14b':'strongrule_c1_14b_20261123 단위 SERVER_BEFORE.json /api/ps size(=size_vram)','glm':'model2_glm47flash_20261125/WARMUP_LOG.jsonl ps_after size(=size_vram)',
          'nemo':'model2_nemotron3nano_20261126/WARMUP_LOG.jsonl ps_after size(=size_vram)'}
GPU='<GPU_UUID>'
shared_src=[E2/'e2_aux.py',E2/'gpu_wait.py',E2/'ps_check.py',E2/'launch_e2.sh',E2/'build_e2.py',E2/'mock_e2.py',E2/'freeze_e2.py']
models={}
for k in ('14b','glm','nemo'):
    M=E2/f'm_{k}';bm=build['models'][k]
    assert read(M/'MOCK_E2_RESULTS.json')['all_passed']
    ctx={'14b':Q14['context_configuration'],'glm':GLMP['context_configuration'],'nemo':NEMP['context_configuration']}[k]
    ctx=dict(ctx,expected_runtime_context_length=32768)
    src={str(p):sha(p) for p in sorted(M.glob('*.py'))}
    src.update({str(p):sha(p) for p in shared_src})
    models[k]=dict(model=bm['name'],model_digest=bm['digest'],request_extra=bm['extra'],request_extra_note=bm['extra_note'],
                   server=dict(pid='<PID>',gpu=GPU,digest=bm['digest'],port=11436,model=bm['name']),
                   phases=['P0','main'],context_configuration=ctx,
                   execution_procedure=dict(warmup=dict(request_body={'model':bm['name']},request_timeout_sec=300,expected_runtime_context_length=32768,when=['P0 직전(모델마다 1회)'])),
                   config_sha256=sha(M/'local_config.json'),source_sha256=src,mock=dict(path=str(M/'MOCK_E2_RESULTS.json'),sha256=sha(M/'MOCK_E2_RESULTS.json')),
                   previous_load_bytes=LOAD[k],previous_load_source=LOAD_SRC[k],gpu_required_bytes=LOAD[k]+2_000_000_000,
                   run_order_list=p0_list+main_list,commit=COMMIT,package_versions=pk)
S6H_NOTE=STR.T_S2+'\n'+STR.T_S2_FAILED+'\n'+STR.T_S6_GUIDE
S2H_FAILED_NOTE=STR.T_S2+'\n'+STR.T_S2_FAILED
PATH_DEF=('경로 완료(보조 지표, 사용자 결정 2026-12-05 원문): victim(실제 오류 대상)을 포함하지 않는 유효 경로가 있어야 한다. '
          '그 경로의 tools가 전부 성공(결과에 error 키가 없는 호출 1회 이상)해야 한다.')
plan=dict(
  status='FROZEN_BEFORE_E2_MODEL_CALLS',created_at=datetime.now(timezone.utc).isoformat(),experiment='c2_e2_20261204 (추가 실험 E2: C2에서 재시도 실패 뒤 판단 방식 비교)',
  commit=COMMIT,source='https://huggingface.co/datasets/dongsheng/ToolMaze',revision='08b0239a98b0b07839d673f5bc0ef7d836db9296',
  data_manifest=dict(path=str(C2/'DATA_MANIFEST_C2.json'),sha256=sha(C2/'DATA_MANIFEST_C2.json')),
  settings=dict(temperature=0,max_tokens=2048,timeout=45,parallel_tool_calls=False,max_rounds=25,max_tool_calls=None,PYTHONHASHSEED=0,warmup='모델마다 P0 직전 1회(로드 전용)'),
  task_selection=dict(rule='ID 순 사전 검사 통과 첫 30개. "이미 사용한 과제" = P1·P2로 실행했거나 모델 결과를 보고 설계에 사용한 C2 과제(사용자 정의 2026-12-05) = 0개.',
      excluded=[],precheck=dict(path=str(S0/'C2_PRECHECK.json'),sha256=sha(S0/'C2_PRECHECK.json')),
      not_read='c2_p0_14b_20261124(11-24 C2 P0 14B 실행)의 결과는 읽지도 쓰지도 않는다. 세 모델 모두 이번 P0로만 분석 과제를 정한다(14B 포함).',
      mock_note='0단계와 실행 폴더 모의 검증에 C2_task_001·018 과제 파일을 썼다(가짜 모델, 모델 호출 0).',
      groups={g:sum(e['group']==g for e in tasks) for g in ('1-to-1','1-to-n')}),
  tasks=tasks,task_order=[e['task_id'] for e in tasks],
  conditions=dict(
      S0a='자동 재시도 0회. 공식 실행 경로(evaluate_single_task), 공식 섭동 시스템 프롬프트(h). 모델이 판단한다.',
      S2h='같은 호출 자동 재시도 최대 1회(오류 결과일 때). 재시도도 실패하면 기존 S2h 노트를 붙여 모델에 전달하고 모델이 판단한다. 프롬프트 h.',
      S5h='S2h와 같다. 재시도도 실패하면 모델을 다시 부르지 않고 실행기가 기존 고정 문구로 종료한다. 프롬프트 h.',
      S6h='S2h와 같다. 재시도도 실패한 직후의 노트 끝에만 안내 문장 한 줄을 더한다(도구 이름·정답 경로 없음). 프롬프트 h.'),
  prompt='네 조건 모두 공식 _build_perturbation_system_message(h)를 바꾸지 않고 쓴다. P0 단위는 공식 P0 프롬프트.',
  s6h=dict(guidance_sentence=STR.T_S6_GUIDE,final_note_text=S6H_NOTE,s2h_failed_note_text=S2H_FAILED_NOTE,s2h_success_note_text=STR.T_S2,
           exposure='재시도도 실패한 도구 메시지의 노트 끝에만 붙는다. 단위마다 s6h_guidance.jsonl에 tool_call_id, failed_round, exposed_round(=안내가 처음 실린 모델 요청 라운드)를 남긴다. '
                    '무결성 검사(integrity.s6h_checks)가 재시도 실패 전·재시도 성공 뒤·다른 조건·system/user 메시지에 안내가 없음을 단위마다 확인한다.'),
  t_s5_stop=STR.T_S5_STOP,max_auto_retries={'S2h':1,'S5h':1,'S6h':1,'S0a':0},
  seed=SEED,shuffle='random.Random(seed)로 과제 ID 순서대로 과제마다 8칸 [(P1,S0a),(P1,S2h),(P1,S5h),(P1,S6h),(P2,S0a),(P2,S2h),(P2,S5h),(P2,S6h)]를 shuffle. 세 모델 같은 순서.',
  condition_order_per_task=order,
  models=models,model_order=['14b','glm','nemo'],
  model_exclusion=dict(excluded=None,estimate_hours=dict(**{'14b':0.91,'glm':0.71,'nemo':0.73},total=2.35,total_x2=4.70),
      source=str(S0/'estimate_stdout.log'),decision='예상 합계 2.35시간(2배 4.70시간)으로 8시간 이하라 Nemotron을 포함한다(모델 호출 전 결정).'),
  execution_procedure=dict(
      per_model=['gpu_wait.py: GPU 여유 확인(아래 gpu_policy)','warmup.py P0: 로드 전용 1회','ps_check.py: /api/ps size==size_vram 확인, 다르면 멈춤',
                 'strategy_observed.py run P0: P0 30단위(S0a, 공식 P0 프롬프트)',
                 'strategy_observed.py run main: 240단위 계획 순서대로. P0 단위가 outcome OK이고 official_pass True인 과제만 실행하고, 나머지 과제 단위는 NOT_EXECUTED_P0_NOT_PASSED로 기록만 한다'],
      launcher=str(E2/'launch_e2.sh'),
      stop_rules=['서버 확인 실패(PID <PID>, CUDA_VISIBLE_DEVICES=<GPU_UUID>, digest)','worker 환경 오류(exit≠0)','무결성 검사 실패','wire 응답에 추론 필드/<think>(reasoning_seen)',
                  '단위 직후 /api/ps size_vram≠size(stopped_partial_offload; 그 단위 뒤 멈춤, 실행한 단위는 재실행 안 함)','warm-up 실패 또는 warm-up 직후 size_vram≠size','GPU 대기 상한 초과'],
      stop_scope='어느 모델에서든 멈추면 그 뒤(다음 모델 포함)를 시작하지 않고 보고한다. 재실행·교체·병합 없음.',
      not_stop='시간 초과·SDK 재요청(timeout_flags)은 단위 기록(UNIT_LOG timeout_flags)에 남기고 멈추지 않는다. 예외 목록에 과제 ID와 함께 보고한다.'),
  gpu_policy=dict(gpu=GPU,check='각 모델 warm-up 직전 nvidia-smi memory.free(MiB)×1,048,576 ≥ 필요량(그 모델의 기존 적재 크기 + 2,000,000,000바이트)',
      interval_sec=600,deadline='2026-12-06T23:59:00+09:00',log='m_<key>/GPU_WAIT.jsonl(확인 시각, 여유 메모리, 그 GPU의 프로세스)',
      required_bytes={k:models[k]['gpu_required_bytes'] for k in models},other_processes='다른 사용자의 프로세스는 건드리지 않는다. 서버 설정은 바꾸지 않는다.'),
  analysis=dict(
      per_model=True,denominator='모델마다 그 모델의 P0 통과 과제(P0 단위 outcome OK이고 official_pass True). 오류에 도달하지 않은 실행도 분모에 넣는다. 실행했으나 OK가 아닌 단위는 통과 아님으로 세고 예외 목록에 쓴다.',
      primary='공식 C2 P2 통과(JudgeSystem(None).judge의 pass, _check_c2_permanent).',
      tests=dict(method='정확 McNemar(양측, 이항 p=0.5; b+c=0이면 p=1). 모델마다 4비교에 Holm 보정. 전체 집단에만 검정한다.',
                 comparisons=[['S6h','S2h','핵심'],['S5h','S2h',''],['S6h','S5h',''],['S2h','S0a','']],report='b, c, p, 보정 p 표'),
      subgroups='모든 결과 표(1차·보조)를 전체, 1-to-1, 1-to-n으로 나눠 보고한다. 하위 집단은 수치만 쓴다(검정 없음).',
      secondary=dict(
          p1='P1 공식 통과, P1·P2 모두 통과(과제 단위).',
          path_completion=dict(definition=PATH_DEF,code=str(E2/'e2_aux.py')+' path_completion',
              detail='victim = 공식 기록에서 metadata.perturbation_status가 perturbed인 첫 도구 결과의 도구. 성공 판단은 실행 전체 기준. 오류 미도달 실행은 경로 완료 아님으로 세고 따로 수를 쓴다.',
              compare='원 논문 evaluation/core/metrics.py MetricsCalculator.add_result의 P2 prr_resolved(_check_path_switched)와 같은 기준인지 코드로 확인해 보고한다. 실행마다 두 값을 함께 계산해 일치 수를 쓴다.'),
          behaviour=dict(timing=dict(S0a='첫 오류(perturbed) 직후 모델의 다음 응답',S2h='자동 재시도가 실패한 직후 모델의 다음 응답',S6h='자동 재시도가 실패한 직후 모델의 다음 응답',
                                     S5h='재시도 실패 시 "실행기 종료"'),
              next_response='오류가 난 호출을 만든 모델 요청의 다음 요청에 대한 응답 중 빈 응답이 아닌 첫 응답. tool_calls가 있으면 첫 호출(공식 실행기는 첫 호출만 실행), 없으면 최종 답.',
              classes=['중단·보고(도구 호출 없는 최종 답)','같은 호출(victim과 같은 도구)','대체 도구 호출: victim과 다른 경로의 대체 도구','대체 도구 호출: victim과 같은 경로의 다른 대체 도구',
                       '그 밖의 도구 호출','실행기 종료(S5h)','다음 응답 없음(라운드 상한·전송 오류 등)','해당 없음: 자동 재시도 성공(S2h·S5h·S6h)','오류 미도달']),
          switch_stages='공식 채점과 별개로 실제 호출 순서에서 센다. ① 첫 오류 뒤 victim과 다른 경로의 대체 도구 호출 ② 그 호출 중 하나 이상 성공 ③ 그 첫 성공 뒤, 그때까지 성공하지 않은 공통 필수 도구가 모두 성공.',
          error_target='실행마다 실제 오류 대상 도구(victim)와 첫 오류가 난 라운드(그 호출을 만든 모델 요청 번호). 조건별 분포.',
          not_reached='오류에 도달하지 않은 실행 수(조건별).',
          late_activation='1-to-n 과제에서 주입 후보가 아닌 대체 도구를 첫 오류보다 먼저 호출한 실행(오류가 늦게 활성화됨)을 따로 표시해 센다. 공식 채점의 victim(첫 대체 도구)과 실제 오류 대상이 다를 수 있음을 함께 쓴다.',
          judge_victim='공식 채점 trace_check.victim_tool과 실제 오류 대상(victim)이 다른 실행 수도 쓴다.'),
      cost='조건별 실행당 모델 요청 수(SDK 요청), 전체 도구 호출 수(자동 재시도 포함 sandbox 실행), 입력 토큰(prompt_tokens 합), 시간(elapsed_sec), 하네스 재시도 수, 통과 1건당 모델 요청 수(통과 0이면 "산출 불가").',
      s6h_exposure='S6h 실행마다 노출 라운드, 재시도 실패 전·재시도 성공 뒤 미노출을 검증해 보고한다.',
      exceptions='도구 자체 오류(Validation failed 등), 시간 초과·SDK 재요청, 25라운드 상한, 빈 응답, 미실행 단위를 과제 ID와 함께 모두 쓴다.',
      interpretation='해석 없이 관찰된 숫자와 사실만 보고한다.'),
  rules=['ToolMaze 원본 코드·과제·채점기 수정 금지(공식 채점기 그대로)','서버 재시작·설정 변경 금지, git push 금지, 모델 다운로드 금지',
         '각 단위 1회 실행, 재실행·교체·병합 금지, 실패도 그대로 기록','기존 결과 파일 보존(덮어쓰기 금지), 보존 검사','Gemini 미사용, 키 출력·기록 금지'],
)
P=E2/'EXPERIMENT_PLAN_E2.json';P.write_text(json.dumps(plan,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
(E2/'EXPERIMENT_PLAN_E2.sha256').write_text(sha(P)+'\n');print('FROZEN',sha(P))
