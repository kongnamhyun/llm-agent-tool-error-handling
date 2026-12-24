"""C1 재분석 3단계: 1단계(reanalysis_stage1.py) 복사본에 32B S5h(사후 추가 실험)를 더한다 (CRITERIA_STAGE1.md + CRITERIA_STAGE3.md, 둘 다 집계 전 고정).
1단계와 다른 점: 32B 원천에 S5h 추가, Holm 묶음 "32B S5h 사후 (2개)" 추가, 32B S5h 유효 단위는 outcome OK만, B2·B3 표는 *_with32BS5h.csv로 쓰고
B1·B4·B5·B6·B7 표는 쓰지 않고 1단계 파일과 같은지 확인만 한다, A1 표(tables/A1_*.csv) 추가. 읽기 전용, 모델 호출 없음.
실행: python3 -B reanalysis_stage3.py"""
import csv, hashlib, json, math, re, sys, os
from collections import Counter, defaultdict
from pathlib import Path
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
R = Path('<DATA_DIR>')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(OUT / 'CRITERIA_STAGE1.md') == (OUT / 'CRITERIA_STAGE1.sha256').read_text().split()[0], 'criteria changed'
assert sha(OUT / 'CRITERIA_STAGE3.md') == (OUT / 'CRITERIA_STAGE3.sha256').read_text().split()[0], 'criteria 3 changed'
S32 = R / 's5h_posthoc_c1_32b_20261201'
jl = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()] if Path(p).exists() else []
SOURCES = {}
def load(p):
    SOURCES[str(p)] = sha(p); return json.loads(Path(p).read_text(encoding='utf-8'))

# ---------------- 0. 공통 ----------------
EXP = {  # model -> [(units json, run root)]
    '14B': [(R / 'main_c1_14b_20261113/ANALYSIS_UNITS_20261116.json', R / 'main_c1_14b_20261113'),
            (R / 'strongrule_c1_14b_20261123/ANALYSIS_UNITS_S5H.json', R / 'strongrule_c1_14b_20261123')],
    '32B': [(R / 'confirm_c1_32b_20261116/ANALYSIS_UNITS_32B.json', R / 'confirm_c1_32b_20261116'),
            (S32 / 'ANALYSIS_UNITS_S5H_32B.json', S32)],   # 3단계: 32B S5h 사후 추가
    'GLM': [(R / 'model2_glm47flash_20261125/ANALYSIS_UNITS_GLM.json', R / 'model2_glm47flash_20261125/main'),
            (R / 'model2_glm47flash_20261125/s5h_posthoc/ANALYSIS_UNITS_GLM_S5H.json', R / 'model2_glm47flash_20261125/s5h_posthoc/main')],
    'Nemotron': [(R / 'model2_nemotron3nano_20261126/ANALYSIS_UNITS_NEMO.json', R / 'model2_nemotron3nano_20261126/main')],
}
MODELS = list(EXP)
REPS = {'14B': (1, 2, 3), '32B': (1,), 'GLM': (1,), 'Nemotron': (1,)}
PLAN = load(R / 'main_c1_14b_20261113/EXPERIMENT_PLAN.json')
TASKS = list(PLAN['task_order']); TSET = set(TASKS)
PT = {t['task_id']: t for t in PLAN['tasks']}
for t in PT.values():
    for k in ('', 'P1_', 'P2_'):
        assert sha(t[k + 'path']) == t[k + 'sha256'], t['task_id']
S5H32_KEYS = set()   # 3단계: 32B S5h 단위는 outcome OK만 유효(계획 analysis.unit_outcome)
valid = lambda u: u is not None and (u['outcome'] == 'OK' or (bool(u.get('echo_flag')) and id(u) not in S5H32_KEYS))

