"""Qwen2.5-32B S5h 사후 추가 실험 계획 고정 (2026-12-01 사용자 승인, DECISION_LOG.md). 네트워크·모델 호출 없음.
strongrule_c1_14b_20261123/freeze_s5h.py를 바탕으로 다시 썼다. 모델·설정·과제·서버·warm-up·시간 초과 규칙은 confirm_c1_32b_20261116 계획에서 그대로 가져온다.
- 단위 (phase, strategy, mode, task, rep): phase 'main'만, S5h × P1·P2 × 48과제(C1_task_031~078) × rep1 = 96단위.
  순서는 고정 시드 순열 random.Random(f'{SEED}|main|rep1')이다. trial 단계는 없다.
사용: python freeze_s5h.py"""
import copy
import importlib.metadata
import random
from pathlib import Path
from support import OUT,ROOT,COMMIT,DIGEST,PLAN_FILE,read,sha,save,now,install_guard

C32=ROOT/'confirm_c1_32b_20261116'
SR=ROOT/'strongrule_c1_14b_20261123'
SEL=ROOT/'strategies_v2_20261112'/'MAIN_TASK_SELECTION.json'
SEED=20261201
CONDITIONS=['S5h']
SERVER=dict(pid='<PID>',gpu='<GPU_UUID>',digest=DIGEST,port=11436)

def build_order(tasks):
    block=[['main','S5h',m,t,1] for m in ('P1','P2') for t in tasks];random.Random(f'{SEED}|main|rep1').shuffle(block);return block

ANALYSIS=dict(
    scope='사후 추가 실험의 분석이다. 32B 확인 실험(confirm_c1_32b_20261116)의 S0a·S2h·P0_baseline 단위는 읽기만 하고 바꾸거나 합치지 않는다.',
    analysis_set=dict(primary='32B 확인 실험 P0_baseline rep1이 유효하고 공식 PASS인 40과제(32B 기존 주 분석 집합과 같음)',sensitivity=['48과제 전체']),
    unit_outcome='S5h 단위는 outcome OK만 유효하다. 32B S0a·S2h 단위는 기존 규칙(outcome OK 또는 echo 표시)을 따른다. 무효는 결측이며 PASS/FAIL로 세지 않는다.',
    metrics=dict(primary='대응 성공 = 같은 과제·조건·rep1에서 P1 공식 PASS이고 P2 공식 PASS',secondary=['P1 PASS','P2 PASS']),
    comparisons=[['S5h','S0a'],['S5h','S2h']],
    tests=dict(binary='과제 수준 rep1 값에 exact McNemar(불일치 쌍 b=S5h만 성공, c=대조만 성공, 양측 이항 p=0.5, b+c=0이면 p=1). 짝은 두 조건 모두 결측이 아닌 과제',
               multiplicity='이 두 비교 안에서 지표(대응 성공, P1, P2)마다 Holm 보정',wilson='성공 과제 수 / 결측 아닌 과제 수에 Wilson 95% 점수 구간(z=1.959964)',
               no_bootstrap='부트스트랩은 하지 않는다'),
    cost=dict(per_unit=['모델 요청 수(RUN.json SDK_requests, wire_requests)','입력 토큰·출력 토큰(공식 trace/관측 기록의 응답 usage 합)','시간(RUN.json elapsed_sec)',
                        '실행된 도구 호출 수(sandbox_dispatches)','자동 재시도 수(harness_auto_retries)'],
              compare='S5h와 32B 기존 S2h·S0a를 같은 40과제·모드별로 나란히 놓는다(합계, 단위 평균, 중앙값). 검정하지 않는다'),
    s5h_specific=['실행기 종료(harness_terminated) 단위 수와 그 단위의 공식 판정','종료 단위의 P2 PASS는 실행기 고정 문구로 만들어진 것임을 표시'],
    integrity=['단위마다 integrity.check(amendment 1 note_audit, s5h_checks) — 드라이버가 실행 중 검사하고 실패 시 정지',
               '실행 뒤 TIMEOUT_FLAGS.json(timeout_flags.py) 표시 단위 수',
               '실행 뒤 모든 단위 RUN.json의 model·model_digest·plan_sha256 확인',
               '실행 뒤 첫 요청 동일성: 각 S5h 단위의 첫 wire 요청 본문이 32B 확인 실험의 같은 과제·모드 S2h rep1 단위 첫 wire 요청 본문과 바이트 동일한지(같은 프롬프트·도구·설정 확인용, 보고만)'],
    later='이 결과는 재분석 3단계(reanalysis_c1_20261201의 B2·B3 표)에 추가한다. 그 기준은 그 폴더의 별도 기준 문서로 고정한다.',
    sources_read_only=dict(confirm_32b=str(C32),strongrule_14b=str(SR)))

