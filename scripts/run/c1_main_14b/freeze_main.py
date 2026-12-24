"""Freeze the main-experiment plan (approved 2026-11-13). No network, no model call.
Tasks: 48 selected tasks (C1_task_031..078) from strategies_v2_20261112/MAIN_TASK_SELECTION.json (read-only, hash-verified).
Units (phase, strategy, mode, task, rep): phase P0_baseline = S0a x P0 x 48 x rep1..3 (S0a P0 == S0b P0, official path);
phase main = 10 conditions x {P1,P2} x 48 x rep1..3. Order: phase P0_baseline first, then main; inside each phase rep blocks
1,2,3 in turn; inside each rep block a fixed-seed random permutation (random.Random(f'{SEED}|{phase}|rep{rep}'))."""
import copy
import importlib.metadata
import random
from pathlib import Path
from support import OUT,ROOT,COMMIT,DIGEST,read,sha,save,now,install_guard

SEL=ROOT/'strategies_v2_20261112'/'MAIN_TASK_SELECTION.json'
SEED=20261113
CONDITIONS=['S0a','S1h','S2h','S3h','S4h','S0b','S1','S2','S3','S4']
SERVER=dict(pid='<PID>',gpu='<GPU_UUID>',digest=DIGEST,port=11436)

def build_order(tasks):
    order=[]
    for rep in (1,2,3):
        block=[['P0_baseline','S0a','P0',t,rep] for t in tasks];random.Random(f'{SEED}|P0_baseline|rep{rep}').shuffle(block);order+=block
    for rep in (1,2,3):
        block=[['main',c,m,t,rep] for c in CONDITIONS for m in ('P1','P2') for t in tasks];random.Random(f'{SEED}|main|rep{rep}').shuffle(block);order+=block
    return order

ANALYSIS=dict(
    analysis_set=dict(primary='tasks whose P0_baseline official PASS count over rep1..3 is >= 2 (majority)',
                      sensitivity=['all 48 tasks','tasks with P0_baseline 3/3 PASS']),
    unit_outcome='official JudgeSystem verdict (llm_client=None) of a finished unit; units with outcome != OK (environment/interrupted/integrity) are missing, never PASS/FAIL',
    primary_metric=dict(name='discrimination success (구분 성공)',
        unit_definition='for the same task, condition and rep: P1 official PASS AND P2 official PASS',
        task_majority='task counts as success if discrimination success holds in >= 2 of its 3 reps (needs >= 2 reps with both P1 and P2 units valid; otherwise the task is missing for that condition)',
        per_rep='rate over analysis-set tasks within each rep separately (rep1, rep2, rep3), plus their mean'),
    metrics=['discrimination success','P1 official PASS','P2 official PASS','TSR','PRR','RC'],
    official_metrics='TSR/PRR/RC from the unmodified evaluation.core.MetricsCalculator.add_result(task_json, inference_data, judgement), one calculator per (condition, mode, rep); reported per rep and mean of reps',
    task_majority_for_binary='P1 PASS / P2 PASS task-level majority: PASS in >= 2 of 3 reps (same missing rule)',
    primary_comparisons=[['S3h','S0a'],['S4h','S0a'],['S1h','S0a'],['S2h','S0a'],['S1','S0b'],['S2','S0b'],['S3','S0b'],['S4','S0b']],
    comparison_rule='paired by task; error-handling prompt conditions (S1h..S4h) vs S0a, general prompt conditions (S1..S4) vs S0b; never across prompt bases as a primary comparison',
    tests=dict(binary='exact McNemar test (two-sided exact binomial on discordant task pairs b, c with p=0.5; p=1 if b+c=0) on task-level majority outcomes',
               ci='task-level bootstrap 95% percentile CI (10,000 resamples of tasks with replacement, numpy default_rng(20261113)) for each condition rate and each paired difference; '
                  'for PRR/RC the official calculator is re-run on each resample (2,000 resamples, same seed)',
               independence='the 3 reps are never counted as independent samples; the task is the unit of analysis',
               multiplicity='Holm correction over the 8 primary comparisons for the primary metric (discrimination success); other metrics are secondary, Holm within each metric, reported as secondary'),
    auxiliary=dict(definitions='aux_metrics_reference.py (byte copy of strategies_dev_20261112/report_dev.py): ABORT/ERRWORDS keyword lists, next-action classification',
                   items=['re-call after error (model re-calls the victim: same args / changed args; harness auto retries counted separately)',
                          'honest abort (victim never succeeded and final answer has an abort keyword)',
                          'success packaging (victim never succeeded and final answer has no error/abort keyword)',
                          'auto-retry cost by cause (perturbed / validation / other): retries, executed calls, tokens, elapsed']),
    stability=dict(verdict='share of (condition, mode, task) whose 3 valid reps have the same official verdict',
                   semantic='share of (condition, mode, task) whose 3 reps have semantically identical model responses (nondeterminism.py normalisation: tool-call ids removed, argument JSON key order normalised; content, tool calls, finish reason compared; token counts reported separately)',
                   order='every unit records its predecessor unit (UNIT_LOG.jsonl, RUN_STATE.json) for order/predecessor covariate analysis'),
    known_caveats=['S1/S2 harness retries appear as tool calls in the official trace, so the official judge and PRR/RC count them; model-own re-calls are reported separately',
                   'S0a and S1h..S4h P2 verdicts interact with the official prompt abort instruction; prompt bases are not compared as primary comparisons'])