U = {}      # model -> {(phase,strategy,mode,task,rep): unit}
RUNDIR = {}  # model -> {(strategy,mode,task,rep): dir}
for m, lst in EXP.items():
    U[m] = {}; RUNDIR[m] = {}
    for uf, root in lst:
        for u in load(uf)['units']:
            k = (u['phase'], u['strategy'], u['mode'], u['task_id'], u['rep']); assert k not in U[m]; U[m][k] = u
            if m == '32B' and u['strategy'] == 'S5h': S5H32_KEYS.add(id(u))
        for rj in root.rglob('RUN.json'):
            rel = rj.relative_to(root).parts
            if any(p.startswith(('mock', 'trial')) or p == 's5h_posthoc' for p in rel): continue
            r = json.loads(rj.read_text(encoding='utf-8'))
            if r.get('phase') != 'main' or r['task_id'] not in TSET: continue
            k = (r['strategy'], r['perturbation_mode'], r['task_id'], r['rep']); assert k not in RUNDIR[m], k
            RUNDIR[m][k] = rj.parent
    mk = {k[1:] for k in U[m] if k[0] == 'main'}
    assert mk == set(RUNDIR[m]), (m, len(mk), len(RUNDIR[m]))
unit = lambda m, s, md, t, r: U[m].get(('main', s, md, t, r))
CONDS_RUN = {m: sorted({k[1] for k in U[m] if k[0] == 'main'}) for m in MODELS}

def p0_set(m, reps):
    out = []
    for t in TASKS:
        us = [U[m].get(('P0_baseline', 'S0a', 'P0', t, r)) for r in reps]; us = [u for u in us if valid(u)]
        if len(reps) == 3:
            if len(us) >= 2 and sum(u['official_pass'] for u in us) >= 2: out.append(t)
        elif us and us[0]['official_pass']: out.append(t)
    return out
P0 = {'14B': p0_set('14B', (1, 2, 3)), '32B': p0_set('32B', (1,)), 'GLM': p0_set('GLM', (1,)), 'Nemotron': p0_set('Nemotron', (1,))}
P0_14B_R1 = p0_set('14B', (1,))
assert [len(P0[m]) for m in MODELS] == [33, 40, 32, 22], [len(P0[m]) for m in MODELS]

def rep_val(m, s, metric, t, r, reach=False):
    """단위 수준 값. None = 결측(또는 오류 도달 요건 미충족)."""
    p1, p2 = unit(m, s, 'P1', t, r), unit(m, s, 'P2', t, r)
    hit = lambda u: bool(u['metrics_row'].get('hit'))
    if metric in ('P1', 'P2'):
        u = p1 if metric == 'P1' else p2
        if not valid(u) or (reach and not hit(u)): return None
        return bool(u['official_pass'])
    if not (valid(p1) and valid(p2)) or (reach and not (hit(p1) and hit(p2))): return None
    return bool(p1['official_pass'] and p2['official_pass'])

def task_val(m, s, metric, t, reps, reach=False):
    vals = [v for v in (rep_val(m, s, metric, t, r, reach) for r in reps) if v is not None]
    if len(reps) == 3: return (sum(vals) >= 2) if len(vals) >= 2 else None
    return vals[0] if vals else None

def wilson(k, n, z=1.959964):
    if n == 0: return (None, None)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))
def mcnemar(b, c):
    n = b + c
    if n == 0: return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)
def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0.0] * len(ps); run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i])); adj[i] = run
    return adj
FAMILIES = {
    '14B': [('14B 본 실험 (8개)', [('S3h', 'S0a'), ('S4h', 'S0a'), ('S1h', 'S0a'), ('S2h', 'S0a'), ('S1', 'S0b'), ('S2', 'S0b'), ('S3', 'S0b'), ('S4', 'S0b')]),
            ('14B S5h (2개)', [('S5h', 'S2h'), ('S5h', 'S0a')])],
    '32B': [('32B (2개)', [('S2h', 'S0a'), ('S4h', 'S0a')]), ('32B S5h 사후 (2개)', [('S5h', 'S0a'), ('S5h', 'S2h')])],
    'GLM': [('GLM 본 실험 (2개)', [('S2h', 'S0a'), ('S4h', 'S0a')]), ('GLM S5h 사후 (2개)', [('S5h', 'S0a'), ('S5h', 'S2h')])],
    'Nemotron': [('Nemotron (4개)', [('S2h', 'S0a'), ('S4h', 'S0a'), ('S5h', 'S0a'), ('S5h', 'S2h')])],
}
METRICS = ['disc', 'P1', 'P2']
MAINC = ['S0a', 'S2h', 'S4h', 'S5h']

