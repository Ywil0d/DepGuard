# DepGuard v2.2 — Güncel UML diyagramları

**Yağmur Gülseren Çaldaş — Final çalışması**

Diyagramlar 18 Aralık 2026 tarihinde GitHub deposundaki v2.2 kaynak koduna göre güncellenmiştir. Önceki vize tasarımındaki varsayımsal sınıfların yerine uygulamada bulunan modüller ve sözlük tabanlı veri yapıları modellenmiştir.

## Şekil 1. Use Case diyagramı

![Use Case](use-case-diagram.png)

Araştırmacı genel bakışı görüntüler, GitHub deposu ve yüklenen bağımlılık dosyası üzerinden analiz yürütür, Advisory kayıtlarını inceler, analiz sonuçlarını görüntüler ve gerektiğinde dışa aktarır. GitHub REST API, PyPI JSON API ve OSV API dış aktörlerdir. OSV sorgusu yalnızca kesin paket sürümü bildirildiğinde yapılır. Advisory ekranı hem canlı GitHub kayıtları hem de kayıtlı veri kümesiyle çalışabilir.

## Şekil 2. Activity diyagramı

![Activity](activity-diagram.png)

A ve B bağlantı düğümleri, üç sütunlu akışın devam noktalarını gösterir. Diyagram yalnızca depo ve dosya tabanlı paket-sürüm analizinin iş akışını gösterir; bağımsız Advisory ekranı bu akışa dahil değildir. Dosya ve bildirim doğrulaması yapılır, paketler ayrıştırılır, PyPI bilgileri alınır ve kesin sürümler OSV ile sorgulanır. API hatası, belirsiz sürüm ve bilinmeyen ciddiyet açıkça ayrıştırılır. En çok 10 depo dosyası ve 150 bildirim sınırı vardır. Paket-sürüm kayıtları tekilleştirilir; kapsam, risk göstergesi, tablo ve grafikler oluşturulur.

## Şekil 3. Class diyagramı

![Class](class-diagram.png)

Uygulama fonksiyonel ve modüler olduğundan UML sınıf gösterimi «module» ve «dataType» etiketleriyle kullanılmıştır; bunlar Python'da tanımlanmış sınıflar değildir. app.py kullanıcı arayüzü, oturum verisi ve raporlama sorumluluğunu üstlenir. github_analyzer.py depo verisini, dependency_parser.py bağımlılık bildirimlerini, research.py veri toplamayı ve tekilleştirmeyi, osv_scanner.py OSV sorgusunu, risk_analyzer.py risk göstergesini yönetir. Dependency, ScanResult, RiskMetrics ve AnalysisRecord adları, kodda kullanılan sözlük yapılarına verilmiş model adlarıdır. ScanResult, bağımlılık bilgilerinin alanlarını da içerir. Source alanı research.collect_packages tarafından eklenir.

## Dosyalar

Düzenlenebilir kaynaklar: use-case-diagram.dot, activity-diagram.dot, class-diagram.dot. IEEE makalesinde vektörel PDF sürümlerinin kullanılması önerilir. Graphviz ile yeniden üretilebilir:

```bash
dot -Tpdf docs/uml/use-case-diagram.dot -o docs/uml/use-case-diagram.pdf
dot -Tpdf docs/uml/activity-diagram.dot -o docs/uml/activity-diagram.pdf
dot -Tpdf docs/uml/class-diagram.dot -o docs/uml/class-diagram.pdf
```
