"""E2: warm-up 직후 /api/ps에서 이 모델의 size와 size_vram이 같은지 확인한다(읽기 전용). 다르면 exit 4 → 실행 스크립트가 단위를 시작하지 않는다.
결과는 m_<key>/PS_CHECK.jsonl에 한 줄씩 남긴다. 사용: python ps_check.py <model_key> <label>"""
import json,sys,urllib.request,hashlib
from datetime import datetime,timezone
from pathlib import Path
E2=Path(__file__).resolve().parent;key,label=sys.argv[1],sys.argv[2]
P=E2/'EXPERIMENT_PLAN_E2_32B.json';assert hashlib.sha256(P.read_bytes()).hexdigest()==(E2/'EXPERIMENT_PLAN_E2_32B.sha256').read_text().strip()
name=json.loads(P.read_text())['models'][key]['model']
rec=dict(at=datetime.now(timezone.utc).isoformat(),label=label,model=name)
try:
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open('http://127.0.0.1:11436/api/ps',timeout=10) as f:ms=json.load(f).get('models',[])
    x=next((m for m in ms if m.get('name')==name),None)
    rec.update(found=x is not None,size=x and x.get('size'),size_vram=x and x.get('size_vram'),context_length=x and x.get('context_length'),loaded=[m.get('name') for m in ms])
    rec['equal']=bool(x) and x.get('size')==x.get('size_vram')
except Exception as e:rec.update(error=type(e).__name__+': '+str(e),equal=False)
with (E2/f'm_{key}'/'PS_CHECK.jsonl').open('a') as f:f.write(json.dumps(rec,ensure_ascii=False)+'\n')
print(json.dumps(rec,ensure_ascii=False));sys.exit(0 if rec['equal'] else 4)
