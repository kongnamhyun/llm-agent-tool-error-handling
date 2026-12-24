"""E2 32B 사후 추가 분석 래퍼(읽기 전용, 모델·네트워크 호출 없음). analyze_e2.py(sha 3cd3e15a…)를 수정하지 않고 불러,
모듈 전역 PLAN·TASKS·G만 EXPERIMENT_PLAN_E2_32B.json 값으로 바꾼 뒤 model_analysis('32b')를 실행한다. 출력: ANALYSIS_E2_32B.json(이미 있으면 중단).
기존 ANALYSIS_E2.json은 읽거나 쓰지 않는다. 결과를 보기 전에 작성했다(2026-12-05)."""
import hashlib,json,sys
from pathlib import Path
E2=Path(__file__).resolve().parent;sys.path.insert(0,str(E2))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(E2/'analyze_e2.py')=='3cd3e15a8b005154d865672b0e97bbc0c473726895e1693c08a6998e3c8a2245'
P=E2/'EXPERIMENT_PLAN_E2_32B.json';assert sha(P)==(E2/'EXPERIMENT_PLAN_E2_32B.sha256').read_text().strip()
OUT=E2/'ANALYSIS_E2_32B.json';assert not OUT.exists()
import analyze_e2 as A          # 모듈 수준에서는 원 계획을 읽고 sha만 확인한다(쓰기 없음)
A.PLAN=json.loads(P.read_text());A.TASKS={t['task_id']:t for t in A.PLAN['tasks']};A.G=A.PLAN['s6h']['guidance_sentence']
out=dict(plan_sha256=sha(P),wrapper_of='analyze_e2.py 3cd3e15a8b005154d865672b0e97bbc0c473726895e1693c08a6998e3c8a2245',models={'32b':A.model_analysis('32b')})
OUT.write_text(json.dumps(out,ensure_ascii=False,indent=1,default=str)+'\n')
v=out['models']['32b'];print({x:v.get(x) for x in ('p0_state','main_state','executed_runs','p0_pass_groups')})
