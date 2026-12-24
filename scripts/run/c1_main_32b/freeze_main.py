"""Freeze the 32B confirmation plan (confirm_c1_32b_20261116, instructed 2026-11-16; copied from main_c1_14b_20261113/freeze_main.py). No network, no model call.
Tasks: 48 selected tasks (C1_task_031..078) from strategies_v2_20261112/MAIN_TASK_SELECTION.json (read-only, hash-verified).
Units (phase, strategy, mode, task, rep): phase P0_baseline = S0a x P0 x 48 x rep1 (S0a P0 == S0b P0, official path);
phase main = 3 conditions (S0a, S2h, S4h) x {P1,P2} x 48 x rep1. Order: phase P0_baseline first, then main; inside each phase (rep block)
a fixed-seed random permutation (random.Random(f'{SEED}|{phase}|rep{rep}')), same rule as the 14B main plan.
'trial' (run in the trial_20261116 subfolder, which holds byte-identical code): 12 units on already-used development tasks
C1_task_019/020/022 (strategies_v2_20261112 plan entries): S0a P0, S2h P1, S2h P2, S4h P1, each x 3 tasks, rep1, phase 'trial', fixed order.
2026-11-17 (사용자 승인 1안, 본실행 계획에만 추가): execution_procedure.warmup = "warm-up 1회(로드 전용)" (warmup.py, launch_main.sh, launch_resume.sh),
timeout_policy (timeout_flags.py로 단위별 기록·표시, 시간 초과로는 멈추지 않음), analysis.timeout_sensitivity (포함 주 분석 + 제외 민감도 분석).
mock_timeout.py(MOCK_TIMEOUT_RESULTS.json)가 통과해야 본실행 계획을 고정한다."""
import copy
import importlib.metadata
import random
from pathlib import Path
from support import OUT,ROOT,COMMIT,DIGEST,read,sha,save,now,install_guard

SEL=ROOT/'strategies_v2_20261112'/'MAIN_TASK_SELECTION.json'
SEED=20261113
CONDITIONS=['S0a','S2h','S4h']
REPS=(1,)
TRIAL_SRC=ROOT/'strategies_v2_20261112'/'EXPERIMENT_PLAN.json'
TRIAL_TASKS=['C1_task_019','C1_task_020','C1_task_022']
TRIAL_ARMS=[('S0a','P0'),('S2h','P1'),('S2h','P2'),('S4h','P1')]
SERVER=dict(pid='<PID>',gpu='<GPU_UUID>',digest=DIGEST,port=11436)

def build_order(tasks):
    order=[]
    for rep in REPS:
        block=[['P0_baseline','S0a','P0',t,rep] for t in tasks];random.Random(f'{SEED}|P0_baseline|rep{rep}').shuffle(block);order+=block
    for rep in REPS:
        block=[['main',c,m,t,rep] for c in CONDITIONS for m in ('P1','P2') for t in tasks];random.Random(f'{SEED}|main|rep{rep}').shuffle(block);order+=block
    return order

def build_trial_order():return [['trial',c,m,t,1] for c,m in TRIAL_ARMS for t in TRIAL_TASKS]

ANALYSIS=dict(
    analysis_set=dict(primary='tasks whose 32B P0_baseline (rep1) official verdict is PASS',sensitivity=['all 48 tasks']),
    unit_outcome='official JudgeSystem verdict (llm_client=None) of a finished unit; units with outcome != OK (environment/interrupted/integrity) are missing, never PASS/FAIL',
    primary_metric=dict(name='discrimination success (구분 성공)',unit_definition='for the same task and condition (rep1): P1 official PASS AND P2 official PASS',
                        missing='a task is missing for a condition unless both its P1 and P2 units are valid'),
    primary_comparisons=[['S2h','S0a'],['S4h','S0a']],
    tests=dict(binary='exact McNemar test (two-sided exact binomial on discordant task pairs b, c with p=0.5; p=1 if b+c=0) on task-level outcomes',
               ci='task-level bootstrap 95% percentile CI (10,000 resamples of tasks with replacement, numpy default_rng(20261113)) for each condition rate and each paired difference; '
                  'for PRR/RC the official calculator is re-run on each resample (2,000 resamples, same seed)',
               multiplicity='Holm correction over the 2 primary comparisons for the primary metric; secondary metrics: Holm within each metric, reported as secondary'),
    secondary=['P1 official PASS','P2 official PASS','official TSR/PRR/RC (unmodified evaluation.core.MetricsCalculator.add_result, one calculator per (condition, mode))',
               'action right after the error (aux_metrics_reference definitions, as in the 14B report)','timeouts and re-requests (agent-level transport retries, SDK-level retries, empty-response re-requests)'],
    model_comparison=dict(kind='descriptive only, no test',set='tasks that are P0 PASS for both models (14B: P0_baseline majority PASS over rep1..3; 32B: rep1 PASS)',
                          content='discrimination success rate of the same condition side by side; 14B uses rep1 units only (same number of reps as 32B); 14B and 32B results are never combined or replaced',
                          source_14b='main_c1_14b_20261113 (read-only; ANALYSIS_UNITS_20261116.json)'),
    stability='not computed: one rep per unit',
    auxiliary_definitions='aux_metrics_reference.py (byte copy of the 14B main file), nondeterminism.py normalisation where needed',
    known_caveats=['S0a and S1h..S4h share the official perturbation prompt; prompt bases are not compared',
                   'S2 harness retries appear as tool calls in the official trace, so the official judge and PRR/RC count them; model-own re-calls are reported separately'])

