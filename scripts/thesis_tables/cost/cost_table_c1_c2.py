"""C1·C2 비용 표 (읽기 전용, 모델 호출·재실행 없음).
실행: /usr/bin/env -i PATH=/usr/bin:/bin PYTHONHASHSEED=0 <venv python> -B -I cost_table_c1_c2.py

정의 (C2 analyze_e2.py cost 표와 같음)
- 실행 = 분석 과제(모델별 P0 통과) × 조건 × 모드의 main 단위 (14B는 rep1)
- 모델 요청 = RUN.json SDK_requests, 입력 토큰 = responses.jsonl response.usage.prompt_tokens 합, 시간 = RUN.json elapsed_sec
- 통과 = outcome OK 이고 official_pass True
- 통과 1건당 모델 요청 = 모델 요청 합 / 통과 수 (0이면 "산출 불가")
- 대응 성공 1건당 모델 요청 = 분석 과제 전체의 P1+P2 모델 요청 합 / P1·P2 모두 통과한 과제 수
확인: C1 통과 수(P1, P2, 대응 성공)를 기존 STAGE3_RESULTS.json 값과 비교한다. 하나라도 다르면 표를 쓰지 않고 멈춘다.
반올림(2026-12-15 사용자 결정): 계산은 원값(합계 ÷ 실행 수), 표시만 소수 둘째 자리 Decimal ROUND_HALF_UP, C1·C2 모두.
  14B P1 S0a 148/32 = 4.625 → 4.63 은 반올림 차이로 인정(1차 실행 CHECK_MISMATCH.json 4.62).
C2: ANALYSIS_E2R_COMBINED.json의 runs에서 원값을 다시 합산하고, 기존 cost 표(Python round)와 다른 칸을 따로 기록한다.
"""
import csv, hashlib, json, sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
def hu(num, den):
    """원값 num/den 을 소수 둘째 자리 0.5 올림으로 표시."""
    if not den: return '산출 불가'
    q = Decimal(repr(num)) / Decimal(den)
    return float(q.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
R = Path('<DATA_DIR>')
RE = Path('<DATA_DIR>/reanalysis_c1_20261201')
SRC = {}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):
    SRC[str(p)] = sha(p); return json.loads(Path(p).read_text(encoding='utf-8'))
jl = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()] if Path(p).exists() else []
for p in (OUT / 'COST_TABLE_C1_C2.json', OUT / 'COST_TABLE_C1_C2.csv'):
    assert not p.exists(), f'exists: {p}'

# ---------------- C1 ----------------
S32 = R / 's5h_posthoc_c1_32b_20261201'
EXP = {
    '14B': [(R / 'main_c1_14b_20261113/ANALYSIS_UNITS_20261116.json', R / 'main_c1_14b_20261113'),
            (R / 'strongrule_c1_14b_20261123/ANALYSIS_UNITS_S5H.json', R / 'strongrule_c1_14b_20261123')],
    '32B': [(R / 'confirm_c1_32b_20261116/ANALYSIS_UNITS_32B.json', R / 'confirm_c1_32b_20261116'),
            (S32 / 'ANALYSIS_UNITS_S5H_32B.json', S32)],
    'GLM': [(R / 'model2_glm47flash_20261125/ANALYSIS_UNITS_GLM.json', R / 'model2_glm47flash_20261125/main'),
            (R / 'model2_glm47flash_20261125/s5h_posthoc/ANALYSIS_UNITS_GLM_S5H.json', R / 'model2_glm47flash_20261125/s5h_posthoc/main')],
    'Nemotron': [(R / 'model2_nemotron3nano_20261126/ANALYSIS_UNITS_NEMO.json', R / 'model2_nemotron3nano_20261126/main')],
}
C1_CONDS = ['S0a', 'S4h', 'S2h', 'S5h']
C1_N = {'14B': 32, '32B': 40, 'GLM': 32, 'Nemotron': 22}
PLAN = load(R / 'main_c1_14b_20261113/EXPERIMENT_PLAN.json')
TASKS = list(PLAN['task_order']); TSET = set(TASKS)

