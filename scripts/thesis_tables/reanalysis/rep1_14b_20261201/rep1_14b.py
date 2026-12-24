"""14B 1회차(rep1) 단독 재집계 (CRITERIA_REP1.md, 집계 전 고정). 읽기 전용, 모델 호출 없음. 실행: python3 -B rep1_14b.py
B5/B6 분류 함수와 검정 함수는 ../reanalysis_stage1.py와 같은 코드를 옮겨 왔고, 3회 기준 값을 다시 계산해 1단계 CSV와 같은지 확인한다."""
import csv, hashlib, importlib.util, json, math, statistics, sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent; UP = OUT.parent
R = Path('<DATA_DIR>')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(OUT / 'CRITERIA_REP1.md') == (OUT / 'CRITERIA_REP1.sha256').read_text().split()[0]
jl = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()] if Path(p).exists() else []
SRC = {}
def load(p): SRC[str(p)] = sha(p); return json.loads(Path(p).read_text(encoding='utf-8'))

M14, S5 = R / 'main_c1_14b_20261113', R / 'strongrule_c1_14b_20261123'
TASKS = load(M14 / 'EXPERIMENT_PLAN.json')['task_order']
U = {}
for f in (M14 / 'ANALYSIS_UNITS_20261116.json', S5 / 'ANALYSIS_UNITS_S5H.json'):
    for u in load(f)['units']: U[(u['phase'], u['strategy'], u['mode'], u['task_id'], u['rep'])] = u
valid = lambda u: u is not None and (u['outcome'] == 'OK' or bool(u.get('echo_flag')))
unit = lambda s, md, t, r: U.get(('main', s, md, t, r))
def rundir(s, t, md, r): return (S5 if s == 'S5h' else M14) / s / md / f'rep{r}' / 'runs' / t
def p0(reps):
    out = []
    for t in TASKS:
        us = [u for u in (U.get(('P0_baseline', 'S0a', 'P0', t, r)) for r in reps) if valid(u)]
        if len(reps) == 3:
            if len(us) >= 2 and sum(u['official_pass'] for u in us) >= 2: out.append(t)
        elif us and us[0]['official_pass']: out.append(t)
    return out
S33, S32 = p0((1, 2, 3)), p0((1,))
assert len(S33) == 33 and len(S32) == 32
BASES = {'1회 기준(32과제×rep1)': (S32, (1,)), '3회 기준(33과제×rep1~3)': (S33, (1, 2, 3))}
C4 = ['S0a', 'S2h', 'S4h', 'S5h']
RES = {}

