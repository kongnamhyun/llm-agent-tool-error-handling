"""논문 표 집계 (2026-11-24). 기준: TABLE_CRITERIA.md (sha256 37a0823d…, 집계 전 고정). 모델 호출·네트워크 없음. 쓰기는 이 폴더에만 한다.
실행: PYTHONDONTWRITEBYTECODE=1 miniconda python -B thesis_tables_20261124.py"""
import csv
import hashlib
import json
import math
import statistics as st
import sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('<DATA_DIR>');OUT=ROOT/'thesis_tables_20261124'
M14=ROOT/'main_c1_14b_20261113';S5=ROOT/'strongrule_c1_14b_20261123';M32=ROOT/'confirm_c1_32b_20261116';TC=ROOT/'thesis_checks_20261118';TC2=ROOT/'thesis_checks_2_20261124'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def jsonl(p):
    p=Path(p);return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
assert sha(OUT/'TABLE_CRITERIA.md').startswith('37a0823de858383215e5')
COND14=['S0a','S1h','S2h','S3h','S4h','S0b','S1','S2','S3','S4','S5h'];COND32=['S0a','S2h','S4h']
SRC={}
def src(p):SRC[str(p)]=sha(p);return p

# ---------- units ----------
U={}
for u in read(src(M14/'ANALYSIS_UNITS_20261116.json'))['units']:
    U[('14B',u['phase'],u['strategy'],u['mode'],u['task_id'],u['rep'])]=dict(u,valid=u['outcome']=='OK' or u['echo_flag'],dir=M14)
for u in read(src(S5/'ANALYSIS_UNITS_S5H.json'))['units']:
    if u['phase']=='main':U[('14B','main','S5h',u['mode'],u['task_id'],u['rep'])]=dict(u,valid=u['outcome']=='OK',dir=S5)
for u in read(src(M32/'ANALYSIS_UNITS_32B.json'))['units']:
    U[('32B',u['phase'],u['strategy'],u['mode'],u['task_id'],u['rep'])]=dict(u,valid=u['outcome']=='OK',dir=M32)
TASKS=read(M14/'EXPERIMENT_PLAN.json')['task_order']
p0c=Counter(k[4] for k,u in U.items() if k[0]=='14B' and k[1]=='P0_baseline' and u['valid'] and u['official_pass'])
S33=[t for t in TASKS if p0c[t]>=2]
S40=[t for t in TASKS if (('32B','P0_baseline','S0a','P0',t,1) in U and U[('32B','P0_baseline','S0a','P0',t,1)]['valid'] and U[('32B','P0_baseline','S0a','P0',t,1)]['official_pass'])]
assert len(S33)==33 and len(S40)==40
def udir(k,u):mk,ph,s,m,t,r=k;return u['dir']/s/m/f'rep{r}'/'runs'/t

# ---------- 1. cost ----------
def unit_cost(k,u):
    d=udir(k,u);run=read(d/'RUN.json');led=read(d/'CALL_LEDGER.json');ex=sorted(jsonl(d/'executed.jsonl'),key=lambda z:z['seq'])
    reqs=jsonl(d/'requests.jsonl');resp=[r for r in jsonl(d/'responses.jsonl') if 'error' not in r]
    mp=sum(1 for r in led if r.get('origin')=='model_proposal' and r.get('executed'));hr=sum(1 for r in led if r.get('origin')=='harness_auto_retry')
    dropped=sum(1 for r in led if r.get('origin')=='model_proposal' and not r.get('executed'))
    tin=None if any(r.get('input_tokens') is None for r in resp) else sum(r['input_tokens'] for r in resp)
    tout=None if any(r.get('output_tokens') is None for r in resp) else sum(r['output_tokens'] for r in resp)
    f=next((z for z in ex if z.get('perturbation_status')=='perturbed'),None)
    row=dict(model_requests=len(reqs),model_exec_calls=mp,harness_retries=hr,dropped_calls=dropped,tool_exec_total=mp+hr,input_tokens=tin,output_tokens=tout,
             elapsed_sec=run.get('elapsed_sec'),exposed=f is not None,official_pass=u['official_pass'],exec_count_matches=(mp+hr)==len(ex))
    if f:
        by_seq={r['executed_seq']:r for r in led if r.get('executed')}
        after=[z for z in ex if z['seq']>=f['seq']]
        row.update(after_model_requests=sum(1 for q in reqs if q['request_index']>f['request_index']),after_tool_exec=len(after),
                   after_model_exec=sum(1 for z in after if by_seq.get(z['seq'],{}).get('origin')=='model_proposal'),
                   after_harness_retries=sum(1 for z in after if by_seq.get(z['seq'],{}).get('origin')=='harness_auto_retry'))
    return row