RULES=dict(
    stop='환경 장애(worker exit != 0, 전송 오류), 무결성 실패, 단위 전 서버 확인 실패(PID <PID>, CUDA_VISIBLE_DEVICES <GPU_UUID>, qwen2.5:32b digest)가 나면 즉시 멈춘다',
    timeout='시간 초과·SDK 재요청은 32B 확인 실험 timeout_policy와 같다: 단위별로 기록·표시하고 실행은 계속한다',
    started_unit='RUN.json이 있는 단위는 시작된 것으로 본다. 실패하거나 중단되면 실패로 기록하고 다시 돌리지 않는다',
    resume='시작하지 않은 단위만 사용자 승인 뒤 warm-up(warmup.py resume) 다음 "strategy_observed.py resume main"으로 이어 간다',
    no_replace='기존 결과는 바꾸거나 합치지 않는다')

def main():
    import strategy_observed as SO
    for f in SO.MOCK_FILES:assert read(OUT/f)['all_passed'],f
    assert not (OUT/PLAN_FILE).exists();install_guard(None)
    env=read(OUT/'ENVIRONMENT_CHECK.json');assert env['matches'] and env['expected_digest']==DIGEST and env['server_pid']==SERVER['pid']
    assert sha(C32/'EXPERIMENT_PLAN.json')==(C32/'EXPERIMENT_PLAN.sha256').read_text().strip()
    assert sha(SR/'EXPERIMENT_PLAN_S5H.json')==(SR/'EXPERIMENT_PLAN_S5H.sha256').read_text().strip()
    p32=read(C32/'EXPERIMENT_PLAN.json');psr=read(SR/'EXPERIMENT_PLAN_S5H.json')
    assert p32['model']=='qwen2.5:32b' and p32['model_digest']==DIGEST and p32['server']==SERVER and p32['commit']==COMMIT
    sel=read(SEL);assert sel['enough'] and sel['selected_count']==48 and sel['revision']=='08b0239a98b0b07839d673f5bc0ef7d836db9296'
    tasks=[]
    for e in sel['selected']:
        t=copy.deepcopy(e)
        for k,h in [('path','sha256'),('P1_path','P1_sha256'),('P2_path','P2_sha256')]:assert sha(Path(t[k]))==t[h]
        for m in t['audited_modules'].values():assert sha(Path(m['path']))==m['sha256']
        tasks.append(t)
    assert [t['task_id'] for t in tasks]==[t['task_id'] for t in p32['tasks']]==sel['task_order']==p32['task_order']
    assert all(a['sha256']==b['sha256'] and a['P1_sha256']==b['P1_sha256'] and a['P2_sha256']==b['P2_sha256'] for a,b in zip(tasks,p32['tasks']))
    order=build_order(sel['task_order']);assert len(order)==96 and len({tuple(u) for u in order})==96
    import strategies as STR
    from evaluation_prompt_check import prompts_identical
    assert STR.TEMPLATES==p32['templates'] and STR.MAX_AUTO_RETRIES==p32['max_auto_retries']
    proc=copy.deepcopy(p32['execution_procedure'])
    proc['launch_command']='bash '+str(OUT/'launch_s5h_32b.sh')
    proc['resume_command']='사용자 승인 후에만: warmup.py resume → strategy_observed.py resume main'
    proc['warmup']['when']='본실행 시작 직전 1회(launch_s5h_32b.sh, warmup.py launch), 그리고 resume 직전 1회(사용자 승인 시). confirm_c1_32b_20261116과 같은 절차.'
    proc['warmup']['records']=['WARMUP_LOG.jsonl (warmup.py, 덧붙이기만)','WARMUP_GPU.log (실행 스크립트, warm-up 전후 GPU 메모리)']
    names=['support.py','prepare.py','env_check.py','official_observed.py','strategies.py','strategy_observed.py','integrity.py','mock_official.py','mock_p1.py','mock_p2.py',
           'mock_strategies.py','mock_rep.py','mock_integrity_amend1.py','mock_s5h.py','freeze_s5h.py','holdout_functions.py','safety_review.py','nondeterminism.py',
           'aux_metrics_reference.py','timeout_flags.py','evaluation_prompt_check.py','warmup.py','launch_s5h_32b.sh','DECISION_LOG.md']
    plan=dict(status='FROZEN_BEFORE_S5H_MODEL_CALLS',post_hoc=True,
              post_hoc_note='사후 추가 실험(post hoc). 32B 확인 실험과 다른 모델 결과를 본 뒤 2026-12-01 사용자가 승인했다. 32B 확인 실험의 사전 지정 분석을 대체하지 않는다.',
              decision_log_sha256=sha(OUT/'DECISION_LOG.md'),created_at=now(),commit=COMMIT,model='qwen2.5:32b',model_digest=DIGEST,ollama_version='0.23.2',
              base_url='http://127.0.0.1:11436/v1',settings=p32['settings'],context_configuration=p32['context_configuration'],
              source=sel['source'],revision=sel['revision'],tasks=tasks,task_order=sel['task_order'],p0_source='confirm_c1_32b_20261116 P0_baseline(rep1); 다시 돌리지 않음',
              phases=['main'],conditions=CONDITIONS,strategies=STR.STRATEGIES,templates=STR.TEMPLATES,t_s5_stop=STR.T_S5_STOP,max_auto_retries=STR.MAX_AUTO_RETRIES,
              server=SERVER,seed=SEED,execution_procedure=proc,timeout_policy=p32['timeout_policy'],
              s5h_definition=dict(psr['s5h_definition'],source='strongrule_c1_14b_20261123/EXPERIMENT_PLAN_S5H.json s5h_definition 그대로',prompt_check=prompts_identical()),
              run_order_list=order,run_order='main 96단위: 고정 시드 순열 random.Random("20261201|main|rep1"); 각 단위 1회',
              units=dict(main=96,total=96),analysis=ANALYSIS,rules=RULES,
              source_sha256={str(OUT/n):sha(OUT/n) for n in names},config_sha256=sha(OUT/'local_config.json'),
              derived_from=dict(selection=str(SEL),selection_sha256=sha(SEL),confirm_32b_plan=str(C32/'EXPERIMENT_PLAN.json'),confirm_32b_plan_sha256=sha(C32/'EXPERIMENT_PLAN.json'),
                                strongrule_plan=str(SR/'EXPERIMENT_PLAN_S5H.json'),strongrule_plan_sha256=sha(SR/'EXPERIMENT_PLAN_S5H.json'),
                                code_copied_from=str(SR),code_diff=str(OUT/'CODE_DIFF_S5H_32B.patch'),code_diff_sha256=sha(OUT/'CODE_DIFF_S5H_32B.patch')),
              interpretation='Qwen2.5-32B S5h 사후 추가 실험. 기존 결과를 바꾸거나 합치지 않는다. 분석은 위 고정 명세를 따른다.',
              package_versions={n:importlib.metadata.version(n) for n in read(ROOT/'records/environment.json')['packages']})
    save(OUT/PLAN_FILE,plan);(OUT/'EXPERIMENT_PLAN_S5H.sha256').write_text(sha(OUT/PLAN_FILE)+'\n');print('FROZEN',len(order),sha(OUT/PLAN_FILE))
if __name__=='__main__':main()
