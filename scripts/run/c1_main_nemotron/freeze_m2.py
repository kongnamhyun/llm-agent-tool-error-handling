"""Nemotron 3 Nano 30B(nemotron-3-nano:30b-a3b-q4_K_M) C1 실험 계획 고정 (2026-11-26 사용자 지시). 네트워크·모델 호출 없음.
model2_glm47flash_20261125/freeze_m2.py를 바탕으로 한다. 하네스·설정은 GLM 본 실험과 같다(요청에 reasoning_effort none, 실행 중 추론 정지 규칙 포함).
- 단위 (phase, strategy, mode, task, rep). 경로에 phase가 들어간다.
  - 'trial'(연결 검사): S0a·S2h × P0·P1·P2 × C1_task_019·020 × rep1 = 12단위, 고정 순서. 기준 1~9는 GLM과 같다.
  - 'P0_baseline': S0a × P0 × 48과제 × rep1 = 48단위
  - 'main': S0a·S2h·S4h·S5h × P1·P2 × 48과제 × rep1 = 384단위(S5h를 처음부터 포함, strongrule_c1_14b_20261123 strategies.py와 바이트 동일)
- 실행 순서: warm-up → trial → trial_gate(기준 1~9, warm-up 문맥, 24시간 이내) → warm-up → P0_baseline → main
사용: python freeze_m2.py"""
import copy
import importlib.metadata
import random
from pathlib import Path
from support import OUT,ROOT,COMMIT,DIGEST,MODEL_NAME,PLAN_FILE,read,sha,save,now,install_guard

SEL=ROOT/'strategies_v2_20261112'/'MAIN_TASK_SELECTION.json'
TRIAL_SRC=ROOT/'strategies_v2_20261112'/'EXPERIMENT_PLAN.json'
M14=ROOT/'main_c1_14b_20261113'
TRIAL_TASKS=['C1_task_019','C1_task_020'];TRIAL_ARMS=[(s,m) for s in ('S0a','S2h') for m in ('P0','P1','P2')]
CONDITIONS=['S0a','S2h','S4h','S5h'];SEED=20261126;REPS=(1,)   # 사용자 지시(2026-11-26): S5h를 처음부터 포함
SERVER=dict(pid='<PID>',gpu='<GPU_UUID>',digest=DIGEST,port=11436,model=MODEL_NAME)
def build_order(tasks):
    order=[['trial',s,m,t,1] for t in TRIAL_TASKS for s,m in TRIAL_ARMS]
    for rep in REPS:
        b=[['P0_baseline','S0a','P0',t,rep] for t in tasks];random.Random(f'{SEED}|P0_baseline|rep{rep}').shuffle(b);order+=b
    for rep in REPS:
        b=[['main',c,m,t,rep] for c in CONDITIONS for m in ('P1','P2') for t in tasks];random.Random(f'{SEED}|main|rep{rep}').shuffle(b);order+=b
    return order
TRIAL_GATE=dict(
    criteria=['1 응답의 tool_calls가 구조화된 필드로 반환되고, content 안에 도구 호출 문자열([TOOL_CALLS], [ARGS], <tool_call>, name과 arguments/parameters 키를 가진 JSON 객체)이 없다',
              '2 모든 tool_calls의 arguments가 JSON으로 파싱된다',
              '3 응답 message와 wire 응답 본문에 추론 필드(reasoning, reasoning_content, thinking, thoughts 키)가 없다',
              '4 공식 채점 정상(평가 JSON의 bool pass = RUN.official_pass, judge_model_calls=0, final_answer 1개, FAIL이면 failure_reason)과 원문 기록(wire 요청·응답 본문 sha256 일치)',
              '5 integrity.check 통과(amendment 1 note_audit (i)(ii)(iii)과 s5h_checks 포함), outcome OK',
              '6 timeout_flags 표시 0건(SDK 재요청, 응답 없는 요청, SDK 호출 오류, Agent 전송 재시도)',
              '7 시험 12단위 중 stop_reason EMPTY_RESPONSE_RETRY_EXHAUSTED가 1단위 이하',
              '8 시험 P0 4단위 중 공식 PASS가 1단위 이상',
              '9 도구 결과가 들어간 뒤의 요청에도 도구 목록이 프롬프트에 포함됨: 응답이 2개 이상인 모든 시험 단위에서 둘째 이후 모든 요청의 input_tokens가 첫 요청의 input_tokens 이상'],
    warmup='warm-up 뒤 /api/ps의 context_length가 32,768이고 digest가 계획값과 같다(warmup.py가 확인, 아니면 시작하지 않는다)',
    estimate='소요 시간 = Σ(phase별 단위 수 × trial 실측 평균 단위 시간). P0_baseline(48단위)은 trial P0 단위(S0a·S2h) 평균, main(384단위)은 trial P1·P2 단위 평균을 쓴다. 24시간을 넘으면 P0_baseline·main을 시작하지 않는다',
    fail='하나라도 실패하면 P0_baseline·main을 시작하지 않고 멈추고 보고한다(다른 모델로 넘어가지 않음, 사용자 지시 2026-11-26)')
