# DepGuard v2.2 — Açık Kaynak Yazılımlarda Güvenlik Açığı Tespiti ve Risk Analizi

DepGuard, açık kaynak Python projelerindeki doğrudan bildirilen bağımlılıkları inceleyen bir araştırma prototipidir. Bilinen güvenlik açığı kayıtlarını paket sürümleriyle eşleştirir; sürüm yaşı, güncellik ve açıklık ciddiyetini raporlar.

**Geliştirici:** Yağmur Gülseren Çaldaş  
**Canlı demo:** [Streamlit](https://depguard.streamlit.app/)  
**Veri analizi:** [Google Colab defteri](https://colab.research.google.com/github/Ywil0d/DepGuard/blob/main/DepGuard_Veri_Analizi.ipynb)

## Kurulum ve çalıştırma

Python 3.11 veya üzeri ve internet bağlantısı gerekir. Testler Python 3.12 üzerinde doğrulanmıştır.

```bash
git clone https://github.com/Ywil0d/DepGuard.git
cd DepGuard
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Ardından:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Tarayıcıda http://localhost:8501 adresini açın. Herkese açık GitHub depolarında token gerekmez. GitHub anonim istek sınırı (IP başına uygulanabilir) aşıldığında uygulama anlaşılır uyarı verir; Advisory ekranında kayıtlı örneklem açılabilir.

## Kullanım

- **GitHub Depo Analizi:** GitHub HTTPS adresini veya owner/repo biçimini girerek varsayılan daldaki en fazla 10 desteklenen bağımlılık dosyasını analiz edin (requirements*.txt/.in, requirements klasörü, pyproject.toml, setup.cfg, statik setup.py, Pipfile). GitHub Depo Analizi ekranında örnek depo seçilebilir.
- **Dosya Analizi:** requirements*.txt/.in, pyproject.toml, setup.cfg, statik setup.py veya Pipfile yükleyin.
- **Advisory Analizi:** GitHub Advisory Database üzerindeki en yeni incelenmiş pip kayıtlarını görüntüleyin.
- **Araştırma ve Raporlama:** Oturum analizlerini, tablo ve grafikleri inceleyin; CSV, JSON ve PNG çıktıları indirin.
- **Metodoloji:** Risk göstergesinin formülünü ve sınırlılıkları inceleyin.

## Teknolojiler ve veri kaynakları

| Bileşen | İşlev |
| --- | --- |
| Python, packaging, tomllib | Bağımlılık bildirimlerini ayrıştırma |
| requests | HTTP sorguları |
| GitHub REST API | Depo ve Advisory kayıtları |
| PyPI JSON API | Sürüm ve yayın tarihi |
| OSV API | Bilinen güvenlik açıkları |
| Streamlit | Kullanıcı arayüzü |
| Pandas, Matplotlib | Veri analizi ve görselleştirme |
| PyTest, unittest | Otomatik yazılım testleri |

## Depo yapısı

- `app.py`: Streamlit kontrol ve raporlama arayüzü
- `core/dependency_parser.py`: Paket ve sürüm bilgilerinin ayrıştırılması
- `core/github_analyzer.py`: Depo adresi ve bağımlılık dosyaları
- `core/osv_scanner.py`: OSV sorguları, hata ve eksik veri yönetimi
- `core/research.py`: PyPI bilgileri, tarama ve yinelenen kayıtların birleştirilmesi
- `core/risk_analyzer.py`: Risk göstergesi ve analiz kapsamı
- `tests/`: Otomatik testler
- `docs/`: Metodoloji, UML ve test belgeleri
- `data/`, `result/`: Araştırma verileri ve örnek çıktılar

## Yazılım testi

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

18 Aralık 2026 tarihinde 42 otomatik test başarıyla çalıştırılmıştır. Dosya yükleme, arayüz gezinmesi, eski ayrıştırıcı veri biçimi ve tokensız GitHub sorgusu için regresyon testleri eklenmiştir. v2.2 dosya biçimi keşfi ve statik ayrıştırma için ek senaryolar içerir. Ayrıntılar: [Test sonuçları](docs/test-sonuclari.md). Ağ hataları ve OSV yanıtları kontrollü taklit verilerle test edilir; bu sonuç gerçek ağ hizmetlerinin sürekli erişilebilir olduğunu göstermez.

## Araştırma çıktıları

- [Google Colab](https://colab.research.google.com/github/Ywil0d/DepGuard/blob/main/DepGuard_Veri_Analizi.ipynb)
- [Final araştırma veri tablosu](result/advisory_final.csv)
- [Final ciddiyet grafiği](result/advisory_final.png)
- [Ham Advisory kayıtları](data/advisory_ham.json)
- [Metodoloji](docs/metodoloji.md)

## UML diyagramları

Aşağıdaki diyagramlar final için DepGuard v2.2 kaynak koduna uygun olarak güncellenmiştir. [Diyagram açıklamaları ve düzenlenebilir kaynaklar](docs/uml/README.md).

- [Use Case](docs/uml/use-case-diagram.png) · [PDF](docs/uml/use-case-diagram.pdf)
- [Activity](docs/uml/activity-diagram.png) · [PDF](docs/uml/activity-diagram.pdf)
- [Class](docs/uml/class-diagram.png) · [PDF](docs/uml/class-diagram.pdf)

## Sınırlılıklar

Yalnızca kesin bildirilen paket sürümleri OSV ile sorgulanır. Kurulu ortam, geçişli bağımlılıklar, dinamik setup.py ifadeleri, dosya içeriğine bağlı -r yönergeleri ve ortam işaretçileri çözümlenmez. Python dışındaki ekosistemler ve lock dosyaları desteklenmez. API hatası veya eksik sürüm açıklık bulunmaması anlamına gelmez. Risk göstergesi Critical=25, High=15, Medium=8 ve Low=3 ağırlıkları ile hesaplanır ve 100'de sınırlandırılır; bilinmeyen ciddiyet ayrı gösterilir. Bu puan resmi CVSS değildir. Sürüm yaşı tek başına güvenlik açığı kanıtı değildir.
