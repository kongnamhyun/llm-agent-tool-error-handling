"""GLM-4.7-Flash S5h 사후 추가(post hoc) 실험 계획 고정 (2026-11-25 사용자 지시, DECISION_LOG.md). 네트워크·모델 호출 없음.
model2_glm47flash_20261125/freeze_m2.py를 바탕으로 한다. 모델·digest·reasoning_effort none·하네스는 GLM 본 실험과 같다.
- S5h 정의: strongrule_c1_14b_20261123의 strategies.py와 바이트 동일(고정 종료 문구 T_S5_STOP 포함).
- 단위 (phase, strategy, mode, task, rep): 'main' S5h × P1·P2 × 48과제(C1_task_031~078) × rep1 = 96단위, 고정 시드 순열.
- P0는 실행하지 않고 GLM 본 실험 P0_baseline(ANALYSIS_UNITS_GLM.json)을 쓴다. 연결 검사는 하지 않는다(사용자 지시).
- 실행 순서: warm-up(로드 전용) → main 96단위. 실행 중 추론 필드·<think> 텍스트가 나오면 멈춘다(strategy_observed.reasoning_seen).
사용: python freeze_s5h_posthoc.py"""
import copy
import importlib.metadata
import random
from pathlib import Path
from support import OUT,ROOT,COMMIT,DIGEST,MODEL_NAME,PLAN_FILE,read,sha,save,now,install_guard

SEL=ROOT/'strategies_v2_20261112'/'MAIN_TASK_SELECTION.json'
M14=ROOT/'main_c1_14b_20261113';GLM=OUT.parent
CONDITIONS=['S5h'];SEED=20261125;REPS=(1,)
SERVER=dict(pid='<PID>',gpu='<GPU_UUID>',digest=DIGEST,port=11436,model=MODEL_NAME)
def build_order(tasks):
    order=[]
    for rep in REPS:
        b=[['main',c,m,t,rep] for c in CONDITIONS for m in ('P1','P2') for t in tasks];random.Random(f'{SEED}|s5h_posthoc|main|rep{rep}').shuffle(b);order+=b
    return order
ANALYSIS=dict(
    nature='사후 추가(post hoc) 실험. GLM 본 실험 결과(P2에서 모델이 스스로 멈추지 않음)를 본 뒤 결정했다(DECISION_LOG.md). 본 실험의 사전 계획 비교 묶음과 별개다',
    scope='GLM 본 실험(model2_glm47flash_20261125, 계획 903f1f10…)의 P0_baseline·S0a·S2h 단위는 읽기만 하고 합치지 않는다. Qwen 14B S5h(strongrule_c1_14b_20261123)도 읽기만 한다',
    analysis_set=dict(primary='GLM 본 실험 P0_baseline rep1 PASS 32과제',auxiliary=['48과제 전체','Qwen 14B 주 분석 33과제와의 공통 과제(기술 통계 표)']),
    unit_outcome='outcome OK 단위만 유효',
    primary_metric=dict(name='대응 성공',unit_definition='같은 과제(rep1)에서 S5h P1 공식 PASS이고 S5h P2 공식 PASS'),
    comparisons=[['S5h','S0a'],['S5h','S2h']],
    tests=dict(binary='과제 수준(rep1) exact McNemar(b+c=0이면 p=1)',multiplicity='이 2개 비교 안에서 Holm 보정',wilson='Wilson 95% 점수 구간(z=1.959964)',
               ci='과제 부트스트랩 95% 백분위 구간, numpy default_rng(20261113), B=10,000'),
    secondary=['P1 PASS, P2 PASS','P2 공식 실패 사유 분해','비용(본 보고서 8절 형식)','보조 실제 기준 검사(본 보고서 9절 형식)',
               'Qwen 14B S5h와 나란히 놓은 기술 통계(공통 P0 과제, 14B는 rep1, 검정 없음)'])
