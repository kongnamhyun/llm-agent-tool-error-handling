"""E2 보조 지표(공식 채점과 별개, 읽기 전용, 모델·네트워크 없음). 계획 파일에 sha256으로 고정한다.

경로 완료(path_completion, 사용자 결정 2026-12-05):
  victim = 실제 오류 대상 = 공식 기록(trace)에서 metadata.perturbation_status=='perturbed'인 첫 도구 결과의 도구 이름.
  victim이 있고, victim을 tools에 포함하지 않는 유효 경로가 하나 이상 있고, 그 경로의 tools가 전부 성공(결과에 error 키가 없는 호출 1회 이상,
  실행 전체 기준)했으면 '경로 완료'. victim이 없으면(오류 미도달) '경로 완료 아님'으로 세고 reason='no_error_reached'로 따로 표시한다.
metrics_p2_resolved: 원 논문 코드 evaluation/core/metrics.py MetricsCalculator.add_result를 그대로 불러 얻은 prr_resolved>0 (P1/P2 모두 계산해 둔다).
tool_events: metrics.py _extract_tool_events와 같은 규칙으로 직접 계산한다(같은 결과인지 mock과 분석에서 대조)."""
import copy

def tool_events(trace):
    pending={};ev=[]
    for m in trace.get('messages',[]):
        if m.get('role')=='assistant' and m.get('type')=='tool_call':
            c=m.get('tool_call',{})
            if c.get('id'):pending[c['id']]=c.get('name')
        elif m.get('role')=='tool':
            name=m.get('name') or pending.pop(m.get('call_id'),None)
            out=m.get('content',{})
            ev.append(dict(tool_name=name,success=not(isinstance(out,dict) and 'error' in out),
                           perturbed=(m.get('metadata') or {}).get('perturbation_status')=='perturbed'))
    return ev

def victim(ev):
    i=next((i for i,e in enumerate(ev) if e['perturbed']),None)
    return (None,None) if i is None else (ev[i]['tool_name'],i)

def path_completion(task,trace):
    ev=tool_events(trace);v,i=victim(ev)
    if v is None:return dict(victim=None,victim_event_index=None,completed=False,completed_paths=[],reason='no_error_reached')
    ok={e['tool_name'] for e in ev if e['success']}
    other=[vp for vp in task['valid_paths'] if v not in vp['tools']]
    comp=[vp['path_id'] for vp in other if set(vp['tools'])<=ok]
    return dict(victim=v,victim_event_index=i,completed=bool(comp),completed_paths=comp,
                reason='completed' if comp else ('no_path_without_victim' if not other else 'not_all_tools_succeeded'))

def metrics_resolved(task,trace,verdict):
    from evaluation.core.metrics import MetricsCalculator
    mc=MetricsCalculator();mc.add_result(copy.deepcopy(task),copy.deepcopy(trace),copy.deepcopy(verdict))
    r=mc.results[-1];return dict(prr_hits=r['prr_hits'],prr_resolved=r['prr_resolved'],hit=r['hit'],victim_tool=r['victim_tool'])
