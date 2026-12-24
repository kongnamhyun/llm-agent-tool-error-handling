"""5.7절 신뢰성 수치 추출 (2026-11-24). 원본 CSV·JSON의 값을 그대로 옮긴다. 계산은 불일치 수(합)와 유의 여부(p<0.05) 비교뿐이다. 모델 호출 없음."""
import csv,hashlib,json
from pathlib import Path
R=Path('<DATA_DIR>');OUT=R/'thesis_facts_20261124'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();SRC={}
def src(p):SRC[str(p)]=sha(p);return p
C2=list(csv.DictReader(open(src(R/'thesis_checks_20261118/check2_table.csv'),encoding='utf-8')))
real=[]
for r in C2:
    if (r['model'],r['task_set']) in (('14B','33'),('32B','40'),('14B','48'),('32B','48')):
        real.append(dict(model=r['model'],task_set=r['task_set'],condition=r['condition'],mode=r['mode'],units=r['units'],official_pass=r['official_pass'],
                         pass_and_ok=r['pass_and_ok'],pass_but_fail=r['pass_but_fail'],pass_unclear=r['pass_unclear'],fail_but_ok=r['fail_but_ok'],
                         mismatch=int(r['pass_but_fail'])+int(r['fail_but_ok']),pass_and_ok_noC1=r['pass_and_ok_noC1'],pass_but_fail_noC1=r['pass_but_fail_noC1'],
                         pass_unclear_noC1=r['pass_unclear_noC1'],fail_but_ok_noC1=r['fail_but_ok_noC1'],mismatch_noC1=int(r['pass_but_fail_noC1'])+int(r['fail_but_ok_noC1'])))
flip=list(csv.DictReader(open(src(R/'thesis_checks_20261118/check3_impact_33.csv'),encoding='utf-8')))
sens=[]
M=json.load(open(src(R/'main_c1_14b_20261113/MAIN_RESULTS_20261116.json')))['results']
prim={(x['metric'],x['condition'],x['control']):x for x in M['primary']['comparisons']}
for k in ('primary','all48','p0_3of3','excl_echo'):
    for x in M[k]['comparisons']:
        if x['metric']!='disc':continue
        p=prim[(x['metric'],x['condition'],x['control'])]
        sens.append(dict(experiment='14B main (8 primary comparisons, Holm 8)',set=k,n_tasks=M[k]['n_tasks'],condition=x['condition'],control=x['control'],b=x['b_cond_only'],c=x['c_control_only'],
                         p_exact=x['p_exact'],p_holm=x['p_holm'],significant_005=x['p_holm']<0.05,same_significance_as_primary=(x['p_holm']<0.05)==(p['p_holm']<0.05)))
C=json.load(open(src(R/'confirm_c1_32b_20261116/CONFIRM_32B_RESULTS.json')))['results']
ck=list(C['primary']['comparisons'][0]);bk=[k for k in ck if k.startswith('b')][0];cc=[k for k in ck if k.startswith('c_')][0];hk=[k for k in ck if 'holm' in k][0]
cp={(x['metric'],x['condition'],x['control']):x for x in C['primary']['comparisons']}
for k in C:
    for x in C[k]['comparisons']:
        if x['metric']!='disc':continue
        p=cp[(x['metric'],x['condition'],x['control'])]
        sens.append(dict(experiment='32B confirm (2 primary comparisons, Holm 2)',set=k,n_tasks=C[k]['n_tasks'],condition=x['condition'],control=x['control'],b=x[bk],c=x[cc],p_exact=x['p_exact'],p_holm=x[hk],
                         significant_005=x[hk]<0.05,same_significance_as_primary=(x[hk]<0.05)==(p[hk]<0.05)))
S=json.load(open(src(R/'strongrule_c1_14b_20261123/S5H_RESULTS.json')))['results']
sp={(x['metric'],x['condition'],x['control']):x for x in S['primary']['comparisons']}
for k in S:
    for x in S[k]['comparisons']:
        if x['metric']!='disc':continue
        p=sp[(x['metric'],x['condition'],x['control'])]
        sens.append(dict(experiment='S5h additional (2 comparisons, Holm 2)',set=k,n_tasks=len(json.load(open(R/'strongrule_c1_14b_20261123/S5H_RESULTS.json'))['sets'][k]),condition=x['condition'],control=x['control'],
                         b=x['b_S5h_only'],c=x['c_control_only'],p_exact=x['p_exact'],p_holm=x['p_holm_2'],significant_005=x['p_holm_2']<0.05,same_significance_as_primary=(x['p_holm_2']<0.05)==(p['p_holm_2']<0.05)))
def w(name,rows):
    keys=list(rows[0])
    with open(OUT/name,'w',newline='',encoding='utf-8') as f:
        wr=csv.DictWriter(f,fieldnames=keys);wr.writeheader();wr.writerows(rows)
w('reliability_real_criteria.csv',real);w('reliability_drop_flip_upper_bound.csv',flip);w('reliability_sensitivity.csv',sens)
json.dump(dict(script_sha256=sha(__file__),sources=SRC,real_criteria=real,drop_flip=flip,sensitivity=sens),open(OUT/'RELIABILITY_FACTS.json','w'),ensure_ascii=False,indent=1)
print(len(real),len(flip),len(sens),[k for k in C],[k for k in S])
