"""모드별 공식 PASS 실행 1건당 비용 (2026-11-24). 단위 기록에서 직접 계산한다. 모델 호출 없음. 쓰기는 이 폴더에만 한다.
단위 비용 정의는 thesis_tables_20261124/thesis_tables_20261124.py의 unit_cost(TABLE_CRITERIA.md 1절, sha256 37a0823d…)를 그대로 import해서 쓴다.
합계 대상: 조건·모드·과제 집합의 유효 실행 전부(실패 포함). 분모: 그중 공식 PASS 실행 수. 0이면 '계산 불가'."""
import csv,hashlib,importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;TT=OUT.parent/'thesis_tables_20261124'
spec=importlib.util.spec_from_file_location('tt',TT/'thesis_tables_20261124.py');tt=importlib.util.module_from_spec(spec);spec.loader.exec_module(tt)
MET=['model_requests','tool_exec_total','input_tokens','output_tokens','elapsed_sec']
rows=[]
combos=[('14B',c,{'33':tt.S33,'48':tt.TASKS},(1,2,3)) for c in tt.COND14]+[('32B',c,{'40':tt.S40},(1,)) for c in tt.COND32]
cache={}
for mk,c,sets,reps in combos:
    for sk,ts in sets.items():
        for m in ('P1','P2'):
            ks=[(mk,'main',c,m,t,r) for t in ts for r in reps];val=[k for k in ks if k in tt.U and tt.U[k]['valid']]
            for k in val:
                if k not in cache:cache[k]=tt.unit_cost(k,tt.U[k])
            npass=sum(1 for k in val if cache[k]['official_pass'])
            row=dict(model=mk,condition=c,task_set=sk,mode=m,valid_runs=len(val),invalid_excluded=len(ks)-len(val),pass_runs=npass)
            for met in MET:
                vs=[cache[k][met] for k in val];tot=None if any(v is None for v in vs) else sum(vs)
                row[met+'_total']=tot if tot is not None else '미기록'
                row[met+'_per_pass']='계산 불가' if npass==0 else ('미기록' if tot is None else tot/npass)
            rows.append(row)
keys=list(rows[0])
fmt=lambda v:f'{v:.6g}' if isinstance(v,float) else v
with open(OUT/'pass_cost_by_condition_mode.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=keys);w.writeheader();[w.writerow({k:fmt(r[k]) for k in keys}) for r in rows]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
json.dump(dict(script_sha256=sha(__file__),thesis_tables_script_sha256=sha(TT/'thesis_tables_20261124.py'),criteria_sha256=sha(TT/'TABLE_CRITERIA.md'),sources=tt.SRC,rows=rows),
          open(OUT/'PASS_COST.json','w'),ensure_ascii=False,indent=1)
print(len(rows))
