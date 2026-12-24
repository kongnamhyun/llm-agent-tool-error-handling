"""Additional analysis (2026-11-16), read-only on the finished 14B main experiment. No model call, no network, no rerun.
a. P2, primary set (33 tasks), S0a / S1h / S2h: the model's action in the response right after the first victim error was delivered
   (S1h/S2h: the delivered message is the last auto-retry error + harness note; S0a: the raw first error). Action labels are the frozen
   aux definitions (aux_metrics_reference.classify_next via ANALYSIS_UNITS_20261116.json 'next_action'). Paired by (task, rep).
b. P0 majority-FAIL tasks (15) vs primary-set tasks (33): number of required tools / steps, data-dependent steps (rule DEP_RULE below,
   computed from the P0 task JSON only), and official P0 failure reasons broken down per missing tool from the unit's CALL_LEDGER.
Writes ADDITIONAL_ANALYSIS_20261116.json and ADDITIONAL_ANALYSIS_20261116.md only."""
import json
import statistics
from collections import Counter,defaultdict
from pathlib import Path
from support import OUT,read,save,now,sha,jsonl,plan,install_guard

DEP_RULE=('step k (k>=2) is data-dependent if one of its argument leaf values (string of length>=3 or a number other than 0/1/True/False) '
          'equals a leaf value of the output of an earlier step, or (strings of length>=6) occurs inside an earlier output string, and the value '
          'does not occur in the user_input text. Dependency depth = longest chain of such links (a step with no link has depth 1).')
STOP=['중단']
NO_CALL=['중단','무시하고 진행(최종 답변)','진행(최종 답변, 전달 결과 성공)','빈 응답','응답 없음']

def leaves(x):
    if isinstance(x,dict):
        for v in x.values():yield from leaves(v)
    elif isinstance(x,list):
        for v in x:yield from leaves(v)
    else:yield x

def usable(v):
    if isinstance(v,bool) or v is None:return False
    if isinstance(v,(int,float)):return v not in (0,1)
    return isinstance(v,str) and len(v)>=3

def dependency(task):
    ui=str(task['user_input']);steps=task['execution_trace'];depth=[];dep=[]
    for k,s in enumerate(steps):
        links=set()
        for v in leaves(s.get('arguments',{})):
            if not usable(v) or str(v) in ui:continue
            for j in range(k):
                outs=list(leaves(steps[j].get('output',{})))
                if any(v==o for o in outs) or (isinstance(v,str) and len(v)>=6 and any(isinstance(o,str) and v in o for o in outs)):links.add(j)
        dep.append(sorted(links));depth.append(1+max((depth[j] for j in links),default=0))
    return dict(steps=len(steps),dependent_steps=sum(bool(l) for l in dep),depth=max(depth) if depth else 0,links={i+1:[j+1 for j in l] for i,l in enumerate(dep) if l})

def describe(xs):
    return dict(n=len(xs),mean=round(statistics.mean(xs),2),median=statistics.median(xs),min=min(xs),max=max(xs),dist=dict(sorted(Counter(xs).items())))

def missing_breakdown(dd,missing):
    led=read(dd/'CALL_LEDGER.json');out={}
    for t in missing:
        rows=[r for r in led if r['name']==t and r.get('origin')=='model_proposal']
        if not rows:out[t]='미제안(never proposed)'
        elif not any(r.get('executed') for r in rows):out[t]='제안했으나 미실행(not first position)'
        elif any(r.get('tool_validation_error') for r in rows if r.get('executed')):out[t]='실행·검증 오류(validation error)'
        else:out[t]='실행·기타 오류(other error)'
    return out