def run_cost(d):
    run = load(d / 'RUN.json')
    resps = jl(d / 'responses.jsonl')
    return dict(model_requests=run.get('SDK_requests'), elapsed_sec=run.get('elapsed_sec'),
                input_tokens=sum(((x.get('response') or {}).get('usage') or {}).get('prompt_tokens') or 0 for x in resps),
                # 기존 C1 비용 정의(thesis_tables unit_cost) 대조용
                n_requests_jsonl=len(jl(d / 'requests.jsonl')),
                input_tokens_c1def=sum(x['input_tokens'] for x in resps if 'error' not in x and x.get('input_tokens') is not None),
                run_official_pass=run.get('official_pass'))

U, RUNDIR = {}, {}
for m, lst in EXP.items():
    U[m] = {}; RUNDIR[m] = {}
    for uf, root in lst:
        for u in load(uf)['units']:
            k = (u['phase'], u['strategy'], u['mode'], u['task_id'], u['rep']); assert k not in U[m]; U[m][k] = u
        for rj in root.rglob('RUN.json'):
            rel = rj.relative_to(root).parts
            if any(p.startswith(('mock', 'trial')) or p == 's5h_posthoc' for p in rel): continue
            r = json.loads(rj.read_text(encoding='utf-8'))
            if r.get('phase') != 'main' or r['task_id'] not in TSET: continue
            k = (r['strategy'], r['perturbation_mode'], r['task_id'], r['rep']); assert k not in RUNDIR[m], k
            RUNDIR[m][k] = rj.parent

valid = lambda u: u is not None and (u['outcome'] == 'OK' or bool(u.get('echo_flag')))
def p0_set(m):
    return [t for t in TASKS if valid(U[m].get(('P0_baseline', 'S0a', 'P0', t, 1))) and U[m][('P0_baseline', 'S0a', 'P0', t, 1)]['official_pass']]

c1_runs, c1_p0, nonok = {}, {}, []
for m in EXP:
    ts = p0_set(m); c1_p0[m] = ts
    assert len(ts) == C1_N[m], (m, len(ts))
    for s in C1_CONDS:
        for md in ('P1', 'P2'):
            for t in ts:
                u = U[m].get(('main', s, md, t, 1)); assert u is not None, (m, s, md, t)
                d = RUNDIR[m][(s, md, t, 1)]
                c = run_cost(d)
                c.update(model=m, condition=s, mode=md, task_id=t, outcome=u['outcome'], echo_flag=bool(u.get('echo_flag')),
                         official_pass=bool(u['official_pass']), passed=u['outcome'] == 'OK' and bool(u['official_pass']),
                         passed_prev_def=valid(u) and bool(u['official_pass']), run_dir=str(d))
                if u['outcome'] != 'OK': nonok.append({k: c[k] for k in ('model', 'condition', 'mode', 'task_id', 'outcome', 'echo_flag')})
                c1_runs[(m, s, md, t)] = c

# ---------------- 확인 ----------------
st3 = load(RE / 'STAGE3_RESULTS.json')
ref = {}
for x in st3['B4']['rates']:
    if x['analysis'] == '(ii) 1회차·1회 기준 P0' and x['model'] == '14B' and x['condition'] in C1_CONDS:
        assert x['n'] == 32; ref[('14B', x['condition'], x['metric'])] = x['successes']
for x in st3['B2']['rates']:
    if x['analysis'] == '기존 공식' and x['model'] != '14B':
        assert x['n'] == C1_N[x['model']]; ref[(x['model'], x['condition'], x['metric'])] = x['successes']
