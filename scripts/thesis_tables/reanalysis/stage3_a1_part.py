# A1 (32B S5h 사후 추가 실험) 분석 — CRITERIA_STAGE3.md 2절. reanalysis_stage3.py 안에서 exec로 실행된다(전역 U, RUNDIR, P0, TASKS, rates, comparisons, write_csv, valid, sha, jl 사용).
import base64, statistics
A1 = {}
S32PLAN = json.loads((S32 / 'EXPERIMENT_PLAN_S5H.json').read_text(encoding='utf-8'))
A1['plan_sha256'] = sha(S32 / 'EXPERIMENT_PLAN_S5H.json')
assert A1['plan_sha256'] == (S32 / 'EXPERIMENT_PLAN_S5H.sha256').read_text().strip()
C4 = ['S0a', 'S2h', 'S4h', 'S5h']
# 2.1 지표와 검정 (40과제 본문, 48과제 민감도)
a1_rates = rates('32B', P0['32B'], (1,), '40과제', conds=C4) + rates('32B', TASKS, (1,), '48과제(민감도)', conds=C4)
a1_comp = [r for r in comparisons('32B', P0['32B'], (1,), '40과제') + comparisons('32B', TASKS, (1,), '48과제(민감도)')]
write_csv('A1_rates.csv', a1_rates); write_csv('A1_comparisons.csv', a1_comp)
# 2.2 비용
FIELDS = ['responses', 'input_tokens', 'output_tokens', 'elapsed', 'executed']
cost_rows = []
for scope, tasks in (('40과제', P0['32B']), ('48과제', TASKS)):
    for s in C4:
        for md in ('P1', 'P2'):
            us = [unit('32B', s, md, t, 1) for t in tasks]; vs = [u for u in us if valid(u)]
            row = dict(scope=scope, condition=s, mode=md, valid_units=len(vs), invalid_units=len(us) - len(vs))
            for f in FIELDS:
                xs = [u['cost'][f] for u in vs]
                row[f + '_sum'] = round(sum(xs), 2); row[f + '_mean'] = sum(xs) / len(xs) if xs else None; row[f + '_median'] = statistics.median(xs) if xs else None
            cost_rows.append(row)
        # 모드 합
    for s in C4:
        rs = [r for r in cost_rows if r['scope'] == scope and r['condition'] == s]
        row = dict(scope=scope, condition=s, mode='P1+P2', valid_units=sum(r['valid_units'] for r in rs), invalid_units=sum(r['invalid_units'] for r in rs))
        for f in FIELDS:
            row[f + '_sum'] = round(sum(r[f + '_sum'] for r in rs), 2)
            row[f + '_mean'] = row[f + '_sum'] / row['valid_units'] if row['valid_units'] else None; row[f + '_median'] = None
        cost_rows.append(row)
diff_rows = []
for scope in ('40과제', '48과제'):
    for md in ('P1', 'P2', 'P1+P2'):
        a = next(r for r in cost_rows if r['scope'] == scope and r['condition'] == 'S5h' and r['mode'] == md)
        b = next(r for r in cost_rows if r['scope'] == scope and r['condition'] == 'S2h' and r['mode'] == md)
        diff_rows.append(dict(scope=scope, mode=md, **{f + '_S5h_minus_S2h': round(a[f + '_sum'] - b[f + '_sum'], 2) for f in FIELDS},
                              **{f + '_ratio_S5h_over_S2h': (a[f + '_sum'] / b[f + '_sum']) if b[f + '_sum'] else None for f in FIELDS}))
write_csv('A1_cost.csv', cost_rows); write_csv('A1_cost_diff_S5h_vs_S2h.csv', diff_rows)
# 2.3 S5h 고유 기록
term = []
for scope, tasks in (('40과제', P0['32B']), ('48과제', TASKS)):
    for md in ('P1', 'P2'):
        vs = [unit('32B', 'S5h', md, t, 1) for t in tasks]; vs = [u for u in vs if valid(u)]
        tt = [u for u in vs if u.get('harness_terminated')]
        term.append(dict(scope=scope, mode=md, valid_units=len(vs), harness_terminated=len(tt), terminated_official_pass=sum(u['official_pass'] for u in tt),
                         official_pass=sum(u['official_pass'] for u in vs), pass_not_terminated=sum(u['official_pass'] for u in vs if not u.get('harness_terminated')),
                         terminated_tasks=' '.join(u['task_id'][-3:] for u in tt)))
write_csv('A1_s5h_termination.csv', term)
# 2.4 실행 무결성
ex = json.loads((S32 / 'ANALYSIS_UNITS_S5H_32B.json').read_text(encoding='utf-8'))
post = json.loads((S32 / 'POST_RUN_INTEGRITY.json').read_text(encoding='utf-8'))
st = json.loads((S32 / 'RUN_STATE_main.json').read_text(encoding='utf-8'))
s5 = [u for u in ex['units']]
runs = {k: json.loads((d / 'RUN.json').read_text(encoding='utf-8')) for k, d in RUNDIR['32B'].items() if k[0] == 'S5h'}
first_same_json = first_same_bytes = 0; first_rows = []
for (s, md, t, r), d in sorted(RUNDIR['32B'].items()):
    if s != 'S5h': continue
    ref = R / 'confirm_c1_32b_20261116' / 'S2h' / md / 'rep1' / 'runs' / t
    def first(p):
        w = jl(p / 'wire_requests.jsonl'); w0 = min(w, key=lambda x: (x['request_index'], x['wire_index'])); return w0
    a, b = first(d), first(ref)
    sj = json.loads(base64.b64decode(a['body_base64'])) == json.loads(base64.b64decode(b['body_base64'])); sb = a['body_sha256'] == b['body_sha256']
    first_same_json += sj; first_same_bytes += sb
    first_rows.append(dict(mode=md, task_id=t, same_json=sj, same_bytes=sb, s5h_sha256=a['body_sha256'], s2h_sha256=b['body_sha256']))
write_csv('A1_first_request_identity.csv', first_rows)
wu = jl(S32 / 'WARMUP_LOG.jsonl')
A1['integrity'] = dict(
    run_state_status=st['status'], completed=len(st.get('completed', [])),
    outcomes=dict(Counter(u['outcome'] for u in s5)), echo_flag=sum(bool(u['echo_flag']) for u in s5), timeout_flag=sum(bool(u['timeout_flag']) for u in s5),
    post_run_recheck_failures=len(post['recheck_failure_units']), post_run_source_hash_mismatches=len(post['source_hash_mismatches']),
    run_json_model_ok=all(r['model'] == 'qwen2.5:32b' for r in runs.values()), run_json_digest_ok=all(r['model_digest'] == S32PLAN['model_digest'] for r in runs.values()),
    run_json_plan_sha_ok=all(r['plan_sha256'] == A1['plan_sha256'] for r in runs.values()), run_json_count=len(runs),
    judge_model_calls=sum(r.get('judge_model_calls', 0) for r in runs.values()),
    warmup=[dict(purpose=w['purpose'], ok=w['ok'], load_seconds=w.get('load_seconds'), context_length=(w.get('ps_after') or {}).get('context_length')) for w in wu],
    first_request_same_json=first_same_json, first_request_same_bytes=first_same_bytes, first_request_total=len(first_rows),
    started_at=min(r['started_at'] for r in runs.values()), finished_at=max(r['finished_at'] for r in runs.values()))
A1.update(rates=a1_rates, comparisons=a1_comp, cost=cost_rows, cost_diff=diff_rows, termination=term)
RES['A1'] = A1
print('A1 integrity', A1['integrity'])
