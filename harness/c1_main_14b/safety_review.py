"""Unchanged static plugin safety audit copied from prior selection; no network or runner."""
import ast
from support import REPO, sha

def audit_plugins(names):
    allowed={'__future__','datetime','time','json','hashlib','math','re','typing','collections','random','uuid'}
    pending=list(names);seen={};issues=[]
    while pending:
        name=pending.pop()
        if name in seen:continue
        p=REPO/'tools/plugins'/(name+'.py')
        if not p.is_file():issues.append('missing plugin:'+name);continue
        tree=ast.parse(p.read_text());deps=[]
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):
                for alias in node.names:
                    if alias.name.split('.')[0] not in allowed:issues.append(name+':unapproved import:'+alias.name)
            if isinstance(node,ast.ImportFrom):
                module=node.module or ''
                if module=='tools.plugins':deps += [a.name for a in node.names]
                elif module.split('.')[0] not in allowed:issues.append(name+':unapproved import:'+module)
            if isinstance(node,ast.Call):
                func=ast.unparse(node.func)
                if isinstance(node.func,ast.Name) and node.func.id in {'open','eval','exec','compile','__import__'}:issues.append(name+':unsafe call:'+func)
                if isinstance(node.func,ast.Attribute) and node.func.attr in {'write','write_text','write_bytes','unlink','rmdir','mkdir','rename','rmtree','system','popen','connect','urlopen'}:issues.append(name+':unsafe call:'+func)
        seen[name]={'path':str(p),'sha256':sha(p),'local_dependencies':deps,
                    'safety_scope':'stdlib transforms/hardcoded simulated data and in-memory context only; no production I/O'}
        pending.extend(deps)
    return dict(safe=not issues,issues=sorted(set(issues)),modules=seen)