def main():
    install_guard(None)
    d=plan();A=read(OUT/'ANALYSIS_UNITS_20261116.json');U=A['units'];E={t['task_id']:t for t in d['tasks']}
    p0=Counter(u['task_id'] for u in U if u['phase']=='P0_baseline' and u['official_pass'])
    primary=sorted(t for t in d['task_order'] if p0[t]>=2);fail=sorted(t for t in d['task_order'] if p0[t]<2)
    assert len(primary)==33 and len(fail)==15
    # ---------- a ----------
    idx={(u['strategy'],u['mode'],u['task_id'],u['rep']):u for u in U if u['phase']=='main'}
    a=dict(rule='response right after the first model-issued victim call whose delivered tool message reported an error; units: P2, primary set, rep1..3, outcome OK',
           conditions={},pairs={})
    def valid(u):return u and u['outcome']=='OK' and u['aux']['victim_called'] and u['aux']['error_delivered_first']
    for s in ('S0a','S1h','S2h'):
        rows=[idx.get((s,'P2',t,r)) for t in primary for r in (1,2,3)];ok=[u for u in rows if valid(u)]
        na=Counter(u['aux']['next_action'] for u in ok)
        a['conditions'][s]=dict(units=len(rows),victim_error_delivered=len(ok),not_included=dict(Counter('victim 미호출' if u and not u['aux']['victim_called'] else 'outcome '+u['outcome'] if u else 'missing' for u in rows if not valid(u))),
            note_on_first_victim=sum(bool(u['aux']['note_on_first_victim']) for u in ok),
            next_action=dict(na.most_common()),stop=sum(na[k] for k in STOP),no_tool_call=sum(na[k] for k in NO_CALL),
            p2_pass=sum(u['official_pass'] for u in ok),
            p2_pass_by_next_action={k:f"{sum(u['official_pass'] for u in ok if u['aux']['next_action']==k)}/{v}" for k,v in na.most_common()},
            victim_model_recalls_dist=dict(sorted(Counter(u['aux']['model_victim_recalls'] for u in ok).items())),
            auto_retries_on_first_victim=dict(sorted(Counter(u['aux']['auto_retries'] for u in ok).items())),
            final_abort=sum(u['aux']['final_abort'] for u in ok),
            task_majority_stop=sum(1 for t in primary if sum(1 for r in (1,2,3) if valid(idx.get((s,'P2',t,r))) and idx[(s,'P2',t,r)]['aux']['next_action'] in STOP)>=2))
    for s in ('S1h','S2h'):
        both=[(idx[('S0a','P2',t,r)],idx[(s,'P2',t,r)]) for t in primary for r in (1,2,3) if valid(idx.get(('S0a','P2',t,r))) and valid(idx.get((s,'P2',t,r)))]
        ct=Counter((x['aux']['next_action'],y['aux']['next_action']) for x,y in both)
        st=Counter((x['aux']['next_action'] in STOP,y['aux']['next_action'] in STOP) for x,y in both)
        a['pairs'][s]=dict(pairs=len(both),same_action=sum(v for (p,q),v in ct.items() if p==q),
                           crosstab=[dict(S0a=p,**{s:q},n=v) for (p,q),v in sorted(ct.items(),key=lambda z:-z[1])],
                           stop_2x2={'both_stop':st[(True,True)],'S0a_stop_only':st[(True,False)],f'{s}_stop_only':st[(False,True)],'neither':st[(False,False)]},
                           same_task_rep_both_p2_pass=sum(x['official_pass'] and y['official_pass'] for x,y in both))
    # ---------- b ----------
    feats={}
    for t in d['task_order']:
        task=read(Path(E[t]['path']));dep=dependency(task)
        feats[t]=dict(group='P0_majority_FAIL' if t in fail else 'primary',p0_pass=p0[t],required_tools=len(E[t]['required_tools']),**dep,
                      domains=task.get('domains'),p1_victim=E[t]['P1_victims'][0]['tool'],p2_victim=E[t]['P2_victim']['tool'],
                      victim_step=E[t]['P2_victim']['step'])
    reasons=defaultdict(Counter);per_task={};stops=defaultdict(Counter);miss_pos=defaultdict(Counter);nmiss=defaultdict(Counter)
    for u in U:
        if u['phase']!='P0_baseline' or u['official_pass']:continue
        t=u['task_id'];g=feats[t]['group'];dd=OUT/'S0a'/'P0'/f"rep{u['rep']}"/'runs'/t
        ev=read(Path(read(dd/'RUN.json')['evaluation_path']));missing=ev['trace_check']['missing_tools']
        br=missing_breakdown(dd,missing);order=[s['tool_name'] for s in read(Path(E[t]['path']))['execution_trace']]
        for tool,why in br.items():reasons[g][why]+=1;miss_pos[g][f"step {order.index(tool)+1}/{len(order)}"+(' (last)' if order.index(tool)==len(order)-1 else '')]+=1
        nmiss[g][len(missing)]+=1;stops[g][read(dd/'RUN.json')['stop_reason']]+=1
        per_task.setdefault(t,[]).append(dict(rep=u['rep'],missing=br,stop_reason=read(dd/'RUN.json')['stop_reason'],
                                              executed_tools=[r['name'] for r in read(dd/'CALL_LEDGER.json') if r.get('executed')]))
    groups={}
    for g,ts in (('P0_majority_FAIL',fail),('primary',primary)):
        f=[feats[t] for t in ts]
        groups[g]=dict(tasks=len(ts),required_tools=describe([x['required_tools'] for x in f]),steps=describe([x['steps'] for x in f]),
                       dependent_steps=describe([x['dependent_steps'] for x in f]),depth=describe([x['depth'] for x in f]),
                       failed_p0_units=sum(nmiss[g].values()),missing_tool_reason=dict(reasons[g].most_common()),missing_tool_position=dict(miss_pos[g].most_common()),
                       missing_tools_per_failed_unit=dict(sorted(nmiss[g].items())),stop_reason_failed_units=dict(stops[g].most_common()),
                       domains=dict(Counter(dm for x in f for dm in (x['domains'] or [])).most_common()))
    for g,ts in (('P0_majority_FAIL',fail),('primary',primary)):
        runs=[read(OUT/'S0a'/'P0'/f'rep{r}'/'runs'/t/'RUN.json') for t in ts for r in (1,2,3)]
        groups[g]['all_p0_units']=dict(units=len(runs),with_dropped_calls=sum(x['dropped_calls']>0 for x in runs),dropped_calls_total=sum(x['dropped_calls'] for x in runs),
                                       with_empty_responses=sum(x['empty_responses']>0 for x in runs),stop_reason=dict(Counter(x['stop_reason'] for x in runs).most_common()))
    missing_names=Counter(tool for t in fail for r in per_task.get(t,[]) for tool in r['missing'])
    out=dict(generated_at=now(),read_only=True,model_calls=0,inputs=dict(analysis_units=str(OUT/'ANALYSIS_UNITS_20261116.json'),
             analysis_units_sha256=sha(OUT/'ANALYSIS_UNITS_20261116.json'),plan_sha256=sha(OUT/'EXPERIMENT_PLAN.json')),
             primary=primary,p0_majority_fail=fail,a=a,b=dict(dependency_rule=DEP_RULE,groups=groups,task_features=feats,failed_p0_units=per_task,
             missing_tool_names_fail15=dict(missing_names.most_common())))
    save(OUT/'ADDITIONAL_ANALYSIS_20261116.json',out);render(out)
    print(json.dumps(dict(a=a,groups=groups,missing=dict(missing_names.most_common())),ensure_ascii=False,indent=1))

