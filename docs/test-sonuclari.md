# DepGuard v2.1 — Otomatik Test Sonuçları

Tarih: 18 Aralık 2026. Araç: PyTest 9.2.0. Python 3.12.16, Linux. Kaynak: GitHub main dalı temel alınarak güncellenen v2.1 kodları. Komut: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -v --color=no` (harici pytest eklentilerinin uyarısını önlemek için otomatik eklenti yükleme kapatıldı).

| Senaryo | Beklenen | Gerçekleşen |
| --- | --- | --- |
| Kesin sürüm | requests==2.31.0 kesin sürüm olarak işaretlenir | Başarılı |
| Sürüm aralığı | django>=4.2,<5 kesin sürüm olarak kabul edilmez | Başarılı |
| Joker sürüm | django==4.* kesin sürüm değildir | Başarılı |
| Poetry ayrıştırma | ^4.2 kısıtı <5.0,>=4.2 olarak dönüştürülür | Başarılı |
| Boş dosya | Yalnızca yorum içeren dosya boş liste döndürür | Başarılı |
| GitHub URL | .git son eki temizlenerek owner/repo çıkarılır | Başarılı |
| Geçersiz URL | GitHub dışındaki alan adı ValueError üretir | Başarılı |
| Bilinmeyen sürüm | Ağ isteği yapılmaz ve sürüm bilinmiyor durumu döner | Başarılı |
| API zaman aşımı | API Hatası durumu üretilir | Başarılı |
| Eksik ciddiyet | UNKNOWN değeri korunur | Başarılı |
| Kısmi analiz | Doğrulanamayan paketler güvenli sayılmaz | Başarılı |
| Risk üst sınırı | Beş kritik kayıt için puan 100'ü aşmaz | Başarılı |
| Yinelenen bildirim | Aynı paket bildirimi tekilleştirilir | Başarılı |
| requirements.txt ayrıştırma | Dört paket ve kesin sürüm bilgileri ayrıştırılır | Başarılı |
| pyproject.toml ayrıştırma | İki PEP 621 bağımlılığı ayrıştırılır | Başarılı |
| Poetry bağımlılıkları | Python hariç iki paket ve sabitlik bilgileri ayrıştırılır | Başarılı |

İlk 16 senaryo başarılıdır. API yanıtları ve hataları monkeypatch ile benzetilmiştir. Testler canlı API veya kullanıcı arayüzünün tüm davranışlarını kapsamaz. Birim testi ve kara kutu davranış doğrulamasının yanı sıra ağ çağrısının yapılmadığı durum beyaz kutu yaklaşımıyla kontrol edilmiştir.


## Final regresyon testleri

| Senaryo | Beklenen | Gerçekleşen |
|---|---|---|
| Eski ayrıştırıcı biçimi | Eksik constraint ve marker tamamlanır; belirsiz sürüm Unknown olur | Başarılı |
| Tokensız API | Authorization başlığı olmadan bağımlılık dosyası alınır | Başarılı |
| Dosyadan risk raporuna entegrasyon | Bir kesin, bir belirsiz paket; 15/100 ve kısmi analiz | Başarılı |
| Genel bakış | Gerçek 100 arşiv kaydı gösterilir, token alanı görünmez, gezinilir | Başarılı |
| Hatalı URL | Açıklayıcı uyarı, işlenmemiş hata yok | Başarılı |
| Offline Advisory | 50 arşiv kaydı, canlı olmayan kaynak etiketi | Başarılı |
| Diğer sayfalar | Metodoloji, Dosya Analizi ve Raporlama hatasız açılır | Başarılı |
| Dosya yükleme | requirements.txt yüklenir; kontrollü API yanıtıyla 1 paket, risk 15/100 | Başarılı |

Toplam: **24 başarılı, 0 başarısız**. Arayüz testleri Streamlit AppTest ile PyTest içinde çalıştırılmıştır. Entegrasyon testi ağ yanıtlarını kontrollü taklit eder.

## Canlı API kontrolü (18 Aralık 2026)

- Tokensız GitHub isteği: Ywil0d/DepGuard deposunun requirements.txt dosyası alındı.
- requests==2.31.0 için PyPI bilgisi OK, OSV sorgusu Doğrulandı, 6 kayıt döndü; ciddiyet alanları UNKNOWN olduğu için değerlendirme "Ciddiyet bilgisi eksik". Risk göstergesi 0 olsa da bu güvenli olduğunun kanıtı değildir.
- Canlı sonuçlar zamanla değişebilir; bunlar testlerdeki taklit yanıtlar değildir.

## Gerçek terminal çıktısı

```text
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python
cachedir: .pytest_cache
rootdir: /workspace/scratch/d5d1b6b64b72/DepGuard
collecting ... collected 24 items

tests/test_dependency_parser.py::DependencyParserTests::test_poetry_parser PASSED [  4%]
tests/test_dependency_parser.py::DependencyParserTests::test_pyproject_parser PASSED [  8%]
tests/test_dependency_parser.py::DependencyParserTests::test_requirements_parser PASSED [ 12%]
tests/test_final_regressions.py::test_legacy_parser_rows PASSED          [ 16%]
tests/test_final_regressions.py::test_public_github_without_authorization PASSED [ 20%]
tests/test_final_regressions.py::test_file_to_risk_integration PASSED    [ 25%]
tests/test_final_regressions.py::test_dashboard_navigation PASSED        [ 29%]
tests/test_final_regressions.py::test_invalid_repo_error PASSED          [ 33%]
tests/test_final_regressions.py::test_snapshot_advisory PASSED           [ 37%]
tests/test_final_regressions.py::test_methodology_and_file_page PASSED   [ 41%]
tests/test_final_regressions.py::test_uploaded_requirements_end_to_end PASSED [ 45%]
tests/test_v2.py::test_pin PASSED                                        [ 50%]
tests/test_v2.py::test_range PASSED                                      [ 54%]
tests/test_v2.py::test_wildcard PASSED                                   [ 58%]
tests/test_v2.py::test_poetry PASSED                                     [ 62%]
tests/test_v2.py::test_empty PASSED                                      [ 66%]
tests/test_v2.py::test_repo PASSED                                       [ 70%]
tests/test_v2.py::test_bad_repo PASSED                                   [ 75%]
tests/test_v2.py::test_unknown_no_network PASSED                         [ 79%]
tests/test_v2.py::test_api_error PASSED                                  [ 83%]
tests/test_v2.py::test_unknown_severity PASSED                           [ 87%]
tests/test_v2.py::test_partial PASSED                                    [ 91%]
tests/test_v2.py::test_score PASSED                                      [ 95%]
tests/test_v2.py::test_duplicate PASSED                                  [100%]

============================== 24 passed in 5.36s ==============================
```
