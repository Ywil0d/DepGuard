from datetime import datetime, timezone
import requests
from packaging.version import Version, InvalidVersion
from .dependency_parser import parse_requirements_txt,parse_pyproject_toml
from .osv_scanner import check_package_vulnerabilities

def collect_packages(files):
    result={}
    for path,content in files.items():
        parser=parse_pyproject_toml if path.endswith('pyproject.toml') else parse_requirements_txt
        for row in parser(content):
            key=(row['name'],row['version'],row['constraint'],row['marker'])
            if key not in result: result[key]={**row,'source':path}
            elif path not in result[key]['source'].split('; '): result[key]['source']+='; '+path
    return list(result.values())

def pypi_metadata(name,version,now):
    try:
        r=requests.get(f'https://pypi.org/pypi/{name}/json',timeout=12);r.raise_for_status();data=r.json();latest=data['info']['version']; dates=[]
        for f in data.get('releases',{}).get(version,[]):
            if f.get('upload_time_iso_8601'): dates.append(datetime.fromisoformat(f['upload_time_iso_8601'].replace('Z','+00:00')))
        return {'latest':latest,'age_days':(now-min(dates)).days if dates else None,'outdated':Version(version)<Version(latest) if version!='Unknown' else None,'pypi_status':'OK'}
    except (requests.RequestException,ValueError,KeyError,TypeError,InvalidVersion): return {'latest':None,'age_days':None,'outdated':None,'pypi_status':'Hata / eksik'}

def scan_packages(packages,progress=lambda a,b:None):
    now=datetime.now(timezone.utc); rows=[];cache={}
    for i,p in enumerate(packages):
        key=(p['name'],p['version'])
        if key not in cache: cache[key]={**pypi_metadata(*key,now),**check_package_vulnerabilities(*key)}
        rows.append({**p,**cache[key],'collected_at':now.isoformat()});progress(i+1,len(packages))
    # count each package/version only once, preserve all declarations
    unique={}
    for row in rows:
        key=(row['name'],row['version'])
        if key not in unique: unique[key]=row.copy()
        else:
            for field in ('source','constraint','marker'):
                unique[key][field]='; '.join(dict.fromkeys(filter(None,[unique[key][field],row[field]])))
    return list(unique.values())
