import re
from urllib.parse import urlsplit, quote
import requests
from core.dependency_parser import dependency_file_kind

def parse_repo_url(value):
    value=value.strip().rstrip('/')
    if '://' in value:
        u=urlsplit(value)
        if u.scheme!='https' or u.netloc.lower()!='github.com' or u.query or u.fragment: raise ValueError('Geçerli bir GitHub HTTPS adresi girin.')
        value=u.path.strip('/')
    if value.endswith('.git'): value=value[:-4]
    if not re.fullmatch(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+',value): raise ValueError('Depo biçimi: owner/repo')
    return tuple(value.split('/'))

def fetch_dependency_files(owner,repo):
    headers={'Accept':'application/vnd.github+json','User-Agent':'DepGuard'}
    base=f'https://api.github.com/repos/{owner}/{repo}'
    r=requests.get(base,headers=headers,timeout=15);r.raise_for_status()
    branch=r.json()['default_branch']
    r=requests.get(f'{base}/git/trees/{quote(branch,safe="")}',params={'recursive':1},headers=headers,timeout=20);r.raise_for_status()
    tree=r.json()
    paths=sorted([x['path'] for x in tree.get('tree',[]) if x['type']=='blob' and dependency_file_kind(x['path'])],key=lambda x:(x.count('/'),x.lower()))
    if tree.get('truncated') and not paths:
        raise ValueError('GitHub depo ağacı eksik döndü. Bağımlılık dosyasını doğrudan yükleyin.')
    files={}
    for path in paths[:10]:
        r=requests.get(f'{base}/contents/{quote(path,safe="/")}',params={'ref':branch},headers={**headers,'Accept':'application/vnd.github.raw+json'},timeout=15);r.raise_for_status();files[path]=r.text
    return files
