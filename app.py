import json
from io import BytesIO
import matplotlib.pyplot as plt
from datetime import datetime,timezone
import pandas as pd
import streamlit as st
import requests
from core.github_analyzer import parse_repo_url,fetch_dependency_files
from core.research import collect_packages,scan_packages
from core.risk_analyzer import calculate_risk_metrics

st.set_page_config(page_title='DepGuard | Security Research',page_icon='🛡️',layout='wide')
st.markdown('''<style>.block-container{max-width:1350px;padding-top:2rem} [data-testid="stMetric"]{border:1px solid #334155;border-radius:12px;padding:15px} </style>''',unsafe_allow_html=True)
st.sidebar.title('🛡️ DepGuard')
st.sidebar.caption('DEPENDENCY SECURITY / RESEARCH')
page=st.sidebar.radio('Çalışma alanı',['Genel Bakış','GitHub Depo Analizi','Dosya Analizi','Advisory Analizi','Araştırma ve Raporlama','Metodoloji'])
token=st.sidebar.text_input('GitHub token (isteğe bağlı)',type='password')
st.sidebar.caption('Token yalnızca GitHub isteklerinde kullanılır; raporlara eklenmez.')
st.sidebar.caption('v2.0 • Araştırma prototipi')
if 'history' not in st.session_state: st.session_state.history=[]

def table(rows):
    return pd.DataFrame([{k:v for k,v in r.items() if k not in ('vulns','error')} | {'vulnerability_count':len(r['vulns']) if r['status']=='Doğrulandı' else None} for r in rows])

def run(files,label):
    try:
        packages=collect_packages(files)
        if not packages: st.warning('Desteklenen bağımlılık bildirimi bulunamadı.');return
        if len(packages)>150: st.error('150 bildirim sınırı aşıldı. Daha küçük bir dosya seçin.');return
        bar=st.progress(0,text='Analiz başlıyor...')
        rows=scan_packages(packages,lambda i,n:bar.progress(i/n,text=f'{i}/{n} bildirim işlendi'))
        bar.empty();st.session_state.history.append({'label':label,'rows':rows,'files':list(files),'date':datetime.now(timezone.utc).isoformat()});st.success('Analiz tamamlandı; kapsamı aşağıda kontrol edin.')
    except (ValueError,TypeError,requests.RequestException) as e: st.error(f'Analiz gerçekleştirilemedi: {e}')

def chart_png(values):
    fig,ax=plt.subplots(figsize=(7,4));values.plot.bar(ax=ax);ax.set_ylabel("Kayıt sayısı");fig.tight_layout();buf=BytesIO();fig.savefig(buf,format="png",dpi=180);plt.close(fig);return buf.getvalue()

def render(record):
    rows=record['rows'];m=calculate_risk_metrics(rows);df=table(rows)
    st.subheader(record['label']);st.caption(f"UTC: {record['date']} • Dosyalar: {', '.join(record['files'])}")
    for col,label,value in zip(st.columns(4),['Paket-sürüm','Açık bulunan','Kayıt sayısı','Kapsam'],[m['total_packages'],m['vulnerable_packages'],m['total_vulns'],f"{m['checked_count']}/{m['total_packages']}"]): col.metric(label,value)
    st.metric('DepGuard risk göstergesi (bilinen ciddiyetler)',f"{m['risk_score']}/100" if m['checked_count'] else '—');st.write(m['assessment'])
    if m['failed_count'] or m['unknown_count'] or m['severity_counts']['UNKNOWN']: st.warning(f"Eksik kapsam: {m['unknown_count']} belirsiz sürüm, {m['failed_count']} başarısız sorgu, {m['severity_counts']['UNKNOWN']} ciddiyeti belirsiz kayıt. Puan alt sınır niteliğindedir.")
    a,b=st.columns(2)
    with a: st.bar_chart(pd.Series(m['severity_counts'],name='Kayıt sayısı'))
    with b:
        ages=df.dropna(subset=['age_days'])
        if not ages.empty: st.bar_chart(ages.set_index('name')['age_days'].groupby(level=0).max())
        else: st.info('Doğrulanmış sürüm yaşı yok.')
    q=st.text_input('Paket ara',key='search_'+record['date']);statuses=st.multiselect('Sorgu durumu',df.status.unique().tolist(),key='status_'+record['date'])
    view=df[df.name.str.contains(q,case=False,regex=False)]
    if statuses:view=view[view.status.isin(statuses)]
    st.dataframe(view,hide_index=True,use_container_width=True)
    vulns=[{'package':r['name'],'version':r['version'],**v} for r in rows for v in r['vulns']]
    st.download_button('Ciddiyet grafiği (PNG)',chart_png(pd.Series(m['severity_counts'])),'severity.png','image/png')
    st.subheader('Güvenlik kayıtları')
    if vulns: st.dataframe(pd.DataFrame(vulns),hide_index=True,use_container_width=True)
    else: st.info('Gösterilecek kayıt yok; kapsamı kontrol edin.')
    a,b=st.columns(2);a.download_button('Paket CSV',df.to_csv(index=False).encode('utf-8-sig'),'depguard_packages.csv','text/csv');b.download_button('Analiz JSON',json.dumps(record,ensure_ascii=False,indent=2),'depguard_scan.json','application/json')