RULES=dict(
    stop='stop immediately on environment fault (worker exit != 0, transport error), integrity failure, or failed server check (PID <PID>, CUDA_VISIBLE_DEVICES <GPU_UUID>, qwen2.5:32b digest) before a unit',
    started_unit='a unit whose RUN.json exists has started; if it failed or was interrupted (e.g. server lost, reboot) it is recorded as a failure and never rerun',
    resume='units not yet started may be continued with "strategy_observed.py resume" only after the user restarts the server if needed and approves; server/plan/source/task hashes are re-checked first',
    no_replace='existing results are never replaced or merged; RUN_STATE.json and UNIT_LOG.jsonl are appended across resumes')

def context_configuration(env):
    """Same fields as the 14B plan (taken there from the dev plan); values from this folder's metadata-only ENVIRONMENT_CHECK.json (qwen2.5:32b /api/show)."""
    show=env.get('show',{})
    return dict(request_explicit_context_length=None,server_context_length_setting=env['selected_nonsecret_context_settings'].get('OLLAMA_CONTEXT_LENGTH'),
                server_context_setting_source='user-owned daemon OLLAMA_CONTEXT_LENGTH; absent means unset, do not guess default',
                model_parameters=show.get('parameters'),model_max_context_length=show.get('model_info',{}).get('qwen2.context_length'),
                note='Model maximum is not configured runtime context; per-response /api/ps stored separately. No context parameter added to generation request.')