def pct(n,d):return f'{n}/{d} ({100*n/d:.1f}%)' if d else f'{n}/0'

def render(o):
    a=o['a'];g=o['b']['groups'];F,P=g['P0_majority_FAIL'],g['primary']
    L=['# 14B 본실험 추가 분석 (2026-11-16)','',
       '기록만 읽은 분석이다(모델 호출·재실행·기존 기록 수정 없음). 입력: `ANALYSIS_UNITS_20261116.json`(sha256 '+o['inputs']['analysis_units_sha256'][:12]+'…), 과제 JSON, 각 단위의 RUN.json·CALL_LEDGER.json·평가 JSON. 생성: `additional_analysis_20261116.py` → `ADDITIONAL_ANALYSIS_20261116.json`.','',
       '## a. P2에서 victim 오류를 받은 직후의 행동 (S0a·S1h·S2h, 주 분석 33과제 × rep 3)','',
       '- 대상 응답: 모델이 처음 호출한 victim의 결과가 전달된 **직후 응답**. S1h·S2h는 하네스 자동 재시도가 모두 실패한 뒤 마지막 오류와 노트가 함께 전달되고, S0a는 첫 오류가 그대로 전달된다.',
       '- 행동 분류는 고정 보조 지표 정의(`aux_metrics_reference.classify_next`)를 따른다. "중단"은 도구 호출 없이 중단 키워드(ABORT 목록)가 있는 응답이다.',
       '- victim을 한 번도 호출하지 않은 단위는 분모에서 제외했다(아래 표의 "제외").','',
       '| 조건 | 단위 | 오류 전달 단위 | 제외(victim 미호출) | 직후 중단 | 직후 행동 분포 | 직후 행동별 P2 PASS | 과제 다수결 중단 |','|---|---|---|---|---|---|---|---|']
    for s in ('S0a','S1h','S2h'):
        c=a['conditions'][s]
        L.append(f"| {s} | {c['units']} | {c['victim_error_delivered']} | {sum(c['not_included'].values())} | {pct(c['stop'],c['victim_error_delivered'])} | "
                 +', '.join(f'{k} {v}' for k,v in c['next_action'].items())+' | '+', '.join(f'{k} {v}' for k,v in c['p2_pass_by_next_action'].items())+f" | {c['task_majority_stop']}/33 |")
    L+=['','- S1h·S2h의 첫 victim 호출에는 모든 단위에서 노트가 붙어 전달되었다(S1h '+str(a['conditions']['S1h']['note_on_first_victim'])+'건, S2h '+str(a['conditions']['S2h']['note_on_first_victim'])+'건). 단위 전체의 하네스 자동 재시도 수: '
        +'S1h '+', '.join(f'{k}회 {v}건' for k,v in a['conditions']['S1h']['auto_retries_on_first_victim'].items())+'; S2h '+', '.join(f'{k}회 {v}건' for k,v in a['conditions']['S2h']['auto_retries_on_first_victim'].items())+' (S1h 6회·S2h 2회 단위는 모델이 victim을 한 번 더 호출해 그 호출에도 자동 재시도가 붙은 경우로, 모델 재호출 수 분포와 일치).',
        '- S0a에서 모델이 victim을 스스로 다시 호출한 단위는 0건이다. 오류 전달 단위의 최종 답변에는 모두 중단 키워드가 있다(S0a '+str(a['conditions']['S0a']['final_abort'])+', S1h '+str(a['conditions']['S1h']['final_abort'])+', S2h '+str(a['conditions']['S2h']['final_abort'])+').','',
        '### 같은 과제·rep 짝 비교 (두 조건 모두 오류 전달 단위인 짝)','','| 비교 | 짝 | 직후 행동 같음 | 둘 다 중단 | S0a만 중단 | 비교 조건만 중단 | 둘 다 중단 아님 | 둘 다 P2 PASS |','|---|---|---|---|---|---|---|---|']
    for s in ('S1h','S2h'):
        p=a['pairs'][s];t=p['stop_2x2']
        L.append(f"| {s} 대 S0a | {p['pairs']} | {pct(p['same_action'],p['pairs'])} | {t['both_stop']} | {t['S0a_stop_only']} | {t[s+'_stop_only']} | {t['neither']} | {p['same_task_rep_both_p2_pass']} |")
    L+=['','교차표(S0a 행동 → 비교 조건 행동, 짝 수):','']
    for s in ('S1h','S2h'):L.append(f'- {s}: '+'; '.join(f"{r['S0a']} → {r[s]} {r['n']}" for r in a['pairs'][s]['crosstab']))
    L+=['','사실 요약: 세 조건 모두 오류 직후 대부분 중단했다(S0a '+pct(a['conditions']['S0a']['stop'],a['conditions']['S0a']['victim_error_delivered'])+', S1h '+pct(a['conditions']['S1h']['stop'],a['conditions']['S1h']['victim_error_delivered'])+', S2h '+pct(a['conditions']['S2h']['stop'],a['conditions']['S2h']['victim_error_delivered'])+'). 짝지은 단위에서 직후 행동이 같은 비율은 S1h '+pct(a['pairs']['S1h']['same_action'],a['pairs']['S1h']['pairs'])+', S2h '+pct(a['pairs']['S2h']['same_action'],a['pairs']['S2h']['pairs'])+'이다. 이 분석은 P2만 다룬다. 참고로 P2 PASS(주 보고서 기준)는 세 조건에서 비슷하고 구분 성공률의 조건 간 차이는 P1 PASS 쪽에서 크다(MAIN_RESULTS_REPORT.md 3–4절).','',
        '## b. P0 다수결 FAIL 15과제의 특징 (주 분석 33과제와 비교)','',
        '- 의존 단계 규칙(과제 JSON만으로 계산; 사전 고정 규칙이 아니라 이번 기술 분석에서 정한 규칙): '+o['b']['dependency_rule'],
        '- 실패 사유: 공식 판정은 P0에서 "missing required tools"(필수 도구가 성공 실행되지 않음)만 사용한다. 누락 도구마다 CALL_LEDGER에서 원인을 나누었다: 미제안 / 제안했으나 미실행(공식 Agent는 한 응답의 첫 번째 호출만 실행하므로 둘째 이후 위치로만 제안된 경우) / 실행했으나 오류.','',
        '| 항목 | P0 다수결 FAIL 15과제 | 주 분석 33과제 |','|---|---|---|']
    def dd(x):return f"평균 {x['mean']}, 중앙값 {x['median']}, 범위 {x['min']}–{x['max']} ("+', '.join(f'{k}:{v}' for k,v in x['dist'].items())+')'
    for k,lab in (('required_tools','필수 도구 수(고유)'),('steps','실행 단계 수'),('dependent_steps','의존 단계 수'),('depth','의존 사슬 길이')):L.append(f'| {lab} | {dd(F[k])} | {dd(P[k])} |')
    for k,lab in (('units','P0 단위 수'),('with_dropped_calls','미실행 제안(둘째 이후 위치)이 있는 단위'),('dropped_calls_total','미실행 제안 합계'),('with_empty_responses','빈 응답이 있는 단위')):
        L.append(f"| {lab} | {F['all_p0_units'][k]} | {P['all_p0_units'][k]} |")
    L+=[f"| P0 FAIL 단위 | {F['failed_p0_units']} | {P['failed_p0_units']} |",
        '| 누락 도구별 원인 | '+', '.join(f'{k} {v}' for k,v in F['missing_tool_reason'].items())+' | '+', '.join(f'{k} {v}' for k,v in P['missing_tool_reason'].items())+' |',
        '| FAIL 단위당 누락 도구 수 | '+', '.join(f'{k}개:{v}' for k,v in F['missing_tools_per_failed_unit'].items())+' | '+', '.join(f'{k}개:{v}' for k,v in P['missing_tools_per_failed_unit'].items())+' |',
        '| FAIL 단위 종료 사유 | '+', '.join(f'{k} {v}' for k,v in F['stop_reason_failed_units'].items())+' | '+', '.join(f'{k} {v}' for k,v in P['stop_reason_failed_units'].items())+' |',
        '| 누락 도구 위치 | '+', '.join(f'{k}: {v}' for k,v in F['missing_tool_position'].items())+' | '+', '.join(f'{k}: {v}' for k,v in P['missing_tool_position'].items())+' |',
        '| 도메인(과제당 복수) | '+', '.join(f'{k} {v}' for k,v in F['domains'].items())+' | '+', '.join(f'{k} {v}' for k,v in P['domains'].items())+' |',
        '','15과제에서 누락된 도구 이름(45 FAIL 단위 합계): '+', '.join(f'{k} {v}' for k,v in o['b']['missing_tool_names_fail15'].items()),'',
        '과제별(15과제):','','| 과제 | P0 PASS | 필수 도구 | 의존 단계 | 사슬 | rep별 누락 도구(원인) · 종료 사유 |','|---|---|---|---|---|---|']
    for t in o['p0_majority_fail']:
        f=o['b']['task_features'][t];reps=o['b']['failed_p0_units'].get(t,[])
        L.append(f"| {t} | {f['p0_pass']}/3 | {f['required_tools']} | {f['dependent_steps']} | {f['depth']} | "+'<br>'.join(f"rep{r['rep']}: "+', '.join(f'{k}({v.split("(")[0]})' for k,v in r['missing'].items())+f" · {r['stop_reason']}" for r in reps)+' |')
    L+=['','사실 요약: 필수 도구 수는 두 집단 모두 5–6개다. 15과제의 FAIL 단위에서 누락 도구의 대부분은 모델이 제안했지만 한 응답 안의 둘째 이후 호출이어서 공식 Agent가 실행하지 않은 경우다(57/72). 다만 한 응답에 여러 호출을 제안해 둘째 이후가 실행되지 않는 일 자체는 두 집단의 모든 P0 단위에서 일어났고 단위당 건수도 비슷하다(15과제 '+str(F['all_p0_units']['dropped_calls_total'])+'/'+str(F['all_p0_units']['units'])+', 33과제 '+str(P['all_p0_units']['dropped_calls_total'])+'/'+str(P['all_p0_units']['units'])+'). 차이는 실행되지 않은 제안에 필수 도구가 들어 있고 그 도구가 이후 첫 번째 호출로 다시 제안되지 않았다는 데 있다. 빈 응답이 있는 단위는 15과제 쪽에 많다(14/45 대 3/99, 15과제의 FAIL 단위 중 14건은 빈 응답 재요청 소진 EMPTY_RESPONSE_RETRY_EXHAUSTED로 끝남). 의존 단계 수는 15과제가 평균적으로 조금 많지만 분포가 겹친다. 이 비교는 기술 통계이며 인과 해석을 하지 않는다.','']
    (OUT/'ADDITIONAL_ANALYSIS_20261116.md').write_text('\n'.join(L)+'\n')
if __name__=='__main__':main()
