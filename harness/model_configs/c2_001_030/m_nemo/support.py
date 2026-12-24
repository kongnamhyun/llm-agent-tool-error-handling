"""Local-only safety and immutable-plan helpers for this isolated experiment."""
import hashlib
import ipaddress
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

OUT=Path(__file__).resolve().parent
ROOT=Path('<DATA_DIR>').resolve()   # c2_e2_20261204: 하위 폴더라 고정 경로
REPO=ROOT/'ToolMaze'
PILOT=ROOT/'p0_pilot_20261111'
COMMIT='f8620d841b67a72ac921caee9df87af6ab9befbb'
MODEL_KEY='nemo'   # c2_e2_20261204: 이 폴더의 모델
MODEL_NAME='nemotron-3-nano:30b-a3b-q4_K_M'
DIGEST='b725f11174073334edd0c2ff396b8d4e66d7dab22a5a63717ccad5a08a270cf1'
REQUEST_EXTRA={'reasoning_effort': 'none'}   # model2_nemotron3nano_20261126과 같음(사용자 결정 2026-11-25, 추론 비활성화)
EXCLUDED={f'C1_task_{i:03d}' for i in range(1,19)}|{'C1_task_089'}

def now(): return datetime.now(timezone.utc).isoformat()
def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def append(p,v):
    with p.open('a') as f: f.write(json.dumps(v,ensure_ascii=False,allow_nan=False)+'\n')
def jsonl(p): return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
PLAN_FILE='../EXPERIMENT_PLAN_E2.json'      # c2_e2_20261204: 세 모델 공통 계획 파일(c2_e2_20261204/). plan()은 models[MODEL_KEY]를 위에 합친다
def plan():
    p=OUT/PLAN_FILE
    assert sha(p)==(OUT/PLAN_FILE.replace('.json','.sha256')).read_text().strip()
    d=read(p);d={**d,**d['models'][MODEL_KEY]}
    assert sha(OUT/'local_config.json')==d['config_sha256']
    for task in d['tasks']:
        assert sha(Path(task['path']))==task['sha256']
        for name,meta in task['audited_modules'].items(): assert sha(Path(meta['path']))==meta['sha256']
    return d

def install_guard(allowed_port=None):
    state={'network':allowed_port is not None}
    def guard(event,args):
        if event=='socket.getaddrinfo':
            host,port=args[:2]
            if not(state['network'] and host=='127.0.0.1' and port==allowed_port):
                raise PermissionError('Only chosen loopback Ollama is permitted')
        if event=='socket.connect':
            address=args[1]
            ok=(state['network'] and isinstance(address,tuple) and len(address)>=2
                and ipaddress.ip_address(address[0]).is_loopback and address[1]==allowed_port)
            if not ok: raise PermissionError('External/offline network forbidden')
        if event in ('subprocess.Popen','os.system','os.posix_spawn','os.fork'):
            raise PermissionError('Child processes forbidden inside experiment worker/mock')
        if event=='open':
            path,mode,flags=args
            if not isinstance(path,(str,bytes,os.PathLike)): return
            p=Path(os.fsdecode(path)).resolve()
            write=(isinstance(mode,str) and any(x in mode for x in 'wax+')) or (
                isinstance(flags,int) and flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
            if write and not p.is_relative_to(OUT): raise PermissionError('Only new experiment folder writable')
        if event in ('os.mkdir','os.remove','os.rmdir','os.rename','os.link','os.symlink','os.truncate'):
            for path in args[:2] if event in ('os.rename','os.link','os.symlink') else args[:1]:
                if isinstance(path,(str,bytes,os.PathLike)) and not Path(os.fsdecode(path)).resolve().is_relative_to(OUT):
                    raise PermissionError('Existing files immutable')
    sys.addaudithook(guard)
    return state

def snapshot():
    paths={p for p in ROOT.rglob('*') if p.is_file() and not p.is_relative_to(OUT)}
    paths.update(Path(p) for p in read(ROOT/'records/ai_tutor_preservation_before.json') if Path(p).is_file())
    return {str(p):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(paths)}