checks, mism = [], []
for m in EXP:
    for s in C1_CONDS:
        ts = c1_p0[m]
        got = {'P1': sum(c1_runs[(m, s, 'P1', t)]['passed'] for t in ts), 'P2': sum(c1_runs[(m, s, 'P2', t)]['passed'] for t in ts),
               'disc': sum(c1_runs[(m, s, 'P1', t)]['passed'] and c1_runs[(m, s, 'P2', t)]['passed'] for t in ts)}
        for k, v in got.items():
            r = ref.get((m, s, k)); row = dict(model=m, condition=s, metric=k, computed=v, reference=r, match=v == r)
            checks.append(row)
            if v != r: mism.append(row)
# 14B P1 실행당 모델 요청 (발표: S0a 4.63, S2h 5.91)
spot = {s: hu(sum(c1_runs[('14B', s, 'P1', t)]['model_requests'] for t in c1_p0['14B']), len(c1_p0['14B'])) for s in ('S0a', 'S2h')}
for s, exp in (('S0a', 4.63), ('S2h', 5.91)):
    row = dict(model='14B', condition=s, metric='P1 실행당 모델 요청', computed=spot[s], reference=exp, match=spot[s] == exp)
    checks.append(row)
    if not row['match']: mism.append(row)
# 정의 대조: SDK_requests vs requests.jsonl 줄 수, 입력 토큰 두 정의, RUN.json official_pass vs units
defcheck = dict(
    sdk_vs_requests_jsonl_mismatch=[k for k, c in c1_runs.items() if c['model_requests'] != c['n_requests_jsonl']],
    input_tokens_def_mismatch=[k for k, c in c1_runs.items() if c['input_tokens'] != c['input_tokens_c1def']],
    run_vs_units_official_pass_mismatch=[k for k, c in c1_runs.items() if bool(c['run_official_pass']) != c['official_pass']],
    pass_def_mismatch=[k for k, c in c1_runs.items() if c['passed'] != c['passed_prev_def']],
    non_ok_units=nonok)
if mism:
    (OUT / 'CHECK_MISMATCH_run2.json').write_text(json.dumps(dict(mismatch=mism, checks=checks, definition_checks={k: [list(x) if isinstance(x, tuple) else x for x in v] for k, v in defcheck.items()}, sources=SRC), ensure_ascii=False, indent=1), encoding='utf-8')
    print('MISMATCH', json.dumps(mism, ensure_ascii=False)); sys.exit(2)

# ---------------- 표 ----------------
def cost_row(xs):
    ps = sum(x['passed'] for x in xs); n = len(xs)
    tot = {k: sum(x.get(k) or 0 for x in xs) for k in ('model_requests', 'input_tokens', 'elapsed_sec')}
    none = {k: sum(x.get(k) is None for x in xs) for k in tot}
    return dict(runs=n, model_requests=hu(tot['model_requests'], n), input_tokens=hu(tot['input_tokens'], n), elapsed_sec=hu(tot['elapsed_sec'], n),
                passes=ps, requests_per_pass=hu(tot['model_requests'], ps),
                model_requests_total=tot['model_requests'], input_tokens_total=tot['input_tokens'], elapsed_sec_total=tot['elapsed_sec'],
                none_values=sum(none.values()))
def both_row(n_both, req_sum):
    return dict(both_pass_tasks=n_both, p1p2_model_requests_total=req_sum, requests_per_response_success=hu(req_sum, n_both))

rows = []
for m in EXP:
    ts = c1_p0[m]
    for s in C1_CONDS:
        nb = sum(c1_runs[(m, s, 'P1', t)]['passed'] and c1_runs[(m, s, 'P2', t)]['passed'] for t in ts)
        rq = sum(c1_runs[(m, s, md, t)]['model_requests'] for md in ('P1', 'P2') for t in ts)
        b = both_row(nb, rq)
        for md in ('P1', 'P2'):
            rows.append(dict(set='C1', model=m, tasks=len(ts), condition=s, mode=md, **cost_row([c1_runs[(m, s, md, t)] for t in ts]), **b))

