"""E2 32B 사후 추가(사용자 승인 2026-12-05) 실행 폴더 m_32b 생성. 모델 호출 없음.
m_14b의 코드(*.py)와 local_config.json을 복사해 다음만 바꾼다: support.py의 MODEL_KEY·MODEL_NAME·DIGEST·PLAN_FILE, local_config.json의 agent.model·output_dir.
루트 스크립트 gpu_wait.py·ps_check.py·launch_e2.sh는 계획 파일 이름(과 launch의 모델 목록·PID/로그 파일 이름)만 바꾼 _32b 사본을 만든다. 바뀐 부분은 CODE_DIFF_32B.patch."""
import json,shutil
from pathlib import Path
E2=Path(__file__).resolve().parent;S=E2/'m_14b';D=E2/'m_32b';assert not D.exists();D.mkdir()
def sub(t,o,n):assert t.count(o)==1,o;return t.replace(o,n)
for f in sorted(S.glob('*.py')):shutil.copy2(f,D/f.name)
t=(S/'support.py').read_text()
t=sub(t,"MODEL_KEY='14b'   # c2_e2_20261204: 이 폴더의 모델\nMODEL_NAME='qwen2.5:14b'\nDIGEST='7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6'\n",
      "MODEL_KEY='32b'   # c2_e2_20261204 32B 사후 추가(2026-12-05): 이 폴더의 모델\nMODEL_NAME='qwen2.5:32b'\nDIGEST='9f13ba1299afea09d9a956fc6a85becc99115a6d596fae201a5487a03bdc4368'   # confirm_c1_32b_20261116·s5h_posthoc_c1_32b_20261201과 같음\n")
t=sub(t,"PLAN_FILE='../EXPERIMENT_PLAN_E2.json'      # c2_e2_20261204: 세 모델 공통 계획 파일(c2_e2_20261204/). plan()은 models[MODEL_KEY]를 위에 합친다\n",
      "PLAN_FILE='../EXPERIMENT_PLAN_E2_32B.json'  # c2_e2_20261204 32B 사후 추가: 별도 계획 파일. plan()은 models[MODEL_KEY]를 위에 합친다\n")
(D/'support.py').write_text(t)
c=json.loads((S/'local_config.json').read_text());c['agent']['model']='qwen2.5:32b';c['data']['output_dir']=str(D/'results')
(D/'local_config.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
for f in ['gpu_wait.py','ps_check.py']:
    t=(E2/f).read_text();t=t.replace("E2/'EXPERIMENT_PLAN_E2.json'","E2/'EXPERIMENT_PLAN_E2_32B.json'").replace("E2/'EXPERIMENT_PLAN_E2.sha256'","E2/'EXPERIMENT_PLAN_E2_32B.sha256'")
    assert t.count('EXPERIMENT_PLAN_E2_32B')==2;(E2/f.replace('.py','_32b.py')).write_text(t)
t=(E2/'launch_e2.sh').read_text()
for o,n in [('EXPERIMENT_PLAN_E2.json','EXPERIMENT_PLAN_E2_32B.json'),('EXPERIMENT_PLAN_E2.sha256','EXPERIMENT_PLAN_E2_32B.sha256'),('for k in 14b glm nemo;','for k in 32b;'),
            ('gpu_wait.py','gpu_wait_32b.py'),('ps_check.py','ps_check_32b.py'),('DRIVER_PID','DRIVER_PID_32B'),('launch_chain.log','launch_chain_32b.log'),
            ('# c2_e2_20261204 실행.','# c2_e2_20261204 32B 사후 추가 실행(사용자 승인 2026-12-05).'),('모델 순서: 14b → glm → nemo.','모델: 32b만.')]:
    assert o in t,o;t=t.replace(o,n)
(E2/'launch_e2_32b.sh').write_text(t);(E2/'launch_e2_32b.sh').chmod(0o755)
print('built')
