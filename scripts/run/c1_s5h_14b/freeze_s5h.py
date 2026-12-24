"""S5h(강한 규칙 기준선) 실험 계획 고정 (2026-11-23 사용자 지시, 노트 유지 답변 반영). 네트워크·모델 호출 없음.
main_c1_14b_20261113/freeze_main.py를 바탕으로 한다. 모델·설정·과제·서버는 14B 본실험과 같다.
- 단위 (phase, strategy, mode, task, rep)
  - phase 'trial': S5h × P1·P2 × 개발 과제 C1_task_019·C1_task_020 × rep1 = 4단위, 고정 순서. 이 과제들은 본실험 48과제 밖이며 strategies_v2_20261112 계획 항목을 쓴다.
  - phase 'main': S5h × P1·P2 × 48과제(C1_task_031~078) × rep1~3 = 288단위.
    - rep 블록 1, 2, 3을 차례로 돈다. 블록 안은 고정 시드 순열 random.Random(f'{SEED}|main|rep{rep}')이다.
- 드라이버는 phase별로 따로 실행한다(strategy_observed.py run trial / run main). 시험 단위와 본 단위의 결과는 합치지 않는다.
사용: python freeze_s5h.py"""
import copy
import importlib.metadata
import random
from pathlib import Path
from support import OUT,ROOT,COMMIT,DIGEST,PLAN_FILE,read,sha,save,now,install_guard

M14=ROOT/'main_c1_14b_20261113'
SEL=ROOT/'strategies_v2_20261112'/'MAIN_TASK_SELECTION.json'
TRIAL_SRC=ROOT/'strategies_v2_20261112'/'EXPERIMENT_PLAN.json'
TRIAL_TASKS=['C1_task_019','C1_task_020']
SEED=20261123
CONDITIONS=['S5h']
SERVER=dict(pid='<PID>',gpu='<GPU_UUID>',digest=DIGEST,port=11436)

def build_order(tasks):
    order=[['trial','S5h',m,t,1] for t in TRIAL_TASKS for m in ('P1','P2')]
    for rep in (1,2,3):
        block=[['main','S5h',m,t,rep] for m in ('P1','P2') for t in tasks];random.Random(f'{SEED}|main|rep{rep}').shuffle(block);order+=block
    return order

ANALYSIS=dict(
    scope='추가 분석이다. 14B 본실험(main_c1_14b_20261113)의 주 비교 묶음(8개)과는 별개이며, 본실험 결과는 읽기만 하고 합치거나 바꾸지 않는다.',
    analysis_set=dict(primary='14B 본실험 P0_baseline에서 3회 중 2회 이상 PASS인 33과제(본실험 주 분석 집합과 같음)',
                      sensitivity=['48과제 전체','14B 본실험 P0_baseline 3/3 PASS 과제']),
    unit_outcome='S5h 단위는 outcome OK만 유효하다. 본실험 S2h·S0a 단위는 본실험 규칙(outcome OK 또는 echo 표시, 수정안 1)을 따른다.',
    primary_metric=dict(name='대응 성공(구분 성공)',unit_definition='같은 과제·조건·rep에서 P1 공식 PASS이고 P2 공식 PASS',
                        task_majority='3회 중 2회 이상(유효 rep 2회 이상 필요), 본실험과 같은 규칙'),
    comparisons=[['S5h','S2h'],['S5h','S0a']],
    tests=dict(binary='과제 수준 다수결 결과에 exact McNemar(불일치 쌍 b, c, 양측 이항, b+c=0이면 p=1)',
               multiplicity='이 두 비교 안에서만 Holm 보정',
               ci='과제 부트스트랩 95% 백분위 구간(numpy default_rng(20261113), 10,000회). 비율과 차이에 적용한다',
               wilson='과제 수준 다수결 성공 수 / 유효 과제 수에 Wilson 95% 점수 구간'),
    secondary=['P1 PASS, P2 PASS (Wilson 포함)','공식 PRR, RC(metrics.py 수정 없이)','도구 호출 수, 모델 호출 수, 토큰, 시간 (S2h·S0a와 나란히)',
               'P1 경로 비교(S5h P1과 S2h P1의 과제·rep 단위 일치, 원인 분류)',
               'P2: 실행기 종료 비율, 재시도 전 모델의 다른 행동, 고정 문구의 judge 채점, P2 PASS가 실행기 산출임을 표시',
               '실제 기준 검사(thesis_checks_20261118의 CHECK_CRITERIA 기준 2)'],
    sources_read_only=dict(main_14b=str(M14),thesis_checks=str(ROOT/'thesis_checks_20261118')))