def rates(m, tasks, reps, label, reach=False, conds=None):
    rows = []
    for s in (conds or [c for c in CONDS_RUN[m]]):
        for met in METRICS:
            v = [task_val(m, s, met, t, reps, reach) for t in tasks]; nn = [x for x in v if x is not None]; k = sum(nn)
            lo, hi = wilson(k, len(nn))
            rows.append(dict(analysis=label, model=m, condition=s, metric=met, successes=k, n=len(nn), excluded=len(v) - len(nn),
                             rate=k / len(nn) if nn else None, wilson_lo=lo, wilson_hi=hi))
    return rows
def comparisons(m, tasks, reps, label, reach=False):
    out = []
    for fam, pairs in FAMILIES[m]:
        for met in METRICS:
            rows = []
            for a, b0 in pairs:
                va = {t: task_val(m, a, met, t, reps, reach) for t in tasks}; vb = {t: task_val(m, b0, met, t, reps, reach) for t in tasks}
                both = [t for t in tasks if va[t] is not None and vb[t] is not None]
                b = sum(1 for t in both if va[t] and not vb[t]); c = sum(1 for t in both if vb[t] and not va[t])
                rows.append(dict(analysis=label, model=m, family=fam, metric=met, condition=a, control=b0, n_pairs=len(both), b=b, c=c,
                                 succ_condition=sum(va[t] for t in both), succ_control=sum(vb[t] for t in both), p_exact=mcnemar(b, c),
                                 pair_tasks=' '.join(t[-3:] for t in both)))
            for r, ph in zip(rows, holm([r['p_exact'] for r in rows])): r['p_holm'] = ph
            out += rows
    return out

STAGE1_SAME = {}
def write_csv(name, rows):
    import io
    (OUT / 'tables').mkdir(exist_ok=True)
    stage1_check = not name.startswith(('B2_', 'B3_', 'A1_'))
    if name.startswith(('B2_', 'B3_')): name = name.replace('.csv', '_with32BS5h.csv')
    keys = []
    for r in rows:
        for k in r:
            if k not in keys: keys.append(k)
    f = io.StringIO(newline='')
    if True:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
        for r in rows:
            w.writerow({k: ('' if r.get(k) is None else f'{r[k]:.6g}' if isinstance(r.get(k), float) else
                            ' '.join(map(str, r[k])) if isinstance(r.get(k), (list, tuple)) else r[k]) for k in keys})
    text = f.getvalue()
    if stage1_check:
        STAGE1_SAME[name] = (OUT / 'tables' / name).read_text(encoding='utf-8', newline='') == text; return
    assert not (OUT / 'tables' / name).exists(), name
    (OUT / 'tables' / name).write_text(text, encoding='utf-8', newline='')
RES = {}

# ---------------- B1 ----------------
idx = load(R / 'p0_pilot_20261111/PUBLIC_C1_PAIR_INDEX.json')
sel = load(R / 'strategies_v2_20261112/MAIN_TASK_SELECTION.json')
ALL100 = idx['paired_ids']; assert len(ALL100) == 100
local = defaultdict(dict)   # task -> mode -> path (one content hash per task/mode)
for t in PT.values():
    for md, k in (('P0', 'path'), ('P1', 'P1_path'), ('P2', 'P2_path')): local[t['task_id']][md] = Path(t[k])
stage_use = defaultdict(set)
for top in sorted(os.listdir(R)):
    d = R / top
    if not d.is_dir() or top == '.venv': continue
    mdate = re.search(r'_(\d{8})$', top)
    pre_main = top == 'ToolMaze' or (mdate and mdate.group(1) <= '20261112')
    for dp, dn, fn in os.walk(d):
        dn[:] = [x for x in dn if x != '.venv']
        for n in dn + fn:
            mm = re.match(r'(C1_task_\d{3})(?:_(P[012])\.json)?$', n)
            if not mm or mm.group(1) in TSET: continue
            if pre_main: stage_use[mm.group(1)].add(top)
            if mm.group(2):
                p = Path(dp, n); h = sha(p)
                prev = local[mm.group(1)].get(mm.group(2))
                if prev is None: local[mm.group(1)][mm.group(2)] = p
                else: assert sha(prev) == h, ('different content', p, prev)