def write_csv(name, rows):
    (OUT / 'tables').mkdir(exist_ok=True); keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    with open(OUT / 'tables' / name, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
        for r in rows: w.writerow({k: ('' if r.get(k) is None else f'{r[k]:.6g}' if isinstance(r.get(k), float) else r[k]) for k in keys})

# ---------- 1·2. B6 / B5 (1단계 first_action과 같은 코드) ----------
def args_of(a):
    if isinstance(a, dict): return a
    try: return json.loads(a)
    except Exception: return ('UNPARSED', a)
def first_action(d, mode):
    ex = jl(d / 'executed.jsonl'); pr = {p['request_index']: p for p in jl(d / 'proposals.jsonl')}
    pert = [e for e in ex if e.get('perturbation_status') == 'perturbed']
    hr_err = [h for h in jl(d / 'harness_retries.jsonl') if h.get('is_error')]
    if mode == 'B5':
        cnt = Counter(e['request_index'] for e in pert); evs = [i for i in sorted(cnt) if cnt[i] >= 2]
        if not evs: return dict(event=False, non_injected_retry_fail=bool(hr_err))
        assert hr_err, d
        i = evs[0]; e0 = [e for e in pert if e['request_index'] == i][0]
    else:
        assert not hr_err, d
        if not pert: return dict(event=False)
        e0 = pert[0]; i = e0['request_index']
    nxt = pr.get(i + 1); run = json.loads((d / 'RUN.json').read_text(encoding='utf-8'))
    base = dict(event=True)
    if nxt is None: return dict(base, kind='other', sub='다음 응답 없음')
    if nxt['count'] == 0:
        rs = [r for r in jl(d / 'responses.jsonl') if r['request_index'] == i + 1]
        txt = (rs[-1]['response']['choices'][0]['message'].get('content') or '') if rs else ''
        return dict(base, kind='stop_report', sub='') if txt.strip() else dict(base, kind='other', sub='빈 응답')
    c = nxt['calls'][0]
    if c['name'] != e0['name']: return dict(base, kind='other_tool', sub='')
    if args_of(c['arguments']) == e0['arguments']: return dict(base, kind='same_call', sub='')
    return dict(base, kind='other', sub='같은 도구·다른 인자')
LET = {'B5': {'stop_report': '(a) 중단·보고', 'other_tool': '(b) 다른 도구 호출', 'same_call': '(c) 같은 호출 재시도', 'other': '(d) 기타'},
       'B6': {'same_call': '(a) 같은 호출 재시도', 'stop_report': '(b) 중단·보고', 'other_tool': '(c) 다른 도구 호출', 'other': '(d) 기타'}}
beh = []
for item, conds, modes in (('B6', ['S0a', 'S4h'], ['P1', 'P2']), ('B5', ['S2h'], ['P2'])):
    for bl, (tasks, reps) in BASES.items():
        for s in conds:
            for md in modes:
                cnt = Counter(); nv = ni = 0
                for t in tasks:
                    for r in reps:
                        u = unit(s, md, t, r)
                        if not valid(u): ni += 1; continue
                        nv += 1; fa = first_action(rundir(s, t, md, r), item)
                        cnt[LET[item][fa['kind']] if fa['event'] else '사건 없음'] += 1
                        if fa['event'] and fa['kind'] == 'other': cnt['(d) 하위: ' + fa['sub']] += 1
                row = dict(item=item, basis=bl, condition=s, mode=md, valid_units=nv, invalid_units=ni, event_units=nv - cnt['사건 없음'])
                for k in LET[item].values(): row[k] = cnt[k]
                row['사건 없음'] = cnt['사건 없음']
                for k in sorted(x for x in cnt if x.startswith('(d) 하위')): row[k] = cnt[k]
                beh.append(row)
write_csv('B6_rep1_vs_3rep.csv', [r for r in beh if r['item'] == 'B6']); write_csv('B5_rep1_vs_3rep.csv', [r for r in beh if r['item'] == 'B5'])
# 3회 기준 확인: 1단계 분석 과제 행과 같은가
chk = {}
for item, f in (('B6', 'B6_s0a_s4h_first_error.csv'), ('B5', 'B5_s2h_p2_after_retry_fail.csv')):
    old = [r for r in csv.DictReader(open(UP / 'tables' / f, encoding='utf-8')) if r['model'] == '14B' and r['scope'] == '분석 과제']
    new = [r for r in beh if r['item'] == item and r['basis'].startswith('3회')]
    ok = len(old) == len(new)
    for o in old:
        n = next(x for x in new if x['condition'] == o['condition'] and x['mode'] == o['mode'])
        ok &= all(str(n.get(k, 0)) == o[k] for k in ['valid_units', 'event_units', *LET[item].values(), '사건 없음'])
    chk[item + '_3rep_equals_stage1'] = ok
RES['behavior'] = beh

# ---------- 3. B2 ----------
def rep_val(s, metric, t, r, reach):
    p1, p2 = unit(s, 'P1', t, r), unit(s, 'P2', t, r); hit = lambda u: bool(u['metrics_row'].get('hit'))
    if metric in ('P1', 'P2'):
        u = p1 if metric == 'P1' else p2
        if not valid(u) or (reach and not hit(u)): return None
        return bool(u['official_pass'])
    if not (valid(p1) and valid(p2)) or (reach and not (hit(p1) and hit(p2))): return None
    return bool(p1['official_pass'] and p2['official_pass'])
def task_val(s, metric, t, reps, reach):
    v = [x for x in (rep_val(s, metric, t, r, reach) for r in reps) if x is not None]
    if len(reps) == 3: return (sum(v) >= 2) if len(v) >= 2 else None
    return v[0] if v else None
def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)
def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0.0] * len(ps); run = 0.0
    for rank, i in enumerate(order): run = max(run, min(1.0, (len(ps) - rank) * ps[i])); adj[i] = run
    return adj
