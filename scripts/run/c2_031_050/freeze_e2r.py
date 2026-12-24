"""E2-R 계획 고정(모델 호출 없음). e2r/EXPERIMENT_PLAN_E2R.json과 .sha256을 만든다. 이미 있으면 중단한다.
원 계획 EXPERIMENT_PLAN_E2.json·EXPERIMENT_PLAN_E2_32B.json은 읽기만 한다. 과제: stage0/C2_PRECHECK.json의 C2_task_031~050(모두 통과, 제외 0).
과제별 조건 순서: E2와 같은 규칙(random.Random(20261205)을 새로 만들고 과제 ID 순으로 8칸 shuffle)."""
import hashlib,importlib.metadata,json,random,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
D=Path(__file__).resolve().parent;E2=D.parent;R=Path('<DATA_DIR>');REPO=R/'ToolMaze';S0=E2/'stage0'
sys.path.insert(0,str(D/'m_14b'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
OUTP=D/'EXPERIMENT_PLAN_E2R.json';assert not OUTP.exists() and not (D/'EXPERIMENT_PLAN_E2R.sha256').exists()
B=read(E2/'EXPERIMENT_PLAN_E2.json');assert sha(E2/'EXPERIMENT_PLAN_E2.json')==(E2/'EXPERIMENT_PLAN_E2.sha256').read_text().strip()
B32=read(E2/'EXPERIMENT_PLAN_E2_32B.json');assert sha(E2/'EXPERIMENT_PLAN_E2_32B.json')==(E2/'EXPERIMENT_PLAN_E2_32B.sha256').read_text().strip()
git=lambda *a:subprocess.check_output(['git','--no-optional-locks','-C',str(REPO),*a],text=True).strip()
assert git('rev-parse','HEAD')==B['commit'] and not git('status','--porcelain')
from safety_review import audit_plugins
C2=R/'c2_survey_20261124';DD=C2/'data/perturbed_tasks/c2';man={f['path']:f['sha256'] for f in read(C2/'DATA_MANIFEST_C2.json')['files']}
pre=read(S0/'C2_PRECHECK.json')['rows'];chosen=[r for r in pre if 31<=int(r['task_id'][-3:])<=50]
assert [r['task_id'] for r in chosen]==[f'C2_task_{i:03d}' for i in range(31,51)] and all(r['passed'] for r in chosen)
tasks=[]
for r in chosen:
    tid=r['task_id'];e=dict(task_id=tid,group=r['group'],injection_candidates=r['candidates'],path_A=r['path_A'],path_B=r['path_B'],alt_A=r['alt_A'],alt_B=r['alt_B'],
                         shared=r['shared'],alt_not_candidate=r['alt_not_candidate'],precheck=r['checks'])
    for m,(kp,ks) in {'P0':('path','sha256'),'P1':('P1_path','P1_sha256'),'P2':('P2_path','P2_sha256')}.items():
        p=DD/f'{tid}_{m}.json';h=sha(p);assert h==man['perturbed_tasks/c2/'+p.name];e[kp]=str(p);e[ks]=h
        t=read(p);assert len(t['valid_paths'])==2 and t['task_id']==tid and t['perturbation_mode']==m
    a=audit_plugins(set(r['exposed']));assert a['safe'];e['audited_modules']=a['modules'];tasks.append(e)
SEED=B['seed'];assert SEED==20261205
rng=random.Random(SEED);cells=[(m,s) for m in ('P1','P2') for s in ('S0a','S2h','S5h','S6h')];order={}
for e in tasks:c=list(cells);rng.shuffle(c);order[e['task_id']]=[list(x) for x in c]
p0_list=[['P0','S0a','P0',e['task_id'],1] for e in tasks];main_list=[['main',s,m,e['task_id'],1] for e in tasks for m,s in order[e['task_id']]]
assert len(main_list)==160 and len({tuple(x) for x in main_list})==160
shared=[D/'e2_aux.py',D/'gpu_wait.py',D/'ps_check.py',D/'launch_e2r.sh',D/'build_e2r.py',D/'mock_e2.py',D/'freeze_e2r.py',D/'CODE_DIFF_E2R.patch',
        D/'analyze_e2r.py',D/'analyze_e2r_combined.py',E2/'analyze_e2.py']
models={}
for k in ('14b','glm','nemo','32b'):
    M=D/f'm_{k}';base=(B32 if k=='32b' else B)['models'][k];assert read(M/'MOCK_E2_RESULTS.json')['all_passed']
    pk=base['package_versions'];assert all(importlib.metadata.version(n)==v for n,v in pk.items())
    src={str(p):sha(p) for p in sorted(M.glob('*.py'))};src.update({str(p):sha(p) for p in shared})
    mm=dict(base);mm.update(config_sha256=sha(M/'local_config.json'),source_sha256=src,mock=dict(path=str(M/'MOCK_E2_RESULTS.json'),sha256=sha(M/'MOCK_E2_RESULTS.json')),
        run_order_list=p0_list+main_list,code_origin=f'c2_e2_20261204/m_{k} 복사, support.py PLAN_FILE과 local_config.json output_dir만 변경(CODE_DIFF_E2R.patch)')
    for x in ('model','model_digest','server','request_extra','context_configuration','execution_procedure','gpu_required_bytes','previous_load_bytes'):assert mm[x]==base[x]
    models[k]=mm
P=dict(B)
P.update(status='FROZEN_BEFORE_E2R_MODEL_CALLS',created_at=datetime.now(timezone.utc).isoformat(),experiment='c2_e2_20261204/e2r (E2-R: C2 확장 031~050)',
  posthoc=dict(statement='E2(14B·GLM·Nemotron)와 E2 32B 결과를 본 뒤 정한 사후 추가 실험이다. 사용자 승인 2026-12-09. 목적: C2 과제를 C1(48과제)과 비슷한 50과제(001~050)로 맞추고 새 과제에서 같은 비교를 다시 시험. 32B 실행 허용은 이 실험에 한정.',
      base_plans={'E2':dict(path=str(E2/'EXPERIMENT_PLAN_E2.json'),sha256=sha(E2/'EXPERIMENT_PLAN_E2.json')),'E2_32B':dict(path=str(E2/'EXPERIMENT_PLAN_E2_32B.json'),sha256=sha(E2/'EXPERIMENT_PLAN_E2_32B.json'))},
      seen_results=[str(E2/'ANALYSIS_E2.json'),str(E2/'ANALYSIS_E2_32B.json')],unchanged='기존 계획·결과 파일은 수정하지 않는다. 001~030은 다시 실행하지 않고 기존 결과를 쓴다. 051~100은 쓰지 않는다.'),
  task_selection=dict(rule='C2_task_031~050 20과제(stage0 사전 검사 100/100 통과, 제외 0).',excluded=[],precheck=B['task_selection']['precheck'],
      not_read=B['task_selection']['not_read'],groups={g:sum(e['group']==g for e in tasks) for g in ('1-to-1','1-to-n')},
      tasks_by_group={g:[e['task_id'] for e in tasks if e['group']==g] for g in ('1-to-1','1-to-n')}),
  tasks=tasks,task_order=[e['task_id'] for e in tasks],seed=SEED,
  shuffle='random.Random(20261205)을 새로 만들어 과제 ID 순서(031→050)대로 과제마다 8칸 [(P1,S0a),(P1,S2h),(P1,S5h),(P1,S6h),(P2,S0a),(P2,S2h),(P2,S5h),(P2,S6h)]를 shuffle. 네 모델 같은 순서.',
  condition_order_per_task=order,models=models,model_order=['14b','glm','nemo','32b'],
  model_exclusion=dict(excluded=None,note='네 모델 모두 실행. 예상: E2 실측(30과제: 14B 39분, GLM 34분, Nemotron 30분, 32B 49분)의 2/3 정도, 합계 약 1.7시간(대기 제외).'),
  gpu_policy=dict(B['gpu_policy'],deadline='2026-12-11T23:59:00+09:00',required_bytes={k:models[k]['gpu_required_bytes'] for k in models}),
  execution_procedure=dict(B['execution_procedure'],launcher=str(D/'launch_e2r.sh'),
      stop_scope='어느 모델에서든 멈추면 그 뒤(다음 모델 포함)를 시작하지 않고 보고한다. 순서 14B → GLM → Nemotron → 32B. 재실행·교체·병합 없음.'),
  analysis=dict(B['analysis'],
      e2r_sets=dict(
        primary_a='(a) 새 20과제 세트(031~050) 단독: 모델별 P2 공식 통과, 네 비교 정확 McNemar + Holm(핵심 S6h vs S2h). 래퍼 analyze_e2r.py → ANALYSIS_E2R.json',
        primary_b='(b) 001~050 합산 50과제 세트: 모델별 P2 공식 통과 수치(기술 통계). 래퍼 analyze_e2r_combined.py → ANALYSIS_E2R_COMBINED.json',
        reference='참고 분석: 합산 50과제 세트에 같은 네 비교 McNemar + Holm. "이미 결과를 본 001~030을 포함한 참고 검정"으로 표시한다.',
        secondary='보조: 20과제 세트와 50과제 합산 세트 각각 P1 통과, P1·P2 동시 통과, 경로 완료, 행동 분류, 3단계 전환, 비용, 전체/1-to-1/1-to-n 분할.',
        combined_sources={'001~030':'14B·GLM·Nemotron: c2_e2_20261204/m_* (EXPERIMENT_PLAN_E2.json), 32B: m_32b (EXPERIMENT_PLAN_E2_32B.json)','031~050':'e2r/m_*'},
        denominator='모델마다 그 세트에서 그 모델의 P0 통과 과제(합산은 001~030 E2 P0 통과 + 031~050 E2-R P0 통과)',
        wrapper_selftest='analyze_e2r_combined.py selftest: 001~030만으로 기존 ANALYSIS_E2.json·ANALYSIS_E2_32B.json과 tables·tests·p0_passed·s6h_verification 일치(네 모델) → e2r/SELFTEST_OLD_ONLY.json',
        wrapper_sha256={'analyze_e2r.py':sha(D/'analyze_e2r.py'),'analyze_e2r_combined.py':sha(D/'analyze_e2r_combined.py'),'analyze_e2.py':sha(E2/'analyze_e2.py')})))
for k in ('conditions','prompt','s6h','settings','t_s5_stop','max_auto_retries','rules','commit'):assert P[k]==B[k]
OUTP.write_text(json.dumps(P,ensure_ascii=False,indent=2,allow_nan=False)+'\n');(D/'EXPERIMENT_PLAN_E2R.sha256').write_text(sha(OUTP)+'\n');print('FROZEN',sha(OUTP))
