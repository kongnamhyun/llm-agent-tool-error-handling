"""E2 GPU 대기(사용자 결정 2026-12-05, 서버 설정은 바꾸지 않음). 읽기 전용: nvidia-smi 조회만 한다. 모델·네트워크 호출 없음.
사용: python gpu_wait.py <model_key>. 계획 파일의 gpu_policy와 models[key].gpu_required_bytes를 쓴다.
GPU(계획의 server.gpu UUID)의 memory.free(MiB)×1,048,576 ≥ 필요 바이트이면 exit 0. 아니면 interval_sec마다 다시 확인한다.
확인할 때마다 시각·여유 메모리·필요량·그 GPU의 프로세스(PID, 사용 MiB)를 m_<key>/GPU_WAIT.jsonl에 한 줄씩 남긴다. 상한 시각을 넘기면 exit 3."""
import json,subprocess,sys,time,hashlib
from datetime import datetime,timezone,timedelta
from pathlib import Path
E2=Path(__file__).resolve().parent;key=sys.argv[1]
P=E2/'EXPERIMENT_PLAN_E2_32B.json';assert hashlib.sha256(P.read_bytes()).hexdigest()==(E2/'EXPERIMENT_PLAN_E2_32B.sha256').read_text().strip()
d=json.loads(P.read_text());m=d['models'][key];g=d['gpu_policy'];uuid=m['server']['gpu'];need=m['gpu_required_bytes']
deadline=datetime.fromisoformat(g['deadline']);log=E2/f'm_{key}'/'GPU_WAIT.jsonl'
def q(args):return subprocess.check_output(['nvidia-smi',*args,'--format=csv,noheader,nounits'],text=True)
while True:
    nowk=datetime.now(timezone(timedelta(hours=9)))
    if nowk>=deadline:      # 상한 시각 이후에는 여유와 관계없이 시작하지 않는다
        rec=dict(at=datetime.now(timezone.utc).isoformat(),at_kst=nowk.isoformat(timespec='seconds'),model_key=key,past_deadline=True,enough=None)
        with log.open('a') as f:f.write(json.dumps(rec,ensure_ascii=False)+'\n')
        print(json.dumps(rec,ensure_ascii=False),flush=True);sys.exit(3)
    rec=dict(at=datetime.now(timezone.utc).isoformat(),model_key=key,gpu=uuid,required_bytes=need)
    try:
        row=[l.split(', ') for l in q(['--query-gpu=uuid,memory.used,memory.free']).strip().splitlines() if l.startswith(uuid)]
        assert len(row)==1,'gpu not found';rec.update(used_mib=int(row[0][1]),free_mib=int(row[0][2]))
        rec['free_bytes']=rec['free_mib']*1048576;rec['enough']=rec['free_bytes']>=need
        rec['processes']=[dict(pid=int(a),used_mib=int(c)) for a,b,c in (l.split(', ') for l in q(['--query-compute-apps=pid,gpu_uuid,used_memory']).strip().splitlines() if l) if b==uuid]
    except Exception as e:rec.update(error=type(e).__name__+': '+str(e),enough=False)
    rec['at_kst']=nowk.isoformat(timespec='seconds')
    with log.open('a') as f:f.write(json.dumps(rec,ensure_ascii=False)+'\n')
    print(json.dumps(rec,ensure_ascii=False),flush=True)
    if rec['enough']:sys.exit(0)
    time.sleep(g['interval_sec'])