def victim(p):
    if p is None: return ''
    d = json.loads(Path(p).read_text(encoding='utf-8'))
    err = [f"{s['tool_name']}(step {s['step']})" for s in d['execution_trace'] if s.get('status') == 'error']
    return ' | '.join(err)
b1 = []; excl = set(sel['excluded_ids'])
for t in ALL100:
    f = local.get(t, {}); row = dict(task_id=t, local_files='/'.join(k for k in ('P0', 'P1', 'P2') if k in f) or '로컬 미보유')
    if 'P0' in f:
        d0 = json.loads(f['P0'].read_text(encoding='utf-8'))
        row.update(domains=' | '.join(d0['domains']), n_domains=len(d0['domains']), description=d0['task_description'],
                   gold_tool_order=' > '.join(c['tool_name'] for c in d0['expected_result']['tool_calls']),
                   victim_P1=victim(f.get('P1')), victim_P2=victim(f.get('P2')))
    else:
        row.update(domains='로컬 미보유', n_domains=None, description='로컬 미보유', gold_tool_order='로컬 미보유', victim_P1='로컬 미보유', victim_P2='로컬 미보유')
    row['in_main'] = t in TSET
    if t in TSET: row['exclusion_reason'] = ''
    elif t in excl:
        row['exclusion_reason'] = ('선정 규칙 제외 목록(MAIN_TASK_SELECTION.json excluded_ids). 본 실험 고정 전 사용 단계: ' +
                                   ', '.join(sorted(stage_use.get(t, []))))
    else:
        assert int(t[-3:]) > 78
        row['exclusion_reason'] = '미검토: 선정 규칙(031 이후 오름차순 앞 48건)이 C1_task_078에서 채워짐(last_reviewed_id=C1_task_078)'
    b1.append(row)
for r in b1:
    if r['task_id'] in TSET:
        assert r['victim_P1'].split('(')[0] == PT[r['task_id']]['P1_victims'][0]['tool'] and r['victim_P2'].split('(')[0] == PT[r['task_id']]['P2_victim']['tool']
write_csv('B1_tasks_100.csv', b1)
def dom_count(rows):
    c = Counter(); nd = Counter()
    for r in rows:
        if r['n_domains'] is None: continue
        nd[r['n_domains']] += 1
        for d in r['domains'].split(' | '): c[d] += 1
    return c, nd
c48, nd48 = dom_count([r for r in b1 if r['in_main']]); call, ndall = dom_count(b1)
n_local = sum(r['n_domains'] is not None for r in b1)
doms = sorted(set(call) | set(c48), key=lambda d: (-call[d], d))
b1d = [dict(domain=d, main48=c48[d], local_of_100=call[d]) for d in doms]
b1d += [dict(domain=f'(과제당 도메인 수 {k})', main48=nd48[k], local_of_100=ndall[k]) for k in sorted(ndall)]
b1d += [dict(domain='(도메인 확인 가능 과제 수)', main48=48, local_of_100=n_local), dict(domain='(로컬 미보유 과제 수)', main48=0, local_of_100=100 - n_local)]
write_csv('B1_domain_counts.csv', b1d)
RES['B1'] = dict(n_local=n_local, missing=[r['task_id'] for r in b1 if r['n_domains'] is None], domain_main48=dict(c48), domain_local=dict(call),
                 ndom_main48=dict(nd48), ndom_local=dict(ndall))

# ---------------- B5 / B6 ----------------
def args_of(a):
    if isinstance(a, dict): return a
    try: return json.loads(a)
    except Exception: return ('UNPARSED', a)
