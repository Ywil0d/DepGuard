import json
from io import BytesIO
from pathlib import Path
import matplotlib.pyplot as plt
from datetime import datetime,timezone
import pandas as pd
import streamlit as st
import requests
from core.github_analyzer import parse_repo_url,fetch_dependency_files
from core.dependency_parser import dependency_file_kind
from core.research import collect_packages,scan_packages
from core.risk_analyzer import calculate_risk_metrics

st.set_page_config(page_title='DepGuard | Security Research',page_icon='🛡️',layout='wide')
st.markdown('''<style>
.block-container{max-width:1350px;padding-top:2rem}
[data-testid="stMetric"]{border:1px solid #64748b55;border-radius:12px;padding:16px}
.dg-hero{background:linear-gradient(115deg,#0b2035,#154f55);padding:30px;border-radius:18px;color:#f1f5f9;margin:0 0 24px}
.dg-hero h1{font-size:2rem;color:#fff;margin:0 0 12px;padding:0}
.dg-hero p{color:#dce9ed;margin:0;max-width:720px}
</style>''',unsafe_allow_html=True)
st.sidebar.title('🛡️ DepGuard')
st.sidebar.caption('DEPENDENCY SECURITY / RESEARCH')
PAGES=['Genel Bakış','GitHub Depo Analizi','Dosya Analizi','Advisory Analizi','Araştırma ve Raporlama','Metodoloji']
if 'page' not in st.session_state: st.session_state.page=PAGES[0]
page=st.sidebar.radio('Çalışma alanı',PAGES,key='page')
st.sidebar.caption('v2.2 • Araştırma prototipi')
st.sidebar.caption('Herkese açık GitHub verileri • Token gerekmez')

def navigate(destination):
    st.session_state.page=destination

def snapshot():
    return json.loads((Path(__file__).parent/'data'/'advisory_ham.json').read_text(encoding='utf-8'))

def github_error(exc):
    response=getattr(exc,'response',None)
    code=response.status_code if response is not None else None
    if code==401: return 'GitHub isteği yetkilendirilemedi. Herkese açık bir depo ile yeniden deneyin.'
    if code==404: return 'Depo bulunamadı veya herkese açık değil. Adresi kontrol edin.'
    if code in (403,429): return 'GitHub erişim/istek sınırına ulaşıldı. Bir süre sonra tekrar deneyin veya kayıtlı veriyi kullanın.'
    return str(exc)

@st.cache_data(ttl=900,show_spinner=False)
def public_files(owner,name):
    return fetch_dependency_files(owner,name)

if 'history' not in st.session_state: st.session_state.history=[]

def table(rows):
    return pd.DataFrame([{k:v for k,v in r.items() if k not in ('vulns','error')} | {'vulnerability_count':len(r['vulns']) if r['status']=='Doğrulandı' else None} for r in rows])

def run(files,label,kind):
    try:
        packages=collect_packages(files)
        if not packages: st.warning('Dosya bulundu ancak okunabilir Python bağımlılık bildirimi yok. Dinamik setup.py veya yalnızca araç ayarı içeren pyproject.toml olabilir; bu sonuç güvenlik değerlendirmesi değildir.');return
        if len(packages)>150: st.error('150 bildirim sınırı aşıldı. Daha küçük bir dosya seçin.');return
        bar=st.progress(0,text='Analiz başlıyor...')
        rows=scan_packages(packages,lambda i,n:bar.progress(i/n,text=f'{i}/{n} bildirim işlendi'))
        bar.empty();st.session_state.history.append({'label':label,'kind':kind,'rows':rows,'files':list(files),'date':datetime.now(timezone.utc).isoformat()});st.success('Analiz tamamlandı; kapsamı aşağıda kontrol edin.')
    except (ValueError,TypeError,KeyError,requests.RequestException) as e: st.error(f'Analiz gerçekleştirilemedi: {e}')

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