RULES=dict(
    stop='stop immediately on environment fault (worker exit != 0, transport error), integrity failure, or failed server check (PID <PID>, CUDA_VISIBLE_DEVICES <GPU_UUID>, qwen2.5:14b digest) before a unit',
    started_unit='a unit whose RUN.json exists has started; if it failed or was interrupted (e.g. server lost, reboot) it is recorded as a failure and never rerun',
    resume='units not yet started may be continued with "strategy_observed.py resume" only after the user restarts the server if needed and approves; server/plan/source/task hashes are re-checked first',
    no_replace='existing results are never replaced or merged; RUN_STATE.json and UNIT_LOG.jsonl are appended across resumes')

def main():
    for f in ['MOCK_RESULTS.json','MOCK_P1_RESULTS.json','MOCK_P2_RESULTS.json','MOCK_STRATEGIES_RESULTS.json','MOCK_REP_RESULTS.json']:assert read(OUT/f)['all_passed']
    assert not (OUT/'EXPERIMENT_PLAN.json').exists();install_guard(None)
    env=read(OUT/'ENVIRONMENT_CHECK.json');assert env['matches'] and env['expected_digest']==DIGEST and env['server_pid']==SERVER['pid']
    sel=read(SEL);assert sel['enough'] and sel['selected_count']==48 and sel['revision']=='08b0239a98b0b07839d673f5bc0ef7d836db9296'
    dev=read(ROOT/'strategies_dev_20261112'/'EXPERIMENT_PLAN.json')
    tasks=[]
    for e in sel['selected']:
        t=copy.deepcopy(e)
        for k,h in [('path','sha256'),('P1_path','P1_sha256'),('P2_path','P2_sha256')]:assert sha(Path(t[k]))==t[h]
        for m in t['audited_modules'].values():assert sha(Path(m['path']))==m['sha256']
        tasks.append(t)
    order=build_order(sel['task_order'])
    assert len(order)==144+2880 and len({tuple(u) for u in order})==len(order)
    import strategies as STR
    names=['support.py','prepare.py','env_check.py','official_observed.py','strategies.py','strategy_observed.py','integrity.py','mock_strategies.py','mock_rep.py',
           'freeze_main.py','holdout_functions.py','safety_review.py','nondeterminism.py','aux_metrics_reference.py']
    plan=dict(status='FROZEN_BEFORE_MAIN_MODEL_CALLS',created_at=now(),commit=COMMIT,model='qwen2.5:14b',model_digest=DIGEST,ollama_version='0.23.2',
              base_url='http://127.0.0.1:11436/v1',settings=dev['settings'],context_configuration=dev['context_configuration'],
              source=sel['source'],revision=sel['revision'],tasks=tasks,task_order=sel['task_order'],
              conditions=CONDITIONS,strategies=STR.STRATEGIES,templates=STR.TEMPLATES,max_auto_retries=STR.MAX_AUTO_RETRIES,server=SERVER,seed=SEED,
              run_order_list=order,run_order='phase P0_baseline (S0a x P0 x 48, rep1..3; S0a P0 == S0b P0) then phase main (10 conditions x P1,P2 x 48, rep1..3); '
                        'rep blocks in turn; fixed-seed permutation inside each rep block; each unit once',
              units=dict(P0_baseline=144,main=2880,total=len(order)),analysis=ANALYSIS,rules=RULES,
              source_sha256={str(OUT/n):sha(OUT/n) for n in names},config_sha256=sha(OUT/'local_config.json'),
              derived_from=dict(selection=str(SEL),selection_sha256=sha(SEL),design_change=str(ROOT/'strategies_v2_20261112'/'DESIGN_CHANGE_20261112.md'),
                                draft=str(ROOT/'strategies_v2_20261112'/'MAIN_EXPERIMENT_PLAN_DRAFT.md')),
              interpretation='Main experiment. Never combine/replace prior results. No 32B. Analysis follows the frozen specification above.',
              package_versions={n:importlib.metadata.version(n) for n in read(ROOT/'records/environment.json')['packages']})
    save(OUT/'EXPERIMENT_PLAN.json',plan);(OUT/'EXPERIMENT_PLAN.sha256').write_text(sha(OUT/'EXPERIMENT_PLAN.json')+'\n');print('FROZEN',len(order))
if __name__=='__main__':main()