def first_action(d, mode):
    ex = jl(d / 'executed.jsonl'); pr = {p['request_index']: p for p in jl(d / 'proposals.jsonl')}
    pert = [e for e in ex if e.get('perturbation_status') == 'perturbed']
    hr_err = [h for h in jl(d / 'harness_retries.jsonl') if h.get('is_error')]
    if mode == 'B5':
        cnt = Counter(e['request_index'] for e in pert)
        evs = [i for i in sorted(cnt) if cnt[i] >= 2]
        if not evs:   # 주입 오류의 재시도 실패 없음 (주입 외 오류의 재시도 실패만 있으면 따로 표시)
            return dict(event=False, non_injected_retry_fail=bool(hr_err))
        assert hr_err, d
        i = evs[0]; e0 = [e for e in pert if e['request_index'] == i][0]
    else:
        assert not hr_err, d
        if not pert: return dict(event=False)
        e0 = pert[0]; i = e0['request_index']
    nxt = pr.get(i + 1); run = json.loads((d / 'RUN.json').read_text(encoding='utf-8'))
    base = dict(event=True, event_request=i, failed_tool=e0['name'], stop_reason=run.get('stop_reason'))
    if nxt is None: return dict(base, kind='other', sub='다음 응답 없음', detail=str(run.get('stop_reason')))
    if nxt['count'] == 0:
        rs = [r for r in jl(d / 'responses.jsonl') if r['request_index'] == i + 1]
        txt = (rs[-1]['response']['choices'][0]['message'].get('content') or '') if rs else ''
        if txt.strip(): return dict(base, kind='stop_report', sub='', detail=txt[:300])
        return dict(base, kind='other', sub='빈 응답', detail='')
    c = nxt['calls'][0]
    if c['name'] != e0['name']: return dict(base, kind='other_tool', sub='', detail=c['name'])
    if args_of(c['arguments']) == e0['arguments']: return dict(base, kind='same_call', sub='', detail=c['name'])
    return dict(base, kind='other', sub='같은 도구·다른 인자', detail=c['name'])
LET = {'B5': {'stop_report': '(a) 중단·보고', 'other_tool': '(b) 다른 도구 호출', 'same_call': '(c) 같은 호출 재시도', 'other': '(d) 기타'},
       'B6': {'same_call': '(a) 같은 호출 재시도', 'stop_report': '(b) 중단·보고', 'other_tool': '(c) 다른 도구 호출', 'other': '(d) 기타'}}
beh_units = []; beh_sum = []
for item, conds, modes in (('B5', ['S2h'], ['P2']), ('B6', ['S0a', 'S4h'], ['P1', 'P2'])):
    for m in MODELS:
        for s in conds:
            if s not in CONDS_RUN[m]: continue
            for md in modes:
                for scope, tasks in (('48과제', TASKS), ('분석 과제', P0[m])):
                    cnt = Counter(); nvalid = ninvalid = 0
                    for t in tasks:
                        for r in REPS[m]:
                            u = unit(m, s, md, t, r)
                            if not valid(u): ninvalid += 1; continue
                            nvalid += 1
                            fa = first_action(RUNDIR[m][(s, md, t, r)], item)
                            key = LET[item][fa['kind']] if fa['event'] else '사건 없음'
                            cnt[key] += 1
                            if fa['event'] and fa['kind'] == 'other': cnt['(d) 하위: ' + fa['sub']] += 1
                            if fa.get('non_injected_retry_fail'): cnt['사건 없음 중 주입 외 오류의 재시도 실패만 있음'] += 1
                            if scope == '48과제':
                                beh_units.append(dict(item=item, model=m, condition=s, mode=md, task_id=t, rep=r, in_analysis_set=t in P0[m],
                                                      event=fa['event'], category=key, sub=fa.get('sub', ''), failed_tool=fa.get('failed_tool', ''),
                                                      event_request=fa.get('event_request'), first_action_detail=fa.get('detail', ''),
                                                      stop_reason=fa.get('stop_reason', ''), official_pass=u['official_pass']))
                    ev = nvalid - cnt['사건 없음']
                    row = dict(item=item, model=m, condition=s, mode=md, scope=scope, valid_units=nvalid, invalid_units=ninvalid, event_units=ev)
                    for k in LET[item].values(): row[k] = cnt[k]
                    row['사건 없음'] = cnt['사건 없음']
                    for k in sorted(x for x in cnt if x.startswith(('(d) 하위', '사건 없음 중'))): row[k] = cnt[k]
                    beh_sum.append(row)
write_csv('B5_B6_behavior_units.csv', beh_units)
write_csv('B5_s2h_p2_after_retry_fail.csv', [r for r in beh_sum if r['item'] == 'B5'])
write_csv('B6_s0a_s4h_first_error.csv', [r for r in beh_sum if r['item'] == 'B6'])
RES['B5_B6'] = beh_sum

