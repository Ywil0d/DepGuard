SEVERITY_WEIGHTS={'CRITICAL':25,'HIGH':15,'MEDIUM':8,'LOW':3,'UNKNOWN':0}
def calculate_risk_metrics(scan_results):
    counts=dict.fromkeys(SEVERITY_WEIGHTS,0); checked=failed=unknown=vulnerable=0
    for row in scan_results:
        if row.get('status')!='Doğrulandı':
            if row.get('version')=='Unknown': unknown+=1
            else: failed+=1
            continue
        checked+=1; vulns=row.get('vulns',[]);vulnerable+=bool(vulns)
        for v in vulns:
            sev=v.get('severity','UNKNOWN');counts[sev if sev in counts else 'UNKNOWN']+=1
    score=min(100,sum(counts[k]*w for k,w in SEVERITY_WEIGHTS.items()))
    assessment='Analiz tamamlanamadı' if not checked else ('Kısmi analiz' if checked<len(scan_results) else ('Bilinen açık bulunmadı' if not sum(counts.values()) else ('Ciddiyet bilgisi eksik' if not score else ('Düşük Risk' if score<25 else 'Orta Risk' if score<60 else 'Yüksek Risk'))))
    return dict(total_packages=len(scan_results),vulnerable_packages=vulnerable,total_vulns=sum(counts.values()),risk_score=score,severity_counts=counts,unknown_count=unknown,failed_count=failed,checked_count=checked,assessment=assessment)