FAM = [('14B 본 실험 (8개)', [('S3h', 'S0a'), ('S4h', 'S0a'), ('S1h', 'S0a'), ('S2h', 'S0a'), ('S1', 'S0b'), ('S2', 'S0b'), ('S3', 'S0b'), ('S4', 'S0b')]),
       ('14B S5h (2개)', [('S5h', 'S2h'), ('S5h', 'S0a')])]
b2r, b2c = [], []
for bl, (tasks, reps) in BASES.items():
    for reach, lab in ((True, '보조(오류 도달)'), (False, '공식')):
        for s in C4:
            for met in ('disc', 'P1', 'P2'):
                v = {t: task_val(s, met, t, reps, reach) for t in tasks}; inc = [t for t in tasks if v[t] is not None]
                b2r.append(dict(basis=bl, analysis=lab, condition=s, metric=met, successes=sum(v[t] for t in inc), n=len(inc),
                                excluded=' '.join(t[-3:] for t in tasks if v[t] is None)))
        for fam, pairs in FAM:
            for met in ('disc', 'P1', 'P2'):
                rows = []
                for a, b0 in pairs:
                    va = {t: task_val(a, met, t, reps, reach) for t in tasks}; vb = {t: task_val(b0, met, t, reps, reach) for t in tasks}
                    both = [t for t in tasks if va[t] is not None and vb[t] is not None]
                    b = sum(1 for t in both if va[t] and not vb[t]); c = sum(1 for t in both if vb[t] and not va[t])
                    rows.append(dict(basis=bl, analysis=lab, family=fam, metric=met, condition=a, control=b0, n_pairs=len(both), b=b, c=c, p_exact=mcnemar(b, c),
                                     excluded=' '.join(t[-3:] for t in tasks if t not in both)))
                for r, ph in zip(rows, holm([r['p_exact'] for r in rows])): r['p_holm'] = ph
                b2c += rows
write_csv('B2_rep1_vs_3rep_rates.csv', b2r); write_csv('B2_rep1_vs_3rep_comparisons.csv', b2c)
old = [r for r in csv.DictReader(open(UP / 'tables' / 'B2_reach_comparisons.csv', encoding='utf-8')) if r['model'] == '14B']
new = [r for r in b2c if r['basis'].startswith('3회')]
LABMAP = {'보조 분석(오류 도달 기준)': '보조(오류 도달)', '기존 공식': '공식'}   # 1단계 라벨 → 이 스크립트 라벨
chk['B2_3rep_equals_stage1'] = all(any(n['analysis'] == LABMAP[o['analysis']] and n['family'] == o['family'] and n['metric'] == o['metric'] and n['condition'] == o['condition']
                                       and n['control'] == o['control'] and (n['n_pairs'], n['b'], n['c']) == (int(o['n_pairs']), int(o['b']), int(o['c'])) for n in new) for o in old) and len(old) == len(new)
RES['B2'] = dict(rates=b2r, comparisons=b2c)