def main(kind):
    for f in ['MOCK_RESULTS.json','MOCK_P1_RESULTS.json','MOCK_P2_RESULTS.json','MOCK_STRATEGIES_RESULTS.json','MOCK_REP_RESULTS.json','MOCK_INTEGRITY_AMEND1_RESULTS.json']+(['MOCK_TIMEOUT_RESULTS.json'] if kind=='main' else []):assert read(OUT/f)['all_passed']
    assert not (OUT/'EXPERIMENT_PLAN.json').exists();install_guard(None)
    assert (OUT.name=='trial_20261116')==(kind=='trial'),'trial plan only in the trial subfolder, main plan only in the main folder'
    env=read(OUT/'ENVIRONMENT_CHECK.json');assert env['matches'] and env['expected_digest']==DIGEST and env['server_pid']==SERVER['pid']
    sel=read(SEL);assert sel['enough'] and sel['selected_count']==48 and sel['revision']=='08b0239a98b0b07839d673f5bc0ef7d836db9296'
    dev=read(ROOT/'strategies_dev_20261112'/'EXPERIMENT_PLAN.json')
    if kind=='main':entries=sel['selected']
    else:
        src=read(TRIAL_SRC);entries=[next(t for t in src['tasks'] if t['task_id']==tid) for tid in TRIAL_TASKS]
        assert not set(TRIAL_TASKS)&set(sel['task_order']),'trial must not use main tasks'
    tasks=[]
    for e in entries:
        t=copy.deepcopy(e)
        for k,h in [('path','sha256'),('P1_path','P1_sha256'),('P2_path','P2_sha256')]:assert sha(Path(t[k]))==t[h]
        for m in t['audited_modules'].values():assert sha(Path(m['path']))==m['sha256']
        tasks.append(t)
    task_order=sel['task_order'] if kind=='main' else TRIAL_TASKS
    order=build_order(task_order) if kind=='main' else build_trial_order()
    assert len({tuple(u) for u in order})==len(order) and len(order)==(48+288 if kind=='main' else 12)
    import strategies as STR
    names=['support.py','prepare.py','env_check.py','official_observed.py','strategies.py','strategy_observed.py','integrity.py','mock_strategies.py','mock_rep.py',
           'freeze_main.py','holdout_functions.py','safety_review.py','nondeterminism.py','aux_metrics_reference.py','mock_integrity_amend1.py']+(
           ['warmup.py','timeout_flags.py','mock_timeout.py','launch_main.sh','launch_resume.sh'] if kind=='main' else [])
    common=dict(created_at=now(),commit=COMMIT,model='qwen2.5:32b',model_digest=DIGEST,ollama_version='0.23.2',
                base_url='http://127.0.0.1:11436/v1',settings=dev['settings'],context_configuration=context_configuration(env),
                source=sel['source'],revision=sel['revision'],tasks=tasks,task_order=task_order,
                conditions=CONDITIONS,strategies=STR.STRATEGIES,templates=STR.TEMPLATES,max_auto_retries=STR.MAX_AUTO_RETRIES,server=SERVER,seed=SEED,
                run_order_list=order,rules=RULES,source_sha256={str(OUT/n):sha(OUT/n) for n in names},config_sha256=sha(OUT/'local_config.json'),
                implementation_source=dict(copied_from=str(ROOT/'main_c1_14b_20261113'),plan_sha256=sha(ROOT/'main_c1_14b_20261113'/'EXPERIMENT_PLAN.json'),
                                           amendment_1_sha256=sha(ROOT/'main_c1_14b_20261113'/'EXPERIMENT_PLAN_AMENDMENT_1.json'),code_diff=str(ROOT/'confirm_c1_32b_20261116'/'CODE_DIFF.patch')),
                package_versions={n:importlib.metadata.version(n) for n in read(ROOT/'records/environment.json')['packages']})
    if kind=='main':
        tr=read(OUT/'TRIAL_REPORT_20261116.json');ctx=tr['runtime_context_length'];assert ctx==[32768],ctx
        mt=read(OUT/'MOCK_TIMEOUT_RESULTS.json')
        plan=dict(status='FROZEN_BEFORE_MAIN_MODEL_CALLS',**common,
                  execution_procedure=dict(warmup=dict(
                      label='warm-up 1회(로드 전용)',
                      when='본실행 시작 직전 1회(launch_main.sh), 그리고 매 resume 직전 1회(launch_resume.sh). 이번 32B 실험에 한해 허용(사용자 승인 2026-11-17).',
                      request='POST http://127.0.0.1:11436/api/generate',request_body={'model':'qwen2.5:32b'},
                      request_note='prompt·options·keep_alive 없음: 모델 로드만 하고 생성하지 않는다. 서버 설정(KEEP_ALIVE 120s 등)은 바꾸지 않는다.',
                      request_timeout_sec=600,
                      checks=['서버 확인(PID <PID>, CUDA_VISIBLE_DEVICES <GPU_UUID>, qwen2.5:32b digest)','응답 done=true, done_reason=load, 빈 response',
                              '/api/ps에 qwen2.5:32b가 동결 digest로 로드됨','/api/ps context_length == expected_runtime_context_length'],
                      expected_runtime_context_length=32768,expected_runtime_context_source='TRIAL_REPORT_20261116.json runtime_context_length (시험 12단위 /api/ps 관측값)',
                      on_failure='드라이버를 시작하지 않고 보고한다',
                      records=['WARMUP_LOG.jsonl (warmup.py, 덧붙이기만)','WARMUP_GPU.log (실행 스크립트, warm-up 전후 GPU 메모리)'],
                      reason='시험 실행에서 32B 콜드 로드 중 첫 요청이 공식 Agent 요청 시간 제한 45초를 넘어 SDK가 1회 재요청함(TRIAL_REPORT_20261116.md)',
                      not_counted='warm-up 요청은 단위가 아니며 결과·분석에 들어가지 않는다'),
                    launch_command='bash '+str(OUT/'launch_main.sh'),resume_command='bash '+str(OUT/'launch_resume.sh')+' <N>  (사용자 승인 후에만)'),
                  timeout_policy=dict(
                      per_unit_record='timeout_flags.py가 각 단위의 원시 기록(requests/responses/wire_requests/wire_responses.jsonl, stdout.log)에서 계산해 TIMEOUT_FLAGS.json에 기록한다: '
                                      'sdk_http_retries(SDK 재요청 수), wire_without_response(응답 없는 요청 = 시간 초과·연결 실패 수), sdk_call_errors, sdk_timeout_errors, agent_transport_retries, empty_rerequests(보고만)',
                      flag='sdk_http_retries, wire_without_response, sdk_call_errors, agent_transport_retries 중 하나라도 > 0 이면 flagged=True',
                      continue_on_timeout='SDK 재요청으로 회복된 시간 초과는 실행을 멈추지 않는다(드라이버 코드 변경 없음: 회복된 단위는 기존 규칙대로 무결성 검사를 거쳐 OK로 기록되고 다음 단위로 진행). mock_timeout.py로 확인',
                      still_stop='무결성 실패와 환경 장애는 기존 규칙대로 정지한다. 한 요청의 SDK 3회 시도(45초 x 3)가 모두 실패하면 공식 Agent는 "Request timed out."을 재시도 대상으로 보지 않아 '
                                 '"Error during execution"으로 과제를 끝내며, 이는 기존 규칙상 전송 오류(common_environment_fault, worker exit 2) = 환경 장애로 정지한다(코드 변경 없음, mock_timeout.py exhausted 사례로 확인)',
                      during_run='진행 중 확인 때마다 timeout_flags.py를 실행해 표시 단위를 보고한다',
                      mock=dict(file='MOCK_TIMEOUT_RESULTS.json',sha256=sha(OUT/'MOCK_TIMEOUT_RESULTS.json'),all_passed=mt['all_passed'],cases=[c['name'] for c in mt['cases']])),
                  run_order='phase P0_baseline (S0a x P0 x 48, rep1; S0a P0 == S0b P0) then phase main (S0a, S2h, S4h x P1,P2 x 48, rep1); fixed-seed permutation inside each phase; each unit once',
                  units=dict(P0_baseline=48,main=288,total=len(order)),analysis=dict(**ANALYSIS,timeout_sensitivity=dict(
                      primary='모든 유효 단위 포함(표시된 단위 포함)이 주 분석이다',
                      sensitivity='표시된(flagged) 단위를 제외한 민감도 분석을 함께 보고한다: 비교마다 그 과제의 P0_baseline 단위, 비교하는 두 조건의 P1·P2 단위 중 하나라도 표시되면 그 과제를 제외하고 '
                                  '같은 검정(exact McNemar + Holm, 과제 부트스트랩 95% CI)을 다시 계산한다. 조건별 비율·보조 지표는 표시된 단위를 뺀 값을 함께 낸다. 표시된 단위가 0개면 두 분석은 같다고 적는다',
                      report='표시된 단위 목록과 건수(조건·모드별)를 결과 보고서에 싣는다')),
                  derived_from=dict(selection=str(SEL),selection_sha256=sha(SEL),trial_plan_sha256=sha(OUT/'trial_20261116'/'EXPERIMENT_PLAN.json'),
                                    trial_report=str(OUT/'TRIAL_REPORT_20261116.md')),
                  interpretation='32B confirmation experiment (32B allowed for this experiment only). Never combine/replace the 14B results; 14B and 32B are reported separately. Analysis follows the frozen specification above.')
    else:
        plan=dict(status='FROZEN_BEFORE_TRIAL_MODEL_CALLS',**common,
                  run_order='12 trial units in the listed order: S0a P0, S2h P1, S2h P2, S4h P1, each x C1_task_019/020/022, rep1, each unit once',
                  units=dict(trial=12,total=12),
                  analysis=dict(report=['per-response elapsed time','maximum response time','official agent timeouts and re-requests (agent-level transport retries, SDK-level HTTP retries, empty-response re-requests)','mean time per unit'],
                                rule='if any timeout or re-request occurs, the main plan is not frozen; stop and report'),
                  derived_from=dict(tasks=str(TRIAL_SRC),tasks_sha256=sha(TRIAL_SRC)),
                  interpretation='Timing trial of qwen2.5:32b on already-used development tasks; not a performance comparison; never combined with any result.')
    save(OUT/'EXPERIMENT_PLAN.json',plan);(OUT/'EXPERIMENT_PLAN.sha256').write_text(sha(OUT/'EXPERIMENT_PLAN.json')+'\n');print('FROZEN',kind,len(order),sha(OUT/'EXPERIMENT_PLAN.json'))
if __name__=='__main__':
    import sys;assert len(sys.argv)==2 and sys.argv[1] in ('main','trial');main(sys.argv[1])