ANALYSIS=dict(
    scope='다른 계열 모델(NVIDIA Nemotron 3 Nano) 추가 실험. GLM 결과(model2_glm47flash_20261125)도 읽기만 한다. Qwen 결과(main_c1_14b_20261113, strongrule_c1_14b_20261123)는 읽기만 하고 합치지 않는다. 모델 간 순위 비교는 하지 않는다(같은 표에 나란히 두기만 한다)',
    analysis_set=dict(primary='이 모델의 P0_baseline rep1 PASS 과제(32B 확인 실험과 같은 규칙)',auxiliary=['Qwen 14B 주 분석 33과제와의 공통 과제','Qwen 32B 주 분석 40과제와의 공통 과제','GLM 주 분석 32과제와의 공통 과제','48과제 전체']),
    unit_outcome='outcome OK 단위만 유효(Qwen 본실험의 echo 표시 규칙은 note_audit 결과로 함께 보고)',
    primary_metric=dict(name='대응 성공',unit_definition='같은 과제·조건(rep1)에서 P1 공식 PASS이고 P2 공식 PASS',missing='P1·P2 단위가 둘 다 유효하지 않으면 그 조건에서 그 과제는 결측'),
    comparisons=[['S2h','S0a'],['S4h','S0a'],['S5h','S0a'],['S5h','S2h']],
    tests=dict(binary='과제 수준(rep1) 대응 성공에 exact McNemar(b+c=0이면 p=1)',multiplicity='사전 지정 비교 4개 안에서 Holm 보정. P1·P2별 검정은 보조 분석(지표 안 Holm)으로 구분',
               ci='과제 부트스트랩 95% 백분위 구간, numpy default_rng(20261113), B=10,000(PRR/RC는 2,000)',wilson='Wilson 95% 점수 구간(z=1.959964)'),
    p2_termination='P2 PASS 단위마다 종료 주체를 기록한다: 하네스 고정 문구(RUN.final_answer_source=harness) / 모델 스스로(model)',
    secondary=['P1 PASS, P2 PASS','P2 공식 실패 사유','P2 PASS 종료 주체 표','Qwen 14B·32B·GLM과 나란히 놓은 기술 통계(공통 P0 과제, 검정 없음)','공식 TSR/PRR/RC','실패 위치 분해(thesis_checks_2_20261124 CHECK_CRITERIA_2 C절 기준)',
               '비용: 실행당 평균(thesis_tables_20261124 TABLE_CRITERIA 1절), 모드별 PASS 1건당','보조 실제 기준 검사(thesis_checks_20261118 CHECK_CRITERIA 기준 2, C1 포함)'],
    scripts='기존 분석 스크립트(analysis_stats·analysis_s5h·thesis_checks·thesis_checks_2·thesis_tables)의 함수를 그대로 쓴다')