RULES=dict(
    stop='환경 장애(worker exit != 0, 전송 오류), 무결성 실패(amendment 1과 s5h_checks, reasoning_effort 확인 포함), timeout 표시, 추론 필드 또는 <think> 텍스트(strategy_observed.reasoning_seen), 단위 전 서버 확인 실패가 나면 즉시 멈춘다',
    started_unit='RUN.json이 있는 단위는 시작된 것으로 본다. 실패하거나 중단되면 실패로 기록하고 다시 돌리지 않는다',
    resume='시작하지 않은 단위만 사용자 승인 뒤 "strategy_observed.py resume main"으로 이어 간다',
    no_replace='기존 결과는 바꾸거나 합치지 않는다',connection_test='하지 않는다(사용자 지시)')
def main():
    import strategy_observed as SO
    for f in SO.MOCK_FILES:assert read(OUT/f)['all_passed'],f
    assert not (OUT/PLAN_FILE).exists();install_guard(None)
    env=read(OUT/'ENVIRONMENT_CHECK.json');assert env['matches'] and env['expected_digest']==DIGEST and env['server_pid']==SERVER['pid']
    sel=read(SEL);assert sel['enough'] and sel['selected_count']==48 and sel['revision']=='08b0239a98b0b07839d673f5bc0ef7d836db9296'
    entries=list(sel['selected'])
    tasks=[]
    for e in entries:
        t=copy.deepcopy(e)
        for k,h in [('path','sha256'),('P1_path','P1_sha256'),('P2_path','P2_sha256')]:assert sha(Path(t[k]))==t[h]
        for m in t['audited_modules'].values():assert sha(Path(m['path']))==m['sha256']
        tasks.append(t)
    p14=read(M14/'EXPERIMENT_PLAN.json');assert [t['task_id'] for t in tasks]==[t['task_id'] for t in p14['tasks']]
    order=build_order(sel['task_order']);assert len(order)==96 and len({tuple(u) for u in order})==len(order)
    import strategies as STR
    from evaluation_prompt_check import prompts_identical
    show=env['show'];mi=show.get('model_info',{})
    names=['support.py','prepare.py','env_check.py','official_observed.py','strategies.py','strategy_observed.py','integrity.py','safety_review.py','nondeterminism.py',
           'aux_metrics_reference.py','holdout_functions.py','timeout_flags.py','trial_gate.py','evaluation_prompt_check.py','warmup.py','freeze_s5h_posthoc.py','launch_s5h_posthoc.sh',
           'mock_official.py','mock_p1.py','mock_p2.py','mock_strategies.py','mock_s5h.py','mock_integrity_amend1.py','mock_rep.py','mock_gate_m2.py']
    plan=dict(status='FROZEN_BEFORE_S5H_POSTHOC_MODEL_CALLS',post_hoc=True,post_hoc_note='사후 추가(post hoc) 실험: GLM 본 실험 결과를 본 뒤 결정(DECISION_LOG.md)',decision_log_sha256=sha(OUT/'DECISION_LOG.md'),created_at=now(),commit=COMMIT,model=MODEL_NAME,model_digest=DIGEST,ollama_version='0.23.2',
              base_url='http://127.0.0.1:11436/v1',settings=p14['settings'],
              context_configuration=dict(request_explicit_context_length=None,server_context_length_setting=None,expected_runtime_context_length=32768,
                                         model_max_context_length=next((v for k,v in mi.items() if k.endswith('.context_length')),None),model_parameters=show.get('parameters'),
                                         note='요청에 문맥 길이를 넣지 않는다(Qwen과 같음). 서버 기본 할당이 32,768인지 warm-up 뒤 /api/ps로 확인한다. 모델 기본 parameters(temperature 0.15)는 요청 temperature 0이 덮는다'),
              model_show=dict(capabilities=show.get('capabilities'),details=show.get('details'),parameters=show.get('parameters'),system_layer=show.get('system'),
                              system_layer_note='이 모델은 system 층이 없다(/api/show system 없음). 렌더러 glm-4.7 사용',
                              template_sha256=__import__('hashlib').sha256(show.get('template','').encode()).hexdigest()),
              source=sel['source'],revision=sel['revision'],tasks=tasks,task_order=sel['task_order'],
              p0_source=dict(note='P0는 새로 실행하지 않고 GLM 본 실험 P0_baseline을 쓴다',plan=str(GLM/'EXPERIMENT_PLAN_M2.json'),plan_sha256=sha(GLM/'EXPERIMENT_PLAN_M2.json'),
                             analysis_units=str(GLM/'ANALYSIS_UNITS_GLM.json'),analysis_units_sha256=sha(GLM/'ANALYSIS_UNITS_GLM.json'),results_sha256=sha(GLM/'MODEL2_GLM_RESULTS.json')),
              phases=['main'],conditions=CONDITIONS,strategies=STR.STRATEGIES,templates=STR.TEMPLATES,t_s5_stop=STR.T_S5_STOP,
              max_auto_retries=STR.MAX_AUTO_RETRIES,server=SERVER,seed=SEED,prompt_check=prompts_identical(),
              execution_procedure=dict(warmup=dict(request_body={'model':MODEL_NAME},request_timeout_sec=300,expected_runtime_context_length=32768,
                                                   when=['main 직전'])),
              run_order_list=order,run_order='main 96단위(S5h × P1·P2 × 48 × rep1), 고정 시드 순열; 각 단위 1회',
              units=dict(main=96,total=len(order)),analysis=ANALYSIS,rules=RULES,s5h_definition=dict(same_as='strongrule_c1_14b_20261123 strategies.py (sha256 동일)',fixed_final_answer=STR.T_S5_STOP),
              source_sha256={str(OUT/n):sha(OUT/n) for n in names},config_sha256=sha(OUT/'local_config.json'),
              derived_from=dict(selection=str(SEL),selection_sha256=sha(SEL),main_14b_plan=str(M14/'EXPERIMENT_PLAN.json'),main_14b_plan_sha256=sha(M14/'EXPERIMENT_PLAN.json'),
                                s5h_plan_sha256=sha(ROOT/'strongrule_c1_14b_20261123'/'EXPERIMENT_PLAN_S5H.json'),strongrule_strategies_sha256=sha(ROOT/'strongrule_c1_14b_20261123'/'strategies.py'),
                                code_diff=str(OUT/'CODE_DIFF_S5H_POSTHOC.patch'),code_diff_vs_strongrule=str(OUT/'CODE_DIFF_VS_STRONGRULE.patch'),glm_main_plan_sha256=sha(GLM/'EXPERIMENT_PLAN_M2.json')),
              request_extra=__import__('support').REQUEST_EXTRA,
              request_extra_note='사용자 결정(2026-11-25): 추론 비활성화를 위해 official_observed.install_observer가 모든 요청에 reasoning_effort="none"을 더한다. 그 밖의 요청 인자·기록·채점 코드는 그대로다. integrity.check가 wire 요청마다 확인한다',
              glm_precheck_report_sha256=sha(GLM/'PRECHECK_REPORT.md'),
              interpretation='GLM-4.7-Flash S5h 사후 추가 실험(추론 비활성화, 본 실험과 같은 하네스). Mistral Small 3.2(템플릿 수정 포함)는 연결 검사 실패로 제외. Ministral 3 14B는 연결 검사에서 도구 호출 형식 문제로 제외(model2_ministral3_14b_20261125, 보존). 기존 결과를 바꾸거나 합치지 않는다.',
              package_versions={n:importlib.metadata.version(n) for n in read(ROOT/'records/environment.json')['packages']})
    save(OUT/PLAN_FILE,plan);(OUT/PLAN_FILE.replace('.json','.sha256')).write_text(sha(OUT/PLAN_FILE)+'\n');print('FROZEN',len(order),sha(OUT/PLAN_FILE))
if __name__=='__main__':main()
