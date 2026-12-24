"""E2 32B 사후 추가 계획 고정(모델 호출 없음). EXPERIMENT_PLAN_E2_32B.json과 .sha256을 만든다. 이미 있으면 중단한다.
원 계획 EXPERIMENT_PLAN_E2.json(수정하지 않음)을 읽어 과제·조건·S6h 노트·시드·과제별 순서·분석 정의·GPU 정책을 그대로 옮기고,
models를 32b 하나로 바꾼다. 과제별 조건 순서는 같은 규칙(random.Random(20261205), 과제 ID 순 shuffle)으로 다시 만들어 원 계획과 같은지 확인한다."""
import hashlib,importlib.metadata,json,random,subprocess
from datetime import datetime,timezone
from pathlib import Path
E2=Path(__file__).resolve().parent;R=Path('<DATA_DIR>');REPO=R/'ToolMaze'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
OUTP=E2/'EXPERIMENT_PLAN_E2_32B.json';assert not OUTP.exists() and not (E2/'EXPERIMENT_PLAN_E2_32B.sha256').exists()
BP=E2/'EXPERIMENT_PLAN_E2.json';bsha=sha(BP);assert bsha==(E2/'EXPERIMENT_PLAN_E2.sha256').read_text().strip()
B=read(BP)
git=lambda *a:subprocess.check_output(['git','--no-optional-locks','-C',str(REPO),*a],text=True).strip()
assert git('rev-parse','HEAD')==B['commit'] and not git('status','--porcelain')
rng=random.Random(B['seed']);cells=[(m,s) for m in ('P1','P2') for s in ('S0a','S2h','S5h','S6h')];order={}
for e in B['tasks']:c=list(cells);rng.shuffle(c);order[e['task_id']]=[list(x) for x in c]
assert order==B['condition_order_per_task'],'condition order differs from E2'
for e in B['tasks']:
    for k in ('path','P1_path','P2_path'):assert sha(e[k])==e[{'path':'sha256','P1_path':'P1_sha256','P2_path':'P2_sha256'}[k]]
p0_list=[['P0','S0a','P0',e['task_id'],1] for e in B['tasks']]
main_list=[['main',s,m,e['task_id'],1] for e in B['tasks'] for m,s in order[e['task_id']]]
assert p0_list+main_list==B['models']['14b']['run_order_list']
M=E2/'m_32b';assert read(M/'MOCK_E2_RESULTS.json')['all_passed']
pk=B['models']['14b']['package_versions'];assert all(importlib.metadata.version(n)==v for n,v in pk.items())
Q32=read(R/'s5h_posthoc_c1_32b_20261201/EXPERIMENT_PLAN_S5H.json')
LOAD=30769784832
shared=[E2/'e2_aux.py',E2/'analyze_e2_32b.py',E2/'analyze_e2.py',E2/'gpu_wait_32b.py',E2/'ps_check_32b.py',E2/'launch_e2_32b.sh',E2/'build_32b.py',E2/'mock_e2.py',E2/'freeze_e2_32b.py',E2/'CODE_DIFF_32B.patch']
src={str(p):sha(p) for p in sorted(M.glob('*.py'))};src.update({str(p):sha(p) for p in shared})
DIG='9f13ba1299afea09d9a956fc6a85becc99115a6d596fae201a5487a03bdc4368'
m32=dict(model='qwen2.5:32b',model_digest=DIG,request_extra={},request_extra_note='14B와 같이 추가 인자 없음(confirm_c1_32b·s5h_posthoc_c1_32b와 같음)',
         server=dict(pid='<PID>',gpu=B['gpu_policy']['gpu'],digest=DIG,port=11436,model='qwen2.5:32b'),phases=['P0','main'],
         context_configuration=dict(Q32['context_configuration'],expected_runtime_context_length=32768),
         execution_procedure=dict(warmup=dict(request_body={'model':'qwen2.5:32b'},request_timeout_sec=600,expected_runtime_context_length=32768,
             when=['P0 직전 1회'],note='로드 전용 /api/generate, prompt·options·keep_alive 없음. 그 뒤 /api/ps로 로드·digest·문맥 길이 확인(warmup.py), size==size_vram 확인(ps_check_32b.py). 요청 제한 600초는 s5h_posthoc_c1_32b_20261201과 같음')),
         config_sha256=sha(M/'local_config.json'),source_sha256=src,mock=dict(path=str(M/'MOCK_E2_RESULTS.json'),sha256=sha(M/'MOCK_E2_RESULTS.json')),
         previous_load_bytes=LOAD,previous_load_source='s5h_posthoc_c1_32b_20261201/WARMUP_LOG.jsonl ps_after size(=size_vram) 30,769,784,832',
         gpu_required_bytes=LOAD+2_000_000_000,run_order_list=p0_list+main_list,commit=B['commit'],package_versions=pk,
         code_origin='m_14b 복사, support.py의 MODEL_KEY·MODEL_NAME·DIGEST·PLAN_FILE과 local_config.json의 model·output_dir만 변경(CODE_DIFF_32B.patch)')
P=dict(B)
P.update(status='FROZEN_BEFORE_E2_32B_MODEL_CALLS',created_at=datetime.now(timezone.utc).isoformat(),
  experiment='c2_e2_20261204 32B 사후 추가(qwen2.5:32b)',
  posthoc=dict(statement='14B·GLM·Nemotron의 E2 결과(ANALYSIS_E2.json, 2026-12-05 22:02 KST 완료)를 본 뒤 정한 사후 추가 실험이다. 사용자 승인 2026-12-05. 32B 실행 허용은 이 실험에 한정.',
      base_plan=dict(path=str(BP),sha256=bsha,note='원 계획 파일은 수정하지 않았다. 과제·조건·S6h 노트·시드·과제별 순서·분석 정의·GPU 정책·대기 상한을 그대로 옮겼다.'),
      seen_results=str(E2/'ANALYSIS_E2.json')),
  models={'32b':m32},model_order=['32b'],
  model_exclusion=dict(excluded=None,note='32B 한 모델만 실행. 예상: s5h_posthoc_c1_32b_20261201 96단위 32분(약 20초/단위) 기준 최대 270단위 약 1.5시간'),
  gpu_policy=dict(B['gpu_policy'],required_bytes={'32b':m32['gpu_required_bytes']}),
  execution_procedure=dict(B['execution_procedure'],launcher=str(E2/'launch_e2_32b.sh'),
      per_model=[x.replace('gpu_wait.py','gpu_wait_32b.py').replace('ps_check.py','ps_check_32b.py') for x in B['execution_procedure']['per_model']]),
  analysis=dict(B['analysis'],wrapper='analyze_e2.py(sha 3cd3e15a…)를 수정하지 않고 32B 계획 파일을 읽게 하는 래퍼 analyze_e2_32b.py로 실행, 출력 ANALYSIS_E2_32B.json(기존 결과 파일 덮어쓰지 않음)'))
for k in ('task_selection','condition_order_per_task','tasks','task_order','seed','shuffle','s6h','conditions','prompt','settings','t_s5_stop','max_auto_retries','rules'):assert P[k]==B[k]
OUTP.write_text(json.dumps(P,ensure_ascii=False,indent=2,allow_nan=False)+'\n');(E2/'EXPERIMENT_PLAN_E2_32B.sha256').write_text(sha(OUTP)+'\n');print('FROZEN',sha(OUTP))