RULES=dict(
    stop='환경 장애(worker exit != 0, 전송 오류), 무결성 실패, timeout 표시, 단위 전 서버 확인 실패(PID <PID>, CUDA_VISIBLE_DEVICES <GPU_UUID>, 모델 digest)가 나면 즉시 멈춘다',
    started_unit='RUN.json이 있는 단위는 시작된 것으로 본다. 실패하거나 중단되면 실패로 기록하고 다시 돌리지 않는다',
    resume='시작하지 않은 단위만 사용자 승인 뒤 "strategy_observed.py resume <phase>"로 이어 간다',
    no_replace='기존 결과는 바꾸거나 합치지 않는다. trial 결과는 P0_baseline·main과 합치지 않는다',trial_gate=TRIAL_GATE)
def main():
    import strategy_observed as SO
    for f in SO.MOCK_FILES:assert read(OUT/f)['all_passed'],f
    assert not (OUT/PLAN_FILE).exists();install_guard(None)
    env=read(OUT/'ENVIRONMENT_CHECK.json');assert env['matches'] and env['expected_digest']==DIGEST and env['server_pid']==SERVER['pid']
    sel=read(SEL);assert sel['enough'] and sel['selected_count']==48 and sel['revision']=='08b0239a98b0b07839d673f5bc0ef7d836db9296'
    src=read(TRIAL_SRC);entries=list(sel['selected'])+[next(t for t in src['tasks'] if t['task_id']==tid) for tid in TRIAL_TASKS]
    assert not set(TRIAL_TASKS)&set(sel['task_order'])
    tasks=[]
    for e in entries:
        t=copy.deepcopy(e)
        for k,h in [('path','sha256'),('P1_path','P1_sha256'),('P2_path','P2_sha256')]:assert sha(Path(t[k]))==t[h]
        for m in t['audited_modules'].values():assert sha(Path(m['path']))==m['sha256']
        tasks.append(t)
    p14=read(M14/'EXPERIMENT_PLAN.json');assert [t['task_id'] for t in tasks[:48]]==[t['task_id'] for t in p14['tasks']]
    order=build_order(sel['task_order']);assert len(order)==12+48+384 and len({tuple(u) for u in order})==len(order)
    import strategies as STR
    from evaluation_prompt_check import prompts_identical
    show=env['show'];mi=show.get('model_info',{})
    names=['support.py','prepare.py','env_check.py','official_observed.py','strategies.py','strategy_observed.py','integrity.py','safety_review.py','nondeterminism.py',
           'aux_metrics_reference.py','holdout_functions.py','timeout_flags.py','trial_gate.py','evaluation_prompt_check.py','warmup.py','freeze_m2.py','launch_m2.sh',
           'mock_official.py','mock_p1.py','mock_p2.py','mock_strategies.py','mock_s5h.py','mock_integrity_amend1.py','mock_rep.py','mock_gate_m2.py']
    plan=dict(status='FROZEN_BEFORE_M2_MODEL_CALLS',created_at=now(),commit=COMMIT,model=MODEL_NAME,model_digest=DIGEST,ollama_version='0.23.2',
              base_url='http://127.0.0.1:11436/v1',settings=p14['settings'],
              context_configuration=dict(request_explicit_context_length=None,server_context_length_setting=None,expected_runtime_context_length=32768,
                                         model_max_context_length=next((v for k,v in mi.items() if k.endswith('.context_length')),None),model_parameters=show.get('parameters'),
                                         note='요청에 문맥 길이를 넣지 않는다(Qwen과 같음). 서버 기본 할당이 32,768인지 warm-up 뒤 /api/ps로 확인한다. 모델 기본 parameters(temperature 0.15)는 요청 temperature 0이 덮는다'),
              model_show=dict(capabilities=show.get('capabilities'),details=show.get('details'),parameters=show.get('parameters'),system_layer=show.get('system'),
                              system_layer_note='이 모델은 system 층이 없다(/api/show system 없음). 렌더러 nemotron-3-nano 사용',
                              template_sha256=__import__('hashlib').sha256(show.get('template','').encode()).hexdigest()),
              source=sel['source'],revision=sel['revision'],tasks=tasks,task_order=sel['task_order'],trial_tasks=TRIAL_TASKS,trial_arms=TRIAL_ARMS,
              phases=['trial','P0_baseline','main'],conditions=CONDITIONS,strategies=STR.STRATEGIES,templates=STR.TEMPLATES,t_s5_stop=STR.T_S5_STOP,
              max_auto_retries=STR.MAX_AUTO_RETRIES,server=SERVER,seed=SEED,prompt_check=prompts_identical(),
              execution_procedure=dict(warmup=dict(request_body={'model':MODEL_NAME},request_timeout_sec=300,expected_runtime_context_length=32768,
                                                   when=['trial 직전','P0_baseline 직전'])),
              run_order_list=order,run_order='trial 12단위(고정 순서) / P0_baseline 48단위 / main 384단위: rep1만, phase 안은 고정 시드 순열; 각 단위 1회',
              units=dict(trial=12,P0_baseline=48,main=384,total=len(order)),analysis=ANALYSIS,rules=RULES,s5h_definition=dict(same_file_as='strongrule_c1_14b_20261123/strategies.py',strategies_sha256=sha(OUT/'strategies.py'),strongrule_sha256=sha(ROOT/'strongrule_c1_14b_20261123'/'strategies.py'),fixed_final_answer=STR.T_S5_STOP),
              source_sha256={str(OUT/n):sha(OUT/n) for n in names},config_sha256=sha(OUT/'local_config.json'),
              derived_from=dict(selection=str(SEL),selection_sha256=sha(SEL),main_14b_plan=str(M14/'EXPERIMENT_PLAN.json'),main_14b_plan_sha256=sha(M14/'EXPERIMENT_PLAN.json'),
                                s5h_plan_sha256=sha(ROOT/'strongrule_c1_14b_20261123'/'EXPERIMENT_PLAN_S5H.json'),trial_tasks_source=str(TRIAL_SRC),trial_tasks_source_sha256=sha(TRIAL_SRC),
                                code_diff=str(OUT/'CODE_DIFF_M2.patch'),pull_record=str(OUT/'pull')),
              request_extra=__import__('support').REQUEST_EXTRA,
              request_extra_note='사용자 결정(2026-11-25): 추론 비활성화를 위해 official_observed.install_observer가 모든 요청에 reasoning_effort="none"을 더한다. 그 밖의 요청 인자·기록·채점 코드는 그대로다. integrity.check가 wire 요청마다 확인한다',
              precheck=dict(report=str(OUT/'PRECHECK_REPORT.md'),report_sha256=sha(OUT/'PRECHECK_REPORT.md'),registry_config=read(OUT/'precheck'/'nemotron-3-nano__30b-a3b-q4_K_M.json')['config'],
                            render_results_sha256=sha(OUT/'render_check'/'RENDER_RESULTS.json'),mock_args_harness=read(OUT/'render_check'/'MOCK_ARGS_HARNESS.json'),
                            mock_args_port_sha256=sha(OUT/'render_check'/'MOCK_ARGS_PORT.json'),ollama_source_sha256=(OUT/'precheck'/'src'/'SOURCE_SHA256.txt').read_text()),
              interpretation='다른 계열 모델 Nemotron 3 Nano 30B C1 추가 실험(추론 비활성화, S5h 포함). GLM-4.7-Flash는 별도 폴더(model2_glm47flash_20261125). Mistral Small 3.2(템플릿 수정 포함)는 연결 검사 실패로 제외. Ministral 3 14B는 연결 검사에서 도구 호출 형식 문제로 제외(model2_ministral3_14b_20261125, 보존). 기존 결과를 바꾸거나 합치지 않는다.',
              package_versions={n:importlib.metadata.version(n) for n in read(ROOT/'records/environment.json')['packages']})
    save(OUT/PLAN_FILE,plan);(OUT/PLAN_FILE.replace('.json','.sha256')).write_text(sha(OUT/PLAN_FILE)+'\n');print('FROZEN',len(order),sha(OUT/PLAN_FILE))
if __name__=='__main__':main()