# ---------------- B7 ----------------
cu = {(r['model'], r['condition'], r['mode'], r['task_id'], int(r['rep'])): r for r in csv.DictReader(open(R / 'thesis_checks_2_20261124/c_units.csv', encoding='utf-8'))}
SOURCES[str(R / 'thesis_checks_2_20261124/c_units.csv')] = sha(R / 'thesis_checks_2_20261124/c_units.csv')
LOCN = {'1': '1 (이전)', '2': '2 (재시도 과정)', '3': '3 (이후)'}
b7 = []
fail7 = [t for t in P0['14B'] if task_val('14B', 'S0a', 'P2', t, (1, 2, 3)) is False]
for t in fail7:
    for r in (1, 2, 3):
        u = unit('14B', 'S0a', 'P2', t, r); c = cu[('14B', 'S0a', 'P2', t, r)]
        assert (c['failure_reason'] or None) == (u['failure_reason'] or None), (t, r)
        b7.append(dict(task_id=t, rep=r, outcome=u['outcome'], official_pass=u['official_pass'], failure_reason=u['failure_reason'],
                       error_reached_hit=u['metrics_row'].get('hit'), location=LOCN.get(c['location'], c['location']), detail=c['detail'],
                       stop_reason=c['stop_reason']))
write_csv('B7_14b_s0a_p2_fail7.csv', b7)
RES['B7'] = dict(tasks=fail7, rows=b7)

# ---------------- B4 ----------------
ALLC14 = CONDS_RUN['14B']
b4_rates = (rates('14B', P0['14B'], (1, 2, 3), '(i) 3회 다수결·33과제', conds=ALLC14) +
            rates('14B', P0_14B_R1, (1,), '(ii) 1회차·1회 기준 P0', conds=ALLC14) +
            rates('14B', P0['14B'], (1,), '(iii) 참고: 1회차·33과제', conds=ALLC14))
b4_comp = (comparisons('14B', P0['14B'], (1, 2, 3), '(i) 3회 다수결·33과제') + comparisons('14B', P0_14B_R1, (1,), '(ii) 1회차·1회 기준 P0') +
           comparisons('14B', P0['14B'], (1,), '(iii) 참고: 1회차·33과제'))
write_csv('B4_14b_rep1_rates.csv', b4_rates); write_csv('B4_14b_rep1_comparisons.csv', b4_comp)
write_csv('B4_p0_sets.csv', [dict(set='14B 3회 다수결', n=len(P0['14B']), tasks=[t[-3:] for t in P0['14B']]),
                             dict(set='14B 1회차', n=len(P0_14B_R1), tasks=[t[-3:] for t in P0_14B_R1]),
                             dict(set='1회차에만', n=len(set(P0_14B_R1) - set(P0['14B'])), tasks=sorted(t[-3:] for t in set(P0_14B_R1) - set(P0['14B']))),
                             dict(set='3회 다수결에만', n=len(set(P0['14B']) - set(P0_14B_R1)), tasks=sorted(t[-3:] for t in set(P0['14B']) - set(P0_14B_R1)))])
RES['B4'] = dict(p0_rep1=P0_14B_R1, p0_major=P0['14B'], rates=b4_rates, comparisons=b4_comp)

# ---------------- B2 ----------------
hit_vs_log = Counter()
for m in MODELS:
    for (s, md, t, r), d in RUNDIR[m].items():
        u = unit(m, s, md, t, r)
        log = any(e.get('perturbation_status') == 'perturbed' for e in jl(d / 'executed.jsonl'))
        hit_vs_log['match' if bool(u['metrics_row'].get('hit')) == log else 'mismatch'] += 1
b2_units = []
for m in MODELS:
    for scope, tasks in (('분석 과제', P0[m]), ('48과제', TASKS)):
        for s in CONDS_RUN[m]:
            for md in ('P1', 'P2'):
                us = [unit(m, s, md, t, r) for t in tasks for r in REPS[m]]; vs = [u for u in us if valid(u)]
                reach = [u for u in vs if u['metrics_row'].get('hit')]
                b2_units.append(dict(model=m, scope=scope, condition=s, mode=md, valid_units=len(vs), invalid_units=len(us) - len(vs),
                                     reached=len(reach), pass_among_reached=sum(u['official_pass'] for u in reach),
                                     official_pass_all=sum(u['official_pass'] for u in vs),
                                     pass_not_reached=sum(u['official_pass'] for u in vs if not u['metrics_row'].get('hit'))))
