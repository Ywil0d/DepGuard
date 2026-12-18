import ast
import configparser
import re
from pathlib import PurePosixPath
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


def dependency_file_kind(path):
    """Identify supported Python dependency declarations, not arbitrary text files."""
    parts=PurePosixPath(path.replace(chr(92), '/')).parts
    if not parts:
        return None
    name=parts[-1].lower()
    if name in ('pyproject.toml','setup.cfg','setup.py','pipfile'):
        return name
    if re.fullmatch(r'(requirements([._-][a-z0-9_.-]+)?|[a-z0-9_.-]+[-_]requirements)\.(txt|in)',name):
        return 'requirements'
    if name.endswith(('.txt','.in')) and any(x.lower() in ('requirements','requirement') for x in parts[:-1]):
        if not name.startswith(('constraints','readme')):
            return 'requirements'
    return None


def parse_setup_cfg(content):
    config=configparser.ConfigParser(interpolation=None)
    try:
        config.read_string(content)
    except configparser.Error as exc:
        raise ValueError(f'setup.cfg okunamadı: {exc}') from exc
    return parse_requirements_txt(config.get('options','install_requires',fallback=''))


def parse_setup_py(content):
    """Only inspect static literal declarations; never execute repository Python."""
    try:
        tree=ast.parse(content)
    except SyntaxError as exc:
        raise ValueError(f'setup.py okunamadı: {exc.msg}') from exc
    literals={}
    for statement in tree.body:
        if isinstance(statement,ast.Assign):
            try:
                value=ast.literal_eval(statement.value)
            except (ValueError,TypeError,SyntaxError):
                continue
            for target in statement.targets:
                if isinstance(target,ast.Name):
                    literals[target.id]=value
    requirements=[]
    for node in ast.walk(tree):
        if not isinstance(node,ast.Call):
            continue
        if not (isinstance(node.func,ast.Name) and node.func.id=='setup' or
                isinstance(node.func,ast.Attribute) and node.func.attr=='setup'):
            continue
        for keyword in node.keywords:
            if keyword.arg!='install_requires':
                continue
            try:
                value=literals.get(keyword.value.id) if isinstance(keyword.value,ast.Name) else ast.literal_eval(keyword.value)
            except (ValueError,TypeError,SyntaxError):
                continue
            if isinstance(value,(list,tuple)):
                requirements.extend(v for v in value if isinstance(v,str))
    return parse_requirements_txt('\n'.join(requirements))


def parse_pipfile(content):
    data=tomllib.loads(content)
    rows=[]
    for section in ('packages','dev-packages'):
        for name,value in data.get(section,{}).items():
            if isinstance(value,dict):
                version=value.get('version','*')
                if any(k in value for k in ('git','path','file','url')):
                    version='*'
                extras=value.get('extras',[])
                marker=value.get('markers','')
            else:
                version=value
                extras=[]
                marker=''
            if not isinstance(version,str):
                continue
            if version in ('*',''):
                version=''
            elif not version.startswith(('=','<','>','!','~')):
                # Pipfile versions are normally specifiers; unrecognized constraints remain unknown.
                version=''
            label=name+('['+','.join(extras)+']' if extras else '')
            rows.append(label+version+('; '+marker if marker else ''))
    return parse_requirements_txt('\n'.join(rows))