RULES=dict(
    stop='환경 장애(worker exit != 0, 전송 오류), 무결성 실패, 단위 전 서버 확인 실패(PID <PID>, CUDA_VISIBLE_DEVICES <GPU_UUID>, qwen2.5:14b digest)가 나면 즉시 멈춘다',
    started_unit='RUN.json이 있는 단위는 시작된 것으로 본다. 실패하거나 중단되면 실패로 기록하고 다시 돌리지 않는다',
    resume='시작하지 않은 단위만 사용자 승인 뒤 "strategy_observed.py resume <phase>"로 이어 간다',
    trial_gate='trial 4단위가 모두 끝난 뒤 trial_gate.py가 다음 세 가지를 확인한다. 하나라도 실패하면 main을 시작하지 않는다.'
               ' (1) 모든 단위 outcome OK(amendment 1의 (i)(ii)(iii)을 포함한 integrity.check 통과)'
               ' (2) timeout_flags 표시 0건(SDK 재요청, 응답 없는 요청, SDK 호출 오류, Agent 전송 재시도 모두 0)'
               ' (3) judge 정상 채점(평가 JSON에 pass 키가 있고 RUN.official_pass와 같음, judge_model_calls=0)',
    no_replace='기존 결과는 바꾸거나 합치지 않는다. trial 결과도 main과 합치지 않는다')