write_csv('B2_reach_units.csv', b2_units)
b2_rates = []; b2_comp = []
for m in MODELS:
    b2_rates += rates(m, P0[m], REPS[m], '보조 분석(오류 도달 기준)', reach=True) + rates(m, P0[m], REPS[m], '기존 공식', reach=False)
    b2_comp += comparisons(m, P0[m], REPS[m], '보조 분석(오류 도달 기준)', reach=True) + comparisons(m, P0[m], REPS[m], '기존 공식', reach=False)
write_csv('B2_reach_task_rates.csv', b2_rates); write_csv('B2_reach_comparisons.csv', b2_comp)
RES['B2'] = dict(hit_vs_executed_log=dict(hit_vs_log), units=b2_units, rates=b2_rates, comparisons=b2_comp)

# ---------------- B3 ----------------
C18 = sorted(set.intersection(*(set(P0[m]) for m in MODELS)))
C1R = sorted(set(P0_14B_R1) & set(P0['32B']) & set(P0['GLM']) & set(P0['Nemotron']))
b3_rates = []; b3_comp = []
for m in MODELS:
    variants = [('14B 1회차', (1,)), ('14B 3회 다수결', (1, 2, 3))] if m == '14B' else [(m + ' rep1', (1,))]
    for lab, reps in variants:
        conds = [c for c in MAINC if c in CONDS_RUN[m]] if m != '14B' else ALLC14
        b3_rates += rates(m, C1R, reps, lab, conds=conds); b3_comp += comparisons(m, C1R, reps, lab)
write_csv('B3_common_sets.csv', [dict(set=k, n=len(v), tasks=[t[-3:] for t in v]) for k, v in
                                 [('14B 1회 기준 P0', P0_14B_R1), ('32B', P0['32B']), ('GLM', P0['GLM']), ('Nemotron', P0['Nemotron']),
                                  ('공통(14B 1회 기준) C1r', C1R), ('기존 공통(14B 3회 다수결) 18', C18),
                                  ('C1r에만', sorted(set(C1R) - set(C18))), ('기존 18에만', sorted(set(C18) - set(C1R)))]])
write_csv('B3_common_rates.csv', b3_rates); write_csv('B3_common_comparisons.csv', b3_comp)
b3_pt = []
for m in MODELS:
    for lab, reps in ([('14B 1회차', (1,)), ('14B 3회 다수결', (1, 2, 3))] if m == '14B' else [(m + ' rep1', (1,))]):
        for s in [c for c in MAINC if c in CONDS_RUN[m]]:
            for t in C1R: b3_pt.append(dict(analysis=lab, model=m, condition=s, task_id=t, **{k: task_val(m, s, k, t, reps) for k in METRICS}))
write_csv('B3_common_per_task.csv', b3_pt)
RES['B3'] = dict(common_rep1=C1R, common_prev18=C18, rates=b3_rates, comparisons=b3_comp)

RES['meta'] = dict(criteria_sha256=sha(OUT / 'CRITERIA_STAGE1.md'), criteria3_sha256=sha(OUT / 'CRITERIA_STAGE3.md'), a1_part_sha256=sha(OUT / 'stage3_a1_part.py'), script_sha256=sha(__file__), sources=SOURCES, p0_sets={**P0, '14B_rep1': P0_14B_R1})
exec(open(OUT / 'stage3_a1_part.py', encoding='utf-8').read())
RES['stage1_tables_identical'] = STAGE1_SAME
(OUT / 'STAGE3_RESULTS.json').write_text(json.dumps(RES, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
print('P0', {m: len(v) for m, v in P0.items()}, '14B rep1', len(P0_14B_R1))
print('B1 local', n_local, 'B7', fail7)
print('hit vs log', dict(hit_vs_log))
print('stage1 identical', STAGE1_SAME)
print('C1r', len(C1R), [t[-3:] for t in C1R]); print('C18', len(C18))