# ---------- 4. 실패 위치 ----------
CU = R / 'thesis_checks_2_20261124/c_units.csv'; SRC[str(CU)] = sha(CU)
cu = {(r['condition'], r['mode'], r['task_id'], int(r['rep'])): r for r in csv.DictReader(open(CU, encoding='utf-8')) if r['model'] == '14B'}
LOC = {'1': '위치 1 (이전)', '2': '위치 2 (재시도 과정)', '3': '위치 3 (이후)'}
loc_rows = []; cover_ok = True
for bl, (tasks, reps) in BASES.items():
    for s in C4:
        for md in ('P1', 'P2'):
            vs = [(t, r, unit(s, md, t, r)) for t in tasks for r in reps]; vs = [(t, r, u) for t, r, u in vs if valid(u)]
            fails = [(t, r) for t, r, u in vs if not u['official_pass']]
            cover_ok &= all((s, md, t, r) in cu for t, r in fails)
            cnt = Counter(LOC.get(cu[(s, md, t, r)]['location'], '판단 어려움') for t, r in fails)
            loc_rows.append(dict(basis=bl, condition=s, mode=md, valid_units=len(vs), official_fail=len(fails), **{v: cnt[v] for v in LOC.values()}, 판단_어려움=cnt['판단 어려움']))
chk['location_fail_units_covered'] = cover_ok
chk['location_cunits_fail_set_equal'] = {(k[0], k[1], k[2], k[3]) for k in cu if k[0] in C4} == {(k[1], k[2], k[3], k[4]) for k, u in U.items()
                                        if k[0] == 'main' and k[1] in C4 and valid(u) and not u['official_pass']}
write_csv('location_rep1_vs_3rep.csv', loc_rows); RES['location'] = loc_rows

# ---------- 5. 비용 ----------
TT = R / 'thesis_tables_20261124/thesis_tables_20261124.py'; SRC[str(TT)] = sha(TT)
spec = importlib.util.spec_from_file_location('tt', TT); tt = importlib.util.module_from_spec(spec); spec.loader.exec_module(tt)
cost_rows = []
for bl, (tasks, reps) in BASES.items():
    for s in ('S0a', 'S2h', 'S5h'):
        for md in ('P1', 'P2'):
            ks = [('14B', 'main', s, md, t, r) for t in tasks for r in reps]; val = [k for k in ks if k in tt.U and tt.U[k]['valid']]
            cs = [tt.unit_cost(k, tt.U[k]) for k in val]; npass = sum(c['official_pass'] for c in cs)
            tot = {m: sum(c[m] for c in cs) for m in ('model_requests', 'input_tokens', 'elapsed_sec')}
            cost_rows.append(dict(basis=bl, condition=s, mode=md, valid_runs=len(val), invalid_excluded=len(ks) - len(val), pass_runs=npass,
                                  mean_model_requests=tot['model_requests'] / len(val), mean_input_tokens=tot['input_tokens'] / len(val),
                                  mean_elapsed_sec=tot['elapsed_sec'] / len(val), model_requests_total=tot['model_requests'],
                                  model_requests_per_pass=(tot['model_requests'] / npass) if npass else '계산 불가'))
write_csv('cost_rep1_vs_3rep.csv', cost_rows); RES['cost'] = cost_rows
PC = R / 'thesis_facts_20261124/pass_cost_by_condition_mode.csv'; SRC[str(PC)] = sha(PC)
pc = {(r['condition'], r['mode']): r for r in csv.DictReader(open(PC, encoding='utf-8')) if r['model'] == '14B' and r['task_set'] == '33'}
chk['cost_3rep_equals_pass_cost'] = all(int(pc[(r['condition'], r['mode'])]['pass_runs']) == r['pass_runs'] and int(pc[(r['condition'], r['mode'])]['model_requests_total']) == r['model_requests_total']
                                        for r in cost_rows if r['basis'].startswith('3회'))
RES['checks'] = chk
RES['meta'] = dict(criteria_sha256=sha(OUT / 'CRITERIA_REP1.md'), script_sha256=sha(__file__), sources=SRC, S32=S32, S33=S33)
(OUT / 'REP1_RESULTS.json').write_text(json.dumps(RES, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
print(json.dumps(chk, ensure_ascii=False))
