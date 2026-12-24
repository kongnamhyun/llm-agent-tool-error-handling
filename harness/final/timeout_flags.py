"""단위별 시간 초과·SDK 재요청 기록과 표시 (2026-11-17, 사용자 승인 1안의 2항). 읽기 전용: 모델 호출·네트워크 없음.
각 단위 디렉터리의 원시 기록(requests/responses/wire_requests/wire_responses.jsonl, stdout.log)만으로 계산한다. 드라이버·worker 코드는 바꾸지 않았다.
  sdk_calls              : 공식 Agent의 chat.completions.create 호출 수 (requests.jsonl)
  sdk_http_retries       : wire 요청 수 - SDK 호출 수 (openai SDK 내부 재요청, 최대 2회/호출)
  wire_without_response  : HTTP 응답이 기록되지 않은 wire 요청 수 (요청 시간 초과 45초 또는 연결 실패)
  sdk_call_errors        : SDK 재시도까지 모두 실패해 예외가 난 호출 (responses.jsonl 'error')
  sdk_timeout_errors     : 그중 'timed out' 문구가 있는 것
  agent_transport_retries: 공식 Agent의 '⚠️ Network/Server error ... Retrying' 출력 수
  empty_rerequests       : 공식 Agent의 빈 응답 재요청 출력 수 (모델 출력 현상이므로 표시 기준에는 넣지 않고 보고만 한다)
  flagged                : sdk_http_retries, wire_without_response, sdk_call_errors, agent_transport_retries 중 하나라도 0보다 크면 True
사용: python timeout_flags.py  -> TIMEOUT_FLAGS.json (원시 기록에서 언제든 같은 값으로 다시 만들 수 있는 파생 색인).
strongrule_c1_14b_20261123: confirm_c1_32b_20261116에서 복사했다. 계획 파일 이름을 PLAN_FILE로 바꾸고, UNIT_LOG_<phase>.jsonl을 읽게 했다. unit_flags는 그대로다."""
import json
from support import OUT,read,save,now,jsonl,install_guard,PLAN_FILE,MODEL_KEY

FLAG_FIELDS=('sdk_http_retries','wire_without_response','sdk_call_errors','agent_transport_retries')

def unit_flags(d):
    reqs=jsonl(d/'requests.jsonl') if (d/'requests.jsonl').exists() else []
    resp=jsonl(d/'responses.jsonl') if (d/'responses.jsonl').exists() else []
    wreq=jsonl(d/'wire_requests.jsonl') if (d/'wire_requests.jsonl').exists() else []
    wres=jsonl(d/'wire_responses.jsonl') if (d/'wire_responses.jsonl').exists() else []
    log=(d/'stdout.log').read_text(errors='replace') if (d/'stdout.log').exists() else ''
    errs=[r['error'] for r in resp if 'error' in r]
    out=dict(sdk_calls=len(reqs),wire_requests=len(wreq),sdk_http_retries=len(wreq)-len(reqs),
             wire_without_response=len({w['wire_index'] for w in wreq}-{w['wire_index'] for w in wres}),
             sdk_call_errors=len(errs),sdk_timeout_errors=sum('timed out' in e.lower() for e in errs),error_texts=errs,
             agent_transport_retries=log.count('Network/Server error'),empty_rerequests=log.count('Model returned an empty response'))
    out['flagged']=any(out[k]>0 for k in FLAG_FIELDS)
    return out

def main():
    install_guard(None)
    import strategy_observed as SO
    plan=read(OUT/PLAN_FILE);plan={**plan,**plan['models'][MODEL_KEY]};log={r['unit']:r for ph in plan['phases'] for r in jsonl(OUT/f'UNIT_LOG_{ph}.jsonl')}
    units=[]
    for u in plan['run_order_list']:
        phase,s,m,t,rep=u;d=SO.unit_dir(phase,s,m,t,rep);key=SO.unit_key(u)
        if not (d/'RUN.json').exists():continue
        units.append(dict(unit=key,phase=phase,strategy=s,mode=m,task_id=t,rep=rep,outcome=log.get(key,{}).get('outcome'),
                          stop_reason=read(d/'RUN.json').get('stop_reason'),**unit_flags(d)))
    tot={k:sum(x[k] for x in units) for k in FLAG_FIELDS+('sdk_timeout_errors','empty_rerequests')}
    save(OUT/'TIMEOUT_FLAGS.json',dict(generated_at=now(),read_only=True,plan_sha256=(OUT/PLAN_FILE.replace('.json','.sha256')).read_text().strip(),
         definition=__doc__,units_started=len(units),units_flagged=sum(x['flagged'] for x in units),
         flagged_units=[x['unit'] for x in units if x['flagged']],totals=tot,units=units))
    print(json.dumps(dict(units_started=len(units),units_flagged=sum(x['flagged'] for x in units),totals=tot),ensure_ascii=False))

if __name__=='__main__':main()
