"""Main-experiment task selection (selection only; plan NOT frozen, no model call).
Rule = previous selection rule (select_p1pilot / prepare.select: ascending ID among PUBLIC_C1_PAIR_INDEX paired ids, C1 P0/P1 pair checks,
safety audit of every tool module, tool definitions present) + P2 file exists at the pinned revision with the P2 checks of
p2_baseline fetch_p2.py + P1/P2 victim match (P1 perturbs exactly one tool name, P2 has exactly one perturbed step, same tool name).
Candidates: IDs after C1_task_030 (001-030 and 089 excluded), first 48 that pass. If fewer than 48 exist, report the number (rule unchanged).
Only network use: GET of task JSON at the pinned revision (user-approved 2026-11-13). Downloads: OUT/main_candidates/data/c1/."""
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import build_opener,ProxyHandler
import yaml
from support import OUT,ROOT,REPO,read,sha,save,now
from prepare import REV,ORIGIN
from safety_review import audit_plugins

N=48
EXCLUDED={f'C1_task_{i:03d}' for i in range(1,31)}|{'C1_task_089'}
DATA=OUT/'main_candidates'/'data'/'c1'

def main():
    assert REV=='08b0239a98b0b07839d673f5bc0ef7d836db9296'
    assert not (OUT/'MAIN_TASK_SELECTION.json').exists(),'selection already done; never redo'
    index=read(ROOT/'p0_pilot_20261111/PUBLIC_C1_PAIR_INDEX.json');assert index['revision']==REV
    paired=sorted(set(index['paired_ids'])-EXCLUDED)
    defs={t['name'] for p in (REPO/'tools/definitions').glob('*.yaml') for t in (yaml.safe_load(p.read_text()) or {}).get('tools',[])}
    DATA.mkdir(parents=True,exist_ok=True);op=build_opener(ProxyHandler({}))
    review=[];downloads=[];chosen=[]
    def fetch(name):
        path=DATA/name;assert not path.exists()
        url=f'{ORIGIN}/resolve/{REV}/perturbed_tasks/c1/{name}'
        try:
            with op.open(url,timeout=30) as f:blob=f.read();final=f.url
        except HTTPError as e:
            downloads.append(dict(url=url,status=e.code,path=None,bytes=None,sha256=None));return None,None
        path.write_bytes(blob)
        downloads.append(dict(url=url,status=200,resolved_download_url=final.split('?')[0],path=str(path),bytes=len(blob),sha256=sha(path)))
        return path,json.loads(blob)
    for tid in paired:
        files={m:fetch(f'{tid}_{m}.json') for m in ['P0','P1','P2']}
        (p0,t0),(p1,t1),(p2,t2)=files['P0'],files['P1'],files['P2']
        issues=[]
        if t0 is None or t1 is None:issues.append('P0/P1 file missing')
        if t2 is None:issues.append('P2 file missing')
        alltools=set();p1v=[];p2v=[]
        if t0 is not None and t1 is not None:
            required=list(dict.fromkeys(s['tool_name'] for s in t0['execution_trace']))
            alltools|=set(required)|{s['tool_name'] for s in t1['execution_trace']}
            if t0.get('task_id')!=tid or t1.get('task_id')!=tid or t0.get('complexity')!='C1' or t1.get('complexity')!='C1':issues.append('invalid C1 pair')
            if t0.get('perturbation_mode')!='P0' or t1.get('perturbation_mode')!='P1':issues.append('mode mismatch')
            if t0['user_input']!=t1['user_input'] or t0['template_id']!=t1['template_id']:issues.append('pair input/template mismatch')
            if any(s.get('is_perturbed') for s in t0['execution_trace']):issues.append('P0 contains perturbation')
            p1v=[s for s in t1['execution_trace'] if s.get('is_perturbed')]
        else:required=[]
        if t2 is not None:
            alltools|={s['tool_name'] for s in t2['execution_trace']}
            if t2.get('task_id')!=tid or t2.get('complexity')!='C1' or t2.get('perturbation_mode')!='P2':issues.append('P2 id/complexity/mode mismatch')
            if t0 is not None and (t2['user_input']!=t0['user_input'] or t2['template_id']!=t0['template_id']):issues.append('P0/P2 input or template mismatch')
            p2v=[s for s in t2['execution_trace'] if s.get('is_perturbed')]
            if len(p2v)!=1:issues.append(f'P2 perturbed steps={len(p2v)}')
        if t1 is not None and len({s['tool_name'] for s in p1v})!=1:issues.append(f'P1 perturbed tool names={sorted({s["tool_name"] for s in p1v})}')
        if p1v and len(p2v)==1 and p2v[0]['tool_name']!=p1v[0]['tool_name']:issues.append('P1/P2 victim tool mismatch')
        safety=audit_plugins(alltools) if alltools else dict(issues=[],modules={})
        issues+=safety['issues']
        if any(n not in defs for n in alltools):issues.append('missing tool definition')
        item=dict(task_id=tid,exclusion_reasons=issues,selected=not issues,required_tools=required,
                  P1_victims=[dict(step=s['step'],tool=s['tool_name'],output=s.get('output'),status=s.get('status'),error_message=s.get('error_message')) for s in p1v],
                  P2_victim=(dict(step=p2v[0]['step'],tool=p2v[0]['tool_name'],output=p2v[0].get('output'),status=p2v[0].get('status'),error_message=p2v[0].get('error_message')) if len(p2v)==1 else None),
                  same_error_output_P1_P2=(bool(p1v) and len(p2v)==1 and p1v[0].get('output')==p2v[0].get('output')),
                  path=str(p0) if p0 else None,sha256=sha(p0) if p0 else None,P1_path=str(p1) if p1 else None,P1_sha256=sha(p1) if p1 else None,
                  P2_path=str(p2) if p2 else None,P2_sha256=sha(p2) if p2 else None,audited_modules=safety['modules'])
        review.append(item)
        if not issues:chosen.append(item)
        if len(chosen)==N:break
    out=dict(source=ORIGIN,revision=REV,selected_at=now(),rule=__doc__,excluded_ids=sorted(EXCLUDED),requested=N,selected_count=len(chosen),
             enough=len(chosen)==N,task_order=[c['task_id'] for c in chosen],selected=chosen,reviewed=review,downloads=downloads,
             last_reviewed_id=review[-1]['task_id'] if review else None,model_calls_during_selection=0,
             note='Selection only. The main-experiment plan is not frozen and nothing is run until the user approves.')
    save(OUT/'MAIN_TASK_SELECTION.json',out)
    for r in review:print(r['task_id'],'SELECTED' if r['selected'] else 'excluded',r['exclusion_reasons'],
                          (r['P2_victim'] or {}).get('tool'),[v['tool'] for v in r['P1_victims']])
    print('selected',len(chosen),'of requested',N,'reviewed',len(review),'downloads',len(downloads))
if __name__=='__main__':main()