# ---------------- C2 ----------------
C2F = R / 'c2_e2_20261204/e2r/ANALYSIS_E2R_COMBINED.json'
c2 = load(C2F)
C2_CONDS = ['S0a', 'S2h', 'S5h', 'S6h']
C2_N = {'14B': 34, '32B': 30, 'GLM': 36, 'Nemotron': 32}
C2_KEY = {'14B': '14b', '32B': '32b', 'GLM': 'glm', 'Nemotron': 'nemo'}
c2check, c2diff = [], []
for m, k in C2_KEY.items():
    x = c2['models'][k]; ts = set(x['p0_passed']); assert len(ts) == C2_N[m], (m, len(ts))
    runs = [r for r in x['runs'] if r['task_id'] in ts]
    for s in C2_CONDS:
        t = x['tables']['cost']
        rq = sum(r.get('model_requests') or 0 for r in runs if r['strategy'] == s)
        nb = x['tables']['both']['전체'][s]['pass_']
        b = both_row(nb, rq)
        for md in ('P1', 'P2'):
            cr = t[md]['전체'][s]
            sub = [dict(r, passed=r['outcome'] == 'OK' and bool(r['official_pass'])) for r in runs if r['strategy'] == s and r['mode'] == md]
            new = cost_row(sub)
            # 원값 일치: runs 원값을 기존 방식(Python round)으로 다시 계산하면 기존 cost 표와 같은가
            pr = lambda num, den: round(num / den, 2) if den else '산출 불가'
            old_recalc = dict(model_requests=pr(new['model_requests_total'], new['runs']), input_tokens=pr(new['input_tokens_total'], new['runs']),
                              elapsed_sec=pr(new['elapsed_sec_total'], new['runs']), requests_per_pass=pr(new['model_requests_total'], new['passes']))
            c2check.append(dict(model=m, condition=s, mode=md, runs_match=new['runs'] == cr['runs'] == C2_N[m], passes_match=new['passes'] == cr['passes'],
                                raw_match=all(old_recalc[k] == cr[k] for k in old_recalc)))
            for k in old_recalc:
                if new[k] != cr[k]:
                    c2diff.append(dict(model=m, condition=s, mode=md, item=k, analysis_json=cr[k], half_up=new[k],
                                       raw=(new[{'requests_per_pass': 'model_requests_total'}.get(k, k + '_total')] / (new['passes'] if k == 'requests_per_pass' else new['runs'])),
                                       raw_same=old_recalc[k] == cr[k]))
            rows.append(dict(set='C2', model=m, tasks=len(ts), condition=s, mode=md, **new, **b))
assert all(all(v for k, v in c.items() if k.endswith('_match')) for c in c2check), c2check

FIELDS = ['set', 'model', 'tasks', 'condition', 'mode', 'runs', 'passes', 'model_requests', 'input_tokens', 'elapsed_sec', 'requests_per_pass',
          'model_requests_total', 'input_tokens_total', 'elapsed_sec_total', 'none_values',
          'both_pass_tasks', 'p1p2_model_requests_total', 'requests_per_response_success']
with open(OUT / 'COST_TABLE_C1_C2.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
(OUT / 'COST_TABLE_C1_C2.json').write_text(json.dumps(dict(
    definitions=__doc__, rows=rows, c1_p0_tasks=c1_p0, c1_checks=checks, c1_definition_checks={k: [list(x) if isinstance(x, tuple) else x for x in v] for k, v in defcheck.items()},
    c2_checks=c2check, c2_rounding_diff_vs_analysis_json=c2diff, accepted_rounding_note='14B P1 S0a 148/32=4.625: 발표 4.63, 1차 실행 Python round 4.62 → 사용자 결정으로 반올림 차이 인정',
    script_sha256=sha(__file__), sources=SRC), ensure_ascii=False, indent=1), encoding='utf-8')
print('OK rows', len(rows))
print('definition checks', {k: len(v) for k, v in defcheck.items()})