METRICS=['model_requests','model_exec_calls','harness_retries','dropped_calls','tool_exec_total','input_tokens','output_tokens','elapsed_sec',
         'after_model_requests','after_tool_exec','after_model_exec','after_harness_retries']
def msd(v):
    v=[x for x in v if x is not None]
    return (st.mean(v) if v else None,st.stdev(v) if len(v)>=2 else None,len(v))
def cost_tables():
    rows=[];per_unit=[];pairs=[];mismatch=[]
    combos=[('14B',c,{'33':S33,'48':TASKS},(1,2,3)) for c in COND14]+[('32B',c,{'40':S40},(1,)) for c in COND32]
    cache={}
    for mk,c,sets,reps in combos:
        for t in TASKS:
            for r in reps:
                for m in ('P1','P2'):
                    k=(mk,'main',c,m,t,r);u=U.get(k)
                    if u and u['valid']:
                        cache[k]=unit_cost(k,u)
                        if not cache[k]['exec_count_matches']:mismatch.append('/'.join(map(str,k)))
    for mk,c,sets,reps in combos:
        for sk,ts in sets.items():
            for m in ('P1','P2'):
                allk=[(mk,'main',c,m,t,r) for t in ts for r in reps];val=[k for k in allk if k in cache];inval=len(allk)-len(val)
                for scope,sel in (('전체 실행',lambda x:True),('주입 오류 노출 실행',lambda x:x['exposed']),('공식 PASS 실행',lambda x:x['official_pass'])):
                    g=[cache[k] for k in val if sel(cache[k])]
                    row=dict(model=mk,condition=c,task_set=sk,mode=m,scope=scope,units=len(g),invalid_excluded=inval)
                    for met in METRICS:
                        a,s,n=msd([x.get(met) for x in g]);row[met+'_mean']=a;row[met+'_sd']=s
                        if met in ('input_tokens','output_tokens') and n<len(g):row[met+'_missing']=len(g)-n
                        if met.startswith('after_'):row[met+'_n']=n
                    rows.append(row)
            # 대응 성공 1건당
            vk=[k for k in cache if k[0]==mk and k[2]==c and k[4] in ts]
            succ=sum(1 for t in ts for r in reps if all((mk,'main',c,m,t,r) in cache and cache[(mk,'main',c,m,t,r)]['official_pass'] for m in ('P1','P2')))
            pr=dict(model=mk,condition=c,task_set=sk,units_P1P2=len(vk),success_pairs=succ)
            for met in ('model_requests','tool_exec_total','input_tokens','output_tokens','elapsed_sec'):
                vals=[cache[k][met] for k in vk]
                tot=None if any(v is None for v in vals) else sum(vals)
                pr[met+'_total']=tot if tot is not None else '미기록'
                pr[met+'_per_success']=('계산 불가' if succ==0 else '미기록' if tot is None else tot/succ)
            pairs.append(pr)
    return rows,pairs,mismatch

# ---------- 2. tables ----------
Z=1.959964
def wilson(k,n):
    if not n:return [None,None]
    p=k/n;d=1+Z*Z/n;c=p+Z*Z/(2*n);h=Z*math.sqrt(p*(1-p)/n+Z*Z/(4*n*n));return [(c-h)/d,(c+h)/d]
