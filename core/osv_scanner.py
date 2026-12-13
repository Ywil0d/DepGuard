import requests

def check_package_vulnerabilities(package_name,version):
    if not version or version=='Unknown': return {'status':'Sürüm bilinmiyor','vulns':[],'error':None}
    try:
        payload={'package':{'name':package_name,'ecosystem':'PyPI'},'version':version}; out={}; seen=set()
        while True:
            r=requests.post('https://api.osv.dev/v1/query',json=payload,timeout=20);r.raise_for_status(); data=r.json()
            for v in data.get('vulns',[]):
                if v.get('withdrawn'): continue
                severity=str((v.get('database_specific') or {}).get('severity','UNKNOWN')).upper()
                if severity not in ('LOW','MEDIUM','HIGH','CRITICAL'): severity='UNKNOWN'
                id=v['id'];out[id]={'id':id,'severity':severity,'summary':v.get('summary') or 'Açıklama yok','aliases':', '.join(v.get('aliases',[]))}
            nxt=data.get('next_page_token')
            if not nxt: break
            if nxt in seen: raise ValueError('Tekrarlanan sayfa anahtarı')
            seen.add(nxt);payload['page_token']=nxt
        return {'status':'Doğrulandı','vulns':list(out.values()),'error':None}
    except (requests.RequestException,ValueError,KeyError,TypeError) as e: return {'status':'API Hatası','vulns':[],'error':type(e).__name__}
