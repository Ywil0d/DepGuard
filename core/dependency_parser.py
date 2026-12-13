import tomllib
from packaging.requirements import Requirement, InvalidRequirement
from packaging.utils import canonicalize_name
from packaging.version import Version, InvalidVersion

def parse_requirements_txt(content):
    rows=[]
    for line in content.splitlines():
        line=line.strip().split(' #',1)[0].strip()
        if not line or line.startswith(('#','-')): continue
        try: r=Requirement(line)
        except InvalidRequirement: continue
        specs=list(r.specifier)
        pinned=len(specs)==1 and specs[0].operator=='==' and '*' not in specs[0].version and not r.url
        version=specs[0].version if pinned else 'Unknown'
        rows.append(dict(name=canonicalize_name(r.name),version=version,is_pinned=pinned, constraint=str(r.specifier), marker=str(r.marker or ''),note='Bildirilen kesin sürüm' if pinned else 'Kesin sürüm bilinmiyor'))
    return rows

def parse_pyproject_toml(content):
    data=tomllib.loads(content)
    deps=data.get('project',{}).get('dependencies',[])
    if not deps:
        deps=[]
        for n,c in data.get('tool',{}).get('poetry',{}).get('dependencies',{}).items():
            if n.lower()=='python': continue
            if isinstance(c,dict): c=c.get('version','*')
            if not isinstance(c,str): continue
            try: Version(c); deps.append(f'{n}=={c}')
            except InvalidVersion:
                if c.startswith(('^','~')) and not c.startswith('~='):
                    try:
                        v=Version(c[1:]); p=list(v.release)+[0,0]; a,b,d=p[:3]
                        upper=f'{a+1}.0' if c[0]=='^' and a else (f'0.{b+1}' if c[0]=='^' and b else (f'0.0.{d+1}' if c[0]=='^' else f'{a}.{b+1}'))
                        if c[0]=='~': upper=f'{a+1}.0' if len(v.release)==1 else f'{a}.{b+1}'
                        deps.append(f'{n}>={v},<{upper}')
                    except InvalidVersion: deps.append(n)
                elif c.startswith(('<','>','=','!','~')): deps.append(n+c)
                else: deps.append(n)
    return parse_requirements_txt('\n'.join(deps))
