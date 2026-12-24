"""E2-R(사후 확장, 사용자 승인 2026-12-09) 실행 폴더 생성. 모델 호출 없음.
기존 c2_e2_20261204/m_14b·m_glm·m_nemo·m_32b의 *.py와 local_config.json을 e2r/m_*로 복사하고 다음만 바꾼다:
  support.py PLAN_FILE → '../EXPERIMENT_PLAN_E2R.json'(e2r/), local_config.json data.output_dir → e2r/m_*/results(쓰기 허용 폴더가 e2r/m_*이므로).
루트 스크립트(e2_aux.py는 그대로 복사; gpu_wait.py·ps_check.py는 계획 파일 이름만; launch_e2.sh는 E2 경로·계획 파일 이름·모델 목록)를 e2r/에 둔다.
차이는 CODE_DIFF_E2R.patch."""
import json,shutil,re
from pathlib import Path
D=Path(__file__).resolve().parent;E2=D.parent
def sub(t,o,n):assert t.count(o)==1,o;return t.replace(o,n)
for k in ('14b','glm','nemo','32b'):
    S=E2/f'm_{k}';T=D/f'm_{k}';assert not T.exists();T.mkdir()
    for f in sorted(S.glob('*.py')):shutil.copy2(f,T/f.name)
    t=(S/'support.py').read_text();line=[l for l in t.splitlines() if l.startswith('PLAN_FILE=')];assert len(line)==1
    t=sub(t,line[0],"PLAN_FILE='../EXPERIMENT_PLAN_E2R.json'     # E2-R(2026-12-09): e2r/의 계획 파일. plan()은 models[MODEL_KEY]를 위에 합친다")
    (T/'support.py').write_text(t)
    c=json.loads((S/'local_config.json').read_text());c['data']['output_dir']=str(T/'results')
    (T/'local_config.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
shutil.copy2(E2/'e2_aux.py',D/'e2_aux.py');shutil.copy2(E2/'mock_e2.py',D/'mock_e2.py')
for f in ('gpu_wait.py','ps_check.py'):
    t=(E2/f).read_text().replace("'EXPERIMENT_PLAN_E2.json'","'EXPERIMENT_PLAN_E2R.json'").replace("'EXPERIMENT_PLAN_E2.sha256'","'EXPERIMENT_PLAN_E2R.sha256'")
    assert t.count('EXPERIMENT_PLAN_E2R')==2;(D/f).write_text(t)
t=(E2/'launch_e2.sh').read_text()
for o,n in [('export E2=<DATA_DIR>/c2_e2_20261204;','export E2=<DATA_DIR>/c2_e2_20261204/e2r;'),
            ('EXPERIMENT_PLAN_E2.json','EXPERIMENT_PLAN_E2R.json'),('EXPERIMENT_PLAN_E2.sha256','EXPERIMENT_PLAN_E2R.sha256'),
            ('for k in 14b glm nemo; do for p','for k in 14b glm nemo 32b; do for p'),('  for k in 14b glm nemo; do\n','  for k in 14b glm nemo 32b; do\n'),
            ('# c2_e2_20261204 실행.','# c2_e2_20261204 E2-R 실행(사후 확장, 사용자 승인 2026-12-09).'),('모델 순서: 14b → glm → nemo.','모델 순서: 14b → glm → nemo → 32b.'),
            ('(10분 간격, 상한 2026-12-06 23:59 KST)','(10분 간격, 상한 2026-12-11 23:59 KST)')]:
    assert t.count(o)==1,o;t=t.replace(o,n)
(D/'launch_e2r.sh').write_text(t);(D/'launch_e2r.sh').chmod(0o755)
print('built')