def recompute(mk,c,metric,ts,reps):
    k=0;n=0
    for t in ts:
        vals=[]
        for r in reps:
            if metric=='disc':
                a,b=U.get((mk,'main',c,'P1',t,r)),U.get((mk,'main',c,'P2',t,r))
                vals.append(None if not(a and b and a['valid'] and b['valid']) else (a['official_pass'] and b['official_pass']))
            else:
                a=U.get((mk,'main',c,metric,t,r));vals.append(a['official_pass'] if a and a['valid'] else None)
        v=[x for x in vals if x is not None]
        if mk=='14B':
            if len(v)<2:continue
            n+=1;k+=sum(v)>=2
        else:
            if not v:continue
            n+=1;k+=v[0]
    return k,n
def table1():
    R=read(src(M14/'MAIN_RESULTS_20261116.json'))['results']['primary']['rates']
    S=[x for x in read(src(S5/'S5H_RESULTS.json'))['results']['primary']['rates'] if x['condition']=='S5h']
    W={(r['model'],r['task_set'],r['metric'],r['condition']):r for r in csv.DictReader(open(src(TC/'check4_rates_wilson.csv'),encoding='utf-8'))}
    rows=[];diffs=[]
    for c in COND14:
        row=dict(condition=c,task_set='33',unit='과제 다수결(3회 중 2회 이상)')
        for metric,lab in (('P1','P1_PASS'),('P2','P2_PASS'),('disc','disc')):
            if c=='S5h':
                x=next(z for z in S if z['metric']==metric);k,n,rate,w=x['successes'],x['n'],x['rate'],x['wilson'];srcname='S5H_RESULTS.json'
            else:
                x=next(z for z in R if z['metric']==metric and z['condition']==c);k,n,rate=x['task_majority_successes'],x['task_majority_n'],x['task_majority']
                wr=W[('14B','33',metric,c)];w=[float(wr['wilson_lo']),float(wr['wilson_hi'])];srcname='MAIN_RESULTS_20261116.json + check4_rates_wilson.csv'
            rk,rn=recompute('14B',c,metric,S33,(1,2,3));rw=wilson(rk,rn)
            if (k,n)!=(rk,rn) or abs(rate-rk/rn)>1e-12 or any(abs(a-b)>1e-5 for a,b in zip(w,rw)):diffs.append(dict(table='1',condition=c,metric=metric,file=[k,n,rate,w],recomputed=[rk,rn,rk/rn,rw]))
            row.update({f'{lab}_k':k,f'{lab}_n':n,f'{lab}_rate':rate,f'{lab}_wilson_lo':w[0],f'{lab}_wilson_hi':w[1]})
        rows.append(row)
    return rows,diffs
def loc_rows(path,flt):
    return [r for r in csv.DictReader(open(src(path),encoding='utf-8')) if flt(r)]
def table2(t1,cost):
    lt=loc_rows(TC2/'c_unit_table.csv',lambda r:r['model']=='14B' and r['task_set']=='33')
    rows=[]
    for c in ('S0b','S2','S0a','S2h'):
        a=next(r for r in t1 if r['condition']==c);row=dict(condition=c,retry_rule='있음' if c in ('S2','S2h') else '없음',prompt='공식 섭동 프롬프트' if c in ('S0a','S2h') else 'P0 프롬프트',
                                                        disc_rate=a['disc_rate'],disc_k=a['disc_k'],P1_PASS_rate=a['P1_PASS_rate'],P2_PASS_rate=a['P2_PASS_rate'])
        for m in ('P1','P2'):
            l=next(r for r in lt if r['condition']==c and r['mode']==m)
            row.update({f'{m}_fail_units':l['official_fail'],f'{m}_loc1':l['loc_1'],f'{m}_loc2':l['loc_2'],f'{m}_loc3':l['loc_3'],f'{m}_loc_unclear':l['loc_판단 어려움']})
            cr=next(r for r in cost if r['model']=='14B' and r['condition']==c and r['task_set']=='33' and r['mode']==m and r['scope']=='전체 실행')
            row[f'{m}_mean_model_requests']=cr['model_requests_mean'];row[f'{m}_sd_model_requests']=cr['model_requests_sd']
        rows.append(row)
    return rows
