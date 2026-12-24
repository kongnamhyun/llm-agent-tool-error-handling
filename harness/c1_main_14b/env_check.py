"""Metadata-only environment check (GET version/tags/ps, POST show). No generation/load request."""
import re,subprocess
from pathlib import Path
from support import OUT,DIGEST,save,now
from prepare import local_metadata
env=local_metadata(show=True)
safe_env={};pid=None
try:
    m=re.search(r'pid=(\d+)',subprocess.check_output(['ss','-ltnp','sport = :11436'],text=True));pid=int(m.group(1)) if m else None
    if pid:
        for line in (Path('/proc')/str(pid)/'environ').read_bytes().split(b'\0'):
            k,_,v=line.partition(b'=')
            if k in [b'OLLAMA_CONTEXT_LENGTH',b'OLLAMA_NUM_PARALLEL',b'OLLAMA_KEEP_ALIVE',b'OLLAMA_HOST']:safe_env[k.decode()]=v.decode()
except (OSError,subprocess.SubprocessError) as e:safe_env['error']=str(e)
gpu=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,name,memory.total,memory.used,memory.free','--format=csv'],text=True)
env.update(server_pid=pid,selected_nonsecret_context_settings=safe_env,gpu_before=gpu,expected_digest=DIGEST)
save(OUT/'ENVIRONMENT_CHECK.json',env)
print('matches',env['matches'],'pid',pid,safe_env);print('ps',env['ps']);print(gpu)
print('show ctx',{k:v for k,v in env.get('show',{}).get('model_info',{}).items() if 'context' in k},'params',env.get('show',{}).get('parameters'))
assert env['matches']