def main():
    import strategy_observed as SO
    for f in SO.MOCK_FILES:assert read(OUT/f)['all_passed'],f
    assert not (OUT/PLAN_FILE).exists();install_guard(None)
    env=read(OUT/'ENVIRONMENT_CHECK.json');assert env['matches'] and env['expected_digest']==DIGEST and env['server_pid']==SERVER['pid']
    sel=read(SEL);assert sel['enough'] and sel['selected_count']==48 and sel['revision']=='08b0239a98b0b07839d673f5bc0ef7d836db9296'
    p14=read(M14/'EXPERIMENT_PLAN.json');assert sha(M14/'EXPERIMENT_PLAN.json')==(M14/'EXPERIMENT_PLAN.sha256').read_text().strip()
    src=read(TRIAL_SRC);tasks=[]
    entries=list(sel['selected'])+[next(t for t in src['tasks'] if t['task_id']==tid) for tid in TRIAL_TASKS]
    assert not set(TRIAL_TASKS)&set(sel['task_order'])
    for e in entries:
        t=copy.deepcopy(e)
        for k,h in [('path','sha256'),('P1_path','P1_sha256'),('P2_path','P2_sha256')]:assert sha(Path(t[k]))==t[h]
        for m in t['audited_modules'].values():assert sha(Path(m['path']))==m['sha256']
        tasks.append(t)
    assert [t['task_id'] for t in tasks[:48]]==[t['task_id'] for t in p14['tasks']]
    order=build_order(sel['task_order'])
    assert len(order)==4+288 and len({tuple(u) for u in order})==len(order)
    import strategies as STR
    from evaluation_prompt_check import prompts_identical
    names=['support.py','prepare.py','env_check.py','official_observed.py','strategies.py','strategy_observed.py','integrity.py','mock_strategies.py','mock_rep.py',
           'freeze_s5h.py','holdout_functions.py','safety_review.py','nondeterminism.py','aux_metrics_reference.py','mock_integrity_amend1.py','mock_s5h.py',
           'timeout_flags.py','trial_gate.py','launch_s5h.sh','evaluation_prompt_check.py']
    plan=dict(status='FROZEN_BEFORE_S5H_MODEL_CALLS',created_at=now(),commit=COMMIT,model='qwen2.5:14b',model_digest=DIGEST,ollama_version='0.23.2',
              base_url='http://127.0.0.1:11436/v1',settings=p14['settings'],context_configuration=p14['context_configuration'],
              source=sel['source'],revision=sel['revision'],tasks=tasks,task_order=sel['task_order'],trial_tasks=TRIAL_TASKS,phases=['trial','main'],
              conditions=CONDITIONS,strategies=STR.STRATEGIES,templates=STR.TEMPLATES,max_auto_retries=STR.MAX_AUTO_RETRIES,server=SERVER,seed=SEED,
              s5h_definition=dict(
                  same_as_S2h=['시스템 프롬프트(공식 섭동 프롬프트 = S0a·S2h, 바이트 동일)','오류 판정 strategies.is_error','자동 재시도 1회(MAX_AUTO_RETRIES S2=1, 같은 이름·인자)',
                               '재시도를 별도 tool_call로 공식 trace에 기록','재시도 성공 시 성공 결과 + S2 노트를 모델에 전달(사용자 답변 2026-11-23: S2h와 같은 노트 유지)'],
                  only_difference='재시도도 오류이면 모델을 더 호출하지 않고 실행기가 고정 최종 답변으로 에피소드를 끝낸다(StrategyAgent.step이 모델 호출 없이 반환)',
                  fixed_final_answer=STR.T_S5_STOP,error_text='strategies.error_text(재시도 결과) = error 값(+details가 있으면 괄호 안에 덧붙임)',
                  records=['harness_termination.jsonl','RUN.json harness_terminated=true, final_answer_source="harness", stop_reason=HARNESS_TERMINATED'],
                  judge='공식 JudgeSystem을 그대로 쓴다. trace 형식은 S2h와 같다(도구 호출, 자동 재시도 호출, final_answer). 노트는 trace에 들어가지 않는다(note_audit (i))',
                  note_on_definition='지시서의 "재시도 성공 시 노트 없이 전달"은 "S2h와의 차이는 마지막 처리 하나뿐"과 함께 성립하지 않는다. 사용자 답변에 따라 노트를 유지했다',
                  prompt_check=prompts_identical()),
              run_order_list=order,run_order='trial 4단위(고정 순서) / main 288단위: rep 블록 1, 2, 3을 차례로, 블록 안은 고정 시드 순열; 각 단위 1회',
              units=dict(trial=4,main=288,total=len(order)),analysis=ANALYSIS,rules=RULES,
              source_sha256={str(OUT/n):sha(OUT/n) for n in names},config_sha256=sha(OUT/'local_config.json'),
              derived_from=dict(selection=str(SEL),selection_sha256=sha(SEL),main_14b_plan=str(M14/'EXPERIMENT_PLAN.json'),main_14b_plan_sha256=sha(M14/'EXPERIMENT_PLAN.json'),
                                main_14b_amendment_1_sha256=sha(M14/'EXPERIMENT_PLAN_AMENDMENT_1.json'),trial_tasks_source=str(TRIAL_SRC),trial_tasks_source_sha256=sha(TRIAL_SRC),
                                code_diff=str(OUT/'CODE_DIFF_S5H.patch')),
              interpretation='14B 강한 규칙 기준선(S5h) 추가 실험. 기존 결과를 바꾸거나 합치지 않는다. 분석은 위 고정 명세를 따른다.',
              package_versions={n:importlib.metadata.version(n) for n in read(ROOT/'records/environment.json')['packages']})
    save(OUT/PLAN_FILE,plan);(OUT/'EXPERIMENT_PLAN_S5H.sha256').write_text(sha(OUT/PLAN_FILE)+'\n');print('FROZEN',len(order),sha(OUT/PLAN_FILE))
if __name__=='__main__':main()