def table3():
    keep=lambda r:(r['model']=='14B' and r['task_set']=='33') or (r['model']=='32B' and r['task_set']=='40')
    u=[dict(level='실행 단위',**{k:r[k] for k in ('model','task_set','condition','mode','valid_units','official_fail','loc_1','loc_2','loc_3','loc_판단 어려움')}) for r in loc_rows(TC2/'c_unit_table.csv',keep)]
    t=[dict(level='과제 다수결',**{k:r[k] for k in ('model','task_set','condition','mode','valid_tasks','task_fail','loc_1','loc_2','loc_3','loc_판단 어려움')}) for r in loc_rows(TC2/'c_task_majority_table.csv',keep)]
    return u,t
def table4():
    R=read(src(M32/'CONFIRM_32B_RESULTS.json'))['results']['primary']['rates']
    W={(r['model'],r['task_set'],r['metric'],r['condition']):r for r in csv.DictReader(open(TC/'check4_rates_wilson.csv',encoding='utf-8'))}
    rows=[];diffs=[]
    for c in COND32:
        row=dict(condition=c,task_set='40',unit='rep1 1회')
        for metric,lab in (('P1','P1_PASS'),('P2','P2_PASS'),('disc','disc')):
            x=next(z for z in R if z['metric']==metric and z['condition']==c);wr=W[('32B','40',metric,c)];w=[float(wr['wilson_lo']),float(wr['wilson_hi'])]
            rk,rn=recompute('32B',c,metric,S40,(1,));rw=wilson(rk,rn)
            if (x['successes'],x['n'])!=(rk,rn) or any(abs(a-b)>1e-5 for a,b in zip(w,rw)):diffs.append(dict(table='4',condition=c,metric=metric,file=[x['successes'],x['n'],x['rate'],w],recomputed=[rk,rn,rk/rn,rw]))
            row.update({f'{lab}_k':x['successes'],f'{lab}_n':x['n'],f'{lab}_rate':x['rate'],f'{lab}_bootstrap_lo':x['ci'][0],f'{lab}_bootstrap_hi':x['ci'][1],f'{lab}_wilson_lo':w[0],f'{lab}_wilson_hi':w[1]})
        rows.append(row)
    return rows,diffs

def write_csv(name,rows):
    keys=[];[keys.append(k) for r in rows for k in r if k not in keys]
    fmt=lambda v:f'{v:.6g}' if isinstance(v,float) else json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else '' if v is None else v
    with open(OUT/name,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();[w.writerow({k:fmt(r.get(k)) for k in keys}) for r in rows]
def main():
    cost,pairs,mm=cost_tables();print('cost done',len(cost),'exec mismatch',len(mm),flush=True)
    t1,d1=table1();t2=table2(t1,cost);t3u,t3t=table3();t4,d4=table4()
    src(TC2/'c_unit_table.csv');src(TC2/'c_task_majority_table.csv');src(TC/'check4_rates_wilson.csv')
    write_csv('cost_by_condition_mode.csv',cost);write_csv('cost_per_success.csv',pairs)
    write_csv('table1_condition_performance_33.csv',t1);write_csv('table2_two_by_two_33.csv',t2)
    write_csv('table3_failure_location_units.csv',t3u);write_csv('table3_failure_location_task_majority.csv',t3t);write_csv('table4_32b_40.csv',t4)
    out=dict(criteria_sha256=sha(OUT/'TABLE_CRITERIA.md'),script_sha256=sha(Path(__file__)),sources=SRC,sets=dict(S33=S33,S40=S40),
             exec_count_mismatch_units=mm,diffs=d1+d4,cost=cost,cost_per_success=pairs,table1=t1,table2=t2,table3_units=t3u,table3_task=t3t,table4=t4)
    (OUT/'THESIS_TABLES.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
    print('diffs',d1+d4)
if __name__=='__main__':main()