if page!='Genel Bakış': st.title(page)
if page=='Genel Bakış':
    st.markdown('<div class="dg-hero"><h1>DepGuard | Bağımlılık güvenliği</h1><p>Python projelerindeki bildirilen paket sürümlerini inceleyin, bilinen açıklıkları tespit edin ve araştırma sonuçlarını karşılaştırın.</p></div>',unsafe_allow_html=True)
    history=st.session_state.history
    total=sum(len(r['rows']) for r in history)
    checked=sum(calculate_risk_metrics(r['rows'])['checked_count'] for r in history)
    a,b,c=st.columns(3)
    a.metric('Oturum analizleri',len(history))
    b.metric('İncelenen paket-sürüm',total)
    c.metric('OSV ile doğrulanan',checked)
    st.subheader('Analiz başlat')
    for col,title,desc,dest in zip(st.columns(3),['GitHub deposu','Bağımlılık dosyası','Advisory araştırması'],['Herkese açık bir deponun bağımlılıklarını tara.','Python bağımlılık bildirimini yükle.','Gerçek güvenlik kayıtlarını incele ve karşılaştır.'],PAGES[1:4]):
        with col:
            st.markdown('**'+title+'**')
            st.write(desc)
            st.button('Aç: '+title,on_click=navigate,args=(dest,),use_container_width=True)
    st.divider()
    st.subheader('Kayıtlı araştırma verisi')
    st.caption('GitHub deposunda saklanan Advisory veri kümesi; canlı sorgu veya kullanıcının paket analizi değildir.')
    try:
        raw=snapshot()
        counts=pd.Series([str(v.get('severity') or 'unknown').lower() for v in raw]).value_counts()
        scores=pd.to_numeric(pd.Series([(v.get('cvss') or {}).get('score') for v in raw]),errors='coerce')
        a,b,c=st.columns(3)
        a.metric('Advisory kaydı',len(raw));b.metric('Ortalama CVSS',f'{scores.mean():.2f}' if scores.notna().any() else '—');c.metric('Eksik CVSS',int(scores.isna().sum()))
        st.bar_chart(counts.rename('Kayıt sayısı'))
    except (OSError,ValueError,TypeError): st.info('Kayıtlı veri okunamadı.')
    st.subheader('Son analizler')
    if history:
        st.dataframe(pd.DataFrame([{'Analiz':r['label'],'Tarih (UTC)':r['date'],'Paket':len(r['rows']),'Kapsam':calculate_risk_metrics(r['rows'])['assessment']} for r in history[::-1]]),hide_index=True)
        st.button('Raporları aç',on_click=navigate,args=('Araştırma ve Raporlama',))
    else: st.info('Henüz analiz yapılmadı. Yukarıdan bir analiz türü seçin.')
    st.caption('Veri kaynakları: GitHub Advisory / REST API, PyPI ve OSV. Sonuçlar yalnızca bildirilen doğrudan bağımlılıkları kapsar.')
elif page=='GitHub Depo Analizi':
    st.caption('Python depoları desteklenir; diğer programlama dillerinin paketleri taranmaz.')
    examples={'DepGuard (örnek)':'Ywil0d/DepGuard','Requests':'psf/requests','Flask':'pallets/flask'}
    selected=st.selectbox('Örnek depo seç (isteğe bağlı)', ['Kendi depomu gireceğim',*examples],key='repo_example')
    def use_example():
        st.session_state.repo_input=examples.get(st.session_state.repo_example,'')
    st.button('Örnek adresi doldur',on_click=use_example,disabled=selected not in examples)
    repo=st.text_input('GitHub depo adresi',placeholder='owner/repo',key='repo_input')
    if st.button('Depoyu analiz et',type='primary'):
        try:
            owner,name=parse_repo_url(repo);files=public_files(owner,name)
            if not files:
                st.warning('Depo mevcut, ancak desteklenen Python bağımlılık dosyası bulunamadı. Depo başka bir dilde olabilir veya bağımlılıklarını farklı biçimde tanımlıyor olabilir.')
                st.info('Örnek depo seçebilir veya bağımlılık dosyanızı Dosya Analizi bölümünden yükleyebilirsiniz. Bu durum paketin güvenli olduğu anlamına gelmez.')
            else:
                st.caption('Bulunan dosyalar: '+', '.join(files))
                run(files,f'{owner}/{name}','github')
        except (ValueError,requests.RequestException,KeyError) as e: st.error(f'Depo alınamadı: {github_error(e)}')
    st.caption('Varsayılan dalda en fazla 10 desteklenen dosya taranır: requirements*.txt/.in, requirements klasörü, pyproject.toml, setup.cfg, statik setup.py ve Pipfile.')
    records=[r for r in st.session_state.history if r.get('kind')=='github']
    if records: render(records[-1])
elif page=='Dosya Analizi':
    files=st.file_uploader('Bağımlılık dosyalarını yükle',accept_multiple_files=True)
    if st.button('Dosyaları analiz et',type='primary'):
        try:
            if not files: st.warning('Dosya seçin.')
            elif any(dependency_file_kind(f.name) is None for f in files): st.error('Yalnızca desteklenen Python bağımlılık dosyalarını yükleyin (requirements*.txt/.in, pyproject.toml, setup.cfg, setup.py, Pipfile).')
            elif len({f.name for f in files})!=len(files): st.error('Aynı adlı birden fazla dosya yüklemeyin.')
            else: run({f.name:f.getvalue().decode('utf-8-sig') for f in files},'Dosya analizi','file')
        except UnicodeError: st.error('UTF-8 dosyası yükleyin.')
    records=[r for r in st.session_state.history if r.get('kind')=='file']
    if records: render(records[-1])
