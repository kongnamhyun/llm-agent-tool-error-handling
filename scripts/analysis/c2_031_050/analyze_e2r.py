"""E2-R 20과제(C2_task_031~050) 분석 래퍼(읽기 전용, 모델·네트워크 호출 없음). ../analyze_e2.py(sha 3cd3e15a…)를 수정하지 않고 불러
모듈 전역 E2·PLAN·TASKS·G만 e2r/와 EXPERIMENT_PLAN_E2R.json 값으로 바꾼 뒤 네 모델에 model_analysis를 실행한다. 출력: e2r/ANALYSIS_E2R.json(있으면 중단).
결과를 보기 전에 작성했다(2026-12-09)."""
import hashlib,json,sys
from pathlib import Path
D=Path(__file__).resolve().parent;E2=D.parent;sys.path.insert(0,str(E2))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(E2/'analyze_e2.py')=='3cd3e15a8b005154d865672b0e97bbc0c473726895e1693c08a6998e3c8a2245'
P=D/'EXPERIMENT_PLAN_E2R.json';assert sha(P)==(D/'EXPERIMENT_PLAN_E2R.sha256').read_text().strip()
OUT=D/'ANALYSIS_E2R.json';assert not OUT.exists()
import analyze_e2 as A
A.E2=D;A.PLAN=json.loads(P.read_text());A.TASKS={t['task_id']:t for t in A.PLAN['tasks']};A.G=A.PLAN['s6h']['guidance_sentence']
out=dict(plan_sha256=sha(P),task_set='C2_task_031~050',wrapper_of='analyze_e2.py 3cd3e15a…',models={k:A.model_analysis(k) for k in A.PLAN['model_order']})
OUT.write_text(json.dumps(out,ensure_ascii=False,indent=1,default=str)+'\n')
for k,v in out['models'].items():print(k,{x:v.get(x) for x in ('p0_state','main_state','executed_runs','p0_pass_groups')})