st.title(page)
if page=='Genel Bakış':
    st.markdown('**Python bağımlılıklarının bilinen güvenlik açıklarını ve sürüm yaşlarını inceleyin.**')
    a,b,c=st.columns(3);a.metric('Oturum analizleri',len(st.session_state.history));b.metric('Veri kaynakları',3);c.metric('Analiz türleri',3)
    st.info('Sol menüden GitHub deposu, bağımlılık dosyası veya Advisory araştırması seçin.')
    st.caption('Bu araç kurulu ortamı veya geçişli bağımlılıkları doğrulamaz.')
    if st.session_state.history: render(st.session_state.history[-1])
elif page=='GitHub Depo Analizi':
    repo=st.text_input('GitHub depo adresi',placeholder='owner/repo')
    if st.button('Depoyu analiz et',type='primary'):
        try:
            owner,name=parse_repo_url(repo);files=fetch_dependency_files(owner,name,token or None)
            if not files: st.warning('Desteklenen dosya bulunamadı.')
            else: run(files,f'{owner}/{name}')
        except (ValueError,requests.RequestException,KeyError) as e: st.error(f'Depo alınamadı: {e}')
    st.caption('Varsayılan dalda en fazla 10 requirements.txt veya pyproject.toml dosyası taranır.')
    if st.session_state.history: render(st.session_state.history[-1])
elif page=='Dosya Analizi':
    files=st.file_uploader('Bağımlılık dosyalarını yükle',type=['txt','toml'],accept_multiple_files=True)
    if st.button('Dosyaları analiz et',type='primary'):
        try:
            if not files: st.warning('Dosya seçin.')
            elif any(f.name not in ('requirements.txt','pyproject.toml') for f in files): st.error('Yalnızca requirements.txt ve pyproject.toml desteklenir.')
            else: run({f.name:f.getvalue().decode('utf-8-sig') for f in files},'Dosya analizi')
        except UnicodeError: st.error('UTF-8 dosyası yükleyin.')
    if st.session_state.history: render(st.session_state.history[-1])
elif page=='Advisory Analizi':
    count=st.slider('En yeni incelenmiş pip kayıtları',10,100,50,10)
    if st.button('Verileri getir',type='primary'):
        try:
            headers={'Accept':'application/vnd.github+json','User-Agent':'DepGuard'}
            if token: headers['Authorization']=f'Bearer {token}'
            r=requests.get('https://api.github.com/advisories',params={'ecosystem':'pip','type':'reviewed','per_page':count,'sort':'published','direction':'desc'},headers=headers,timeout=25);r.raise_for_status();st.session_state.advisory=r.json();st.session_state.advisory_time=datetime.now(timezone.utc).isoformat()
        except (requests.RequestException,ValueError) as e: st.error(f'Advisory sorgusu başarısız: {e}')
    if 'advisory' in st.session_state:
        raw=st.session_state.advisory;st.caption('UTC: '+st.session_state.advisory_time)
        df=pd.DataFrame([{'id':v.get('ghsa_id'),'cve':v.get('cve_id'),'summary':v.get('summary'),'severity':v.get('severity') or 'unknown','cvss':(v.get('cvss') or {}).get('score'),'published':v.get('published_at'),'packages':'; '.join(sorted({x.get('package',{}).get('name','') for x in v.get('vulnerabilities',[])}))} for v in raw],columns=['id','cve','summary','severity','cvss','published','packages'])
        df['cvss']=pd.to_numeric(df.cvss,errors='coerce');a,b,c=st.columns(3);a.metric('Kayıt',len(df));b.metric('Ortalama CVSS',f'{df.cvss.mean():.2f}' if df.cvss.notna().any() else '—');c.metric('Eksik CVSS',int(df.cvss.isna().sum()));st.bar_chart(df.severity.value_counts());st.dataframe(df,hide_index=True);st.download_button('Advisory CSV',df.to_csv(index=False).encode('utf-8-sig'),'advisory.csv');st.download_button('Ham JSON',json.dumps(raw,ensure_ascii=False,indent=2),'advisory.json')
        st.download_button('Advisory grafiği (PNG)',chart_png(df.severity.value_counts()) if not df.empty else chart_png(pd.Series({'Kayıt yok':0})),'advisory.png','image/png')
        st.caption('En yeni kayıtların seçkisidir; tüm pip ekosistemini temsil etmez.')
elif page=='Araştırma ve Raporlama':
    if not st.session_state.history: st.info('Önce bir analiz gerçekleştirin.')
    else:
        history=st.session_state.history;idx=st.selectbox('Analiz seç',range(len(history)),format_func=lambda i:f"{history[i]['label']} • {history[i]['date']}");render(history[idx]);st.download_button('Tüm oturum verisi (JSON)',json.dumps(history,ensure_ascii=False,indent=2),'depguard_research.json')
else:
    st.markdown('''### Yöntem\nNicel, betimsel ve karşılaştırmalı analiz. GitHub bağımlılık bildirimleri, PyPI sürüm yayın tarihleri ve OSV sürüm sorguları kullanılır.\n### Risk göstergesi\nCritical 25, High 15, Medium 8, Low 3; toplam en fazla 100. Bilinmeyen ciddiyet puana katılmaz; ayrı gösterilir. Bu resmi CVSS değildir.\n### Sınırlılıklar\nKesin bildirilmeyen sürümler taranmaz. Bildirilen sürüm kurulu sürüm değildir; ortam işaretçileri çalıştırılmaz. Sadece doğrudan bildirilen bağımlılıklar kapsanır. API başarısızlığı açık yok anlamına gelmez. Sürüm yaşı riskin kanıtı değildir. Kayıt sayıları paket-sürüm başına OSV kimliklerini ifade eder; farklı kimliklerdeki eş anlamlı kayıtlar birleştirilmez. Sonuçlar oturum boyunca tutulur; kalıcı saklama için dışa aktarın.''')