elif page=='Advisory Analizi':
    count=st.slider('En yeni incelenmiş pip kayıtları',10,100,50,10)
    live,offline=st.columns(2)
    if offline.button('Kayıtlı veri kümesini aç'):
        try:
            st.session_state.advisory=snapshot()[:count];st.session_state.advisory_time='Depodaki kayıtlı veri (canlı değil)'
        except (OSError,ValueError) as e: st.error(f'Kayıtlı veri okunamadı: {e}')
    if live.button('Canlı verileri getir',type='primary'):
        try:
            headers={'Accept':'application/vnd.github+json','User-Agent':'DepGuard'}
            r=requests.get('https://api.github.com/advisories',params={'ecosystem':'pip','type':'reviewed','per_page':count,'sort':'published','direction':'desc'},headers=headers,timeout=25);r.raise_for_status();st.session_state.advisory=r.json();st.session_state.advisory_time='Canlı sorgu • UTC: '+datetime.now(timezone.utc).isoformat()
        except (requests.RequestException,ValueError) as e: st.error(f'Advisory sorgusu başarısız: {github_error(e)} Kayıtlı veri kümesini açabilirsiniz.')
    if 'advisory' in st.session_state:
        raw=st.session_state.advisory;st.caption(st.session_state.advisory_time)
        df=pd.DataFrame([{'id':v.get('ghsa_id'),'cve':v.get('cve_id'),'summary':v.get('summary'),'severity':v.get('severity') or 'unknown','cvss':(v.get('cvss') or {}).get('score'),'published':v.get('published_at'),'packages':'; '.join(sorted({x.get('package',{}).get('name','') for x in v.get('vulnerabilities',[])}))} for v in raw],columns=['id','cve','summary','severity','cvss','published','packages'])
        df['cvss']=pd.to_numeric(df.cvss,errors='coerce');a,b,c=st.columns(3);a.metric('Kayıt',len(df));b.metric('Ortalama CVSS',f'{df.cvss.mean():.2f}' if df.cvss.notna().any() else '—');c.metric('Eksik CVSS',int(df.cvss.isna().sum()));st.bar_chart(df.severity.value_counts());st.dataframe(df,hide_index=True);st.download_button('Advisory CSV',df.to_csv(index=False).encode('utf-8-sig'),'advisory.csv');st.download_button('Ham JSON',json.dumps(raw,ensure_ascii=False,indent=2),'advisory.json')
        st.download_button('Advisory grafiği (PNG)',chart_png(df.severity.value_counts()) if not df.empty else chart_png(pd.Series({'Kayıt yok':0})),'advisory.png','image/png')
        st.caption('En yeni kayıtların seçkisidir; tüm pip ekosistemini temsil etmez.')
elif page=='Araştırma ve Raporlama':
    if not st.session_state.history: st.info('Önce bir analiz gerçekleştirin.')
    else:
        history=st.session_state.history;idx=st.selectbox('Analiz seç',range(len(history)),format_func=lambda i:f"{history[i]['label']} • {history[i]['date']}");render(history[idx]);st.download_button('Tüm oturum verisi (JSON)',json.dumps(history,ensure_ascii=False,indent=2),'depguard_research.json')
else:
    st.markdown('''### Araştırma yöntemi
Nicel, betimsel ve karşılaştırmalı analiz. DepGuard GitHub veya yüklenen dosyalardan Python paket bildirimlerini çıkarır. PyPI üzerinden sürüm bilgisi ve yayın tarihini, OSV üzerinden kesin sürüme ait bilinen güvenlik açıklarını sorgular.
### Analiz akışı
1. Depo veya bağımlılık dosyası seçilir.
2. Paket adları ve sürüm kısıtları ayrıştırılır; yinelenen bildirimler birleştirilir.
3. Kesin sürümler OSV ile sorgulanır; API hataları ve belirsiz sürümler ayrı işaretlenir.
4. Risk göstergesi, kapsam, tablolar ve grafikler üretilir.
5. Sonuçlar CSV, JSON veya PNG olarak dışa aktarılır.
### Risk göstergesi''')
    st.table(pd.DataFrame({'Ciddiyet':['Critical','High','Medium','Low','Unknown'],'Ağırlık':[25,15,8,3,0]}))
    st.latex(r'R=\min(100,25C+15H+8M+3L)')
    st.markdown('Bilinmeyen ciddiyet puana katılmaz, ayrı raporlanır. Bu gösterge resmi CVSS değildir.')
    st.subheader('Sınırlılıklar')
    st.markdown('''- Kesin bildirilmeyen sürümler OSV ile sorgulanmaz; bildirilen sürüm kurulu sürüm değildir.
- Ortam işaretçileri ve geçişli bağımlılıklar çözümlenmez; dosya sayısı en fazla 10, bildirim sayısı en fazla 150.
- API başarısızlığı açık yok anlamına gelmez. Sürüm yaşının güvenlik açığıyla eş anlamlı olduğu varsayılmaz.
- OSV kimlikleri paket-sürüm başına sayılır; farklı kimliklere sahip eş anlamlı kayıtlar birleştirilmez.
- Advisory veri kümesi bir seçkidir; tüm pip ekosistemini temsil etmez.
- Sonuçlar oturum boyunca tutulur; kalıcı saklama için dışa aktarın.''')
    st.markdown('[GitHub kaynak kodları](https://github.com/Ywil0d/DepGuard) · [Araştırma defteri](https://colab.research.google.com/github/Ywil0d/DepGuard/blob/main/DepGuard_Veri_Analizi.ipynb)')
