"""E2-R 합산 50과제(C2_task_001~050) 분석 래퍼(읽기 전용, 모델·네트워크 호출 없음). 결과를 보기 전에 작성했다(2026-12-09).
001~030: E2 기록(14B·GLM·Nemotron은 c2_e2_20261204/m_*, 계획 EXPERIMENT_PLAN_E2.json; 32B는 m_32b, 계획 EXPERIMENT_PLAN_E2_32B.json).
031~050: E2-R 기록(e2r/m_*, 계획 EXPERIMENT_PLAN_E2R.json).
방법: 원 기록은 읽기만 한다. e2r/combined_view/m_<k>/에 두 기록의 UNIT_LOG_P0·main.jsonl을 이어 붙인 새 파일과 RUN_STATE(둘 다 completed일 때만 completed),
단위 폴더로 가는 심볼릭 링크를 만들고, ../analyze_e2.py(sha 3cd3e15a…, 수정 없음)의 모듈 전역 E2·PLAN·TASKS·G를 바꿔 model_analysis를 실행한다.
네 비교의 McNemar+Holm은 "이미 결과를 본 001~030을 포함한 참고 검정"이다. 출력: e2r/ANALYSIS_E2R_COMBINED.json(있으면 중단).
selftest: 001~030만으로 같은 방법을 돌려(e2r/selftest_view, e2r/SELFTEST_OLD_ONLY.json) 기존 ANALYSIS_E2.json·ANALYSIS_E2_32B.json의 표·검정과 같은지 확인한다."""
import hashlib,json,os,sys
from pathlib import Path
D=Path(__file__).resolve().parent;E2=D.parent;sys.path.insert(0,str(E2))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def jsonl(p):p=Path(p);return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
assert sha(E2/'analyze_e2.py')=='3cd3e15a8b005154d865672b0e97bbc0c473726895e1693c08a6998e3c8a2245'
def plan(p,s):assert sha(p)==Path(s).read_text().strip();return read(p)
P_E2=plan(E2/'EXPERIMENT_PLAN_E2.json',E2/'EXPERIMENT_PLAN_E2.sha256');P_32=plan(E2/'EXPERIMENT_PLAN_E2_32B.json',E2/'EXPERIMENT_PLAN_E2_32B.sha256')
OLD={'14b':(E2/'m_14b',P_E2),'glm':(E2/'m_glm',P_E2),'nemo':(E2/'m_nemo',P_E2),'32b':(E2/'m_32b',P_32)}
def build_view(view,parts):
    assert not view.exists()
    for k,srcs in parts.items():
        V=view/f'm_{k}';V.mkdir(parents=True)
        for ph in ('P0','main'):
            rows=[];st=[]
            for S in srcs:
                rows+=jsonl(S/f'UNIT_LOG_{ph}.jsonl');s=read(S/f'RUN_STATE_{ph}.json') if (S/f'RUN_STATE_{ph}.json').exists() else {'status':'missing'};st.append(s['status'])
                for r in jsonl(S/f'UNIT_LOG_{ph}.jsonl'):
                    rel=Path(r['phase'])/r['strategy']/r['mode']/f"rep{r['rep']}"/'runs'/r['task_id']
                    if (S/rel).exists():(V/rel).parent.mkdir(parents=True,exist_ok=True);os.symlink(S/rel,V/rel)
            (V/f'UNIT_LOG_{ph}.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
            (V/f'RUN_STATE_{ph}.json').write_text(json.dumps(dict(status='completed' if all(x=='completed' for x in st) else 'parts:'+','.join(st),parts=[str(S) for S in srcs],part_status=st),ensure_ascii=False))
def run(view,parts,plans,keys):
    import analyze_e2 as A
    tasks=[t for p in plans for t in p['tasks']];ids=[t['task_id'] for t in tasks];assert len(ids)==len(set(ids))
    for p in plans:assert p['s6h']['guidance_sentence']==plans[0]['s6h']['guidance_sentence'] and p['analysis']['tests']==plans[0]['analysis']['tests']
    PL=dict(plans[-1]);PL['tasks']=tasks;PL['models']={k:{'model':next(p['models'][k]['model'] for p in plans if k in p['models'])} for k in keys}
    A.E2=view;A.PLAN=PL;A.TASKS={t['task_id']:t for t in tasks};A.G=PL['s6h']['guidance_sentence']
    return {k:A.model_analysis(k) for k in keys}
if __name__=='__main__':
    keys=['14b','glm','nemo','32b']
    if sys.argv[1:]==['selftest']:
        view=D/'selftest_view';out=D/'SELFTEST_OLD_ONLY.json';assert not out.exists()
        build_view(view,{k:[OLD[k][0]] for k in keys})
        res={k:run(view,{},[OLD[k][1]],[k])[k] for k in keys};res=json.loads(json.dumps(res,ensure_ascii=False,default=str))   # 저장 형식과 같게(정수 키→문자열)
        ref={**read(E2/'ANALYSIS_E2.json')['models'],**read(E2/'ANALYSIS_E2_32B.json')['models']}
        cmp={k:dict(tables=res[k]['tables']==ref[k]['tables'],tests=res[k]['tests']==ref[k]['tests'],p0_passed=res[k]['p0_passed']==ref[k]['p0_passed'],s6h=res[k]['s6h_verification']==ref[k]['s6h_verification']) for k in keys}
        out.write_text(json.dumps(dict(compare_with_existing=cmp),ensure_ascii=False,indent=1)+'\n');print(cmp);sys.exit(0)
    P_R=plan(D/'EXPERIMENT_PLAN_E2R.json',D/'EXPERIMENT_PLAN_E2R.sha256')
    out=D/'ANALYSIS_E2R_COMBINED.json';assert not out.exists()
    view=D/'combined_view';build_view(view,{k:[OLD[k][0],D/f'm_{k}'] for k in keys})
    res={k:run(view,{},[OLD[k][1],P_R],[k])[k] for k in keys}
    out.write_text(json.dumps(dict(task_set='C2_task_001~050 (001~030 E2/E2 32B 기록 + 031~050 E2-R 기록)',
        tests_note='네 비교의 McNemar+Holm은 이미 결과를 본 001~030을 포함한 참고 검정',plans={'E2':sha(E2/'EXPERIMENT_PLAN_E2.json'),'E2_32B':sha(E2/'EXPERIMENT_PLAN_E2_32B.json'),'E2R':sha(D/'EXPERIMENT_PLAN_E2R.json')},
        models=res),ensure_ascii=False,indent=1,default=str)+'\n')
    for k,v in res.items():print(k,{x:v.get(x) for x in ('p0_state','main_state','executed_runs','p0_pass_groups')})
