# DepGuard v2.0 — Otomatik Test Sonuçları

Tarih: 18 Aralık 2026. Araç: PyTest 9.2.0. Python 3.12.16, Linux. Kaynak: GitHub main dalından alınan mevcut test ve uygulama kodları. Komut: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -v --color=no` (harici pytest eklentilerinin uyarısını önlemek için otomatik eklenti yükleme kapatıldı).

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

Toplam: 16 başarılı, 0 başarısız. API yanıtları ve hataları monkeypatch ile benzetilmiştir. Testler canlı API veya kullanıcı arayüzünün tüm davranışlarını kapsamaz. Birim testi ve kara kutu davranış doğrulamasının yanı sıra ağ çağrısının yapılmadığı durum beyaz kutu yaklaşımıyla kontrol edilmiştir.

## Gerçek terminal çıktısı

```text
============================= test session starts ==============================
platform linux -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0 -- /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python
cachedir: .pytest_cache
rootdir: /workspace/scratch/d5d1b6b64b72/DepGuard
collecting ... collected 16 items

tests/test_dependency_parser.py::DependencyParserTests::test_poetry_parser PASSED [  6%]
tests/test_dependency_parser.py::DependencyParserTests::test_pyproject_parser PASSED [ 12%]
tests/test_dependency_parser.py::DependencyParserTests::test_requirements_parser PASSED [ 18%]
tests/test_v2.py::test_pin PASSED                                        [ 25%]
tests/test_v2.py::test_range PASSED                                      [ 31%]
tests/test_v2.py::test_wildcard PASSED                                   [ 37%]
tests/test_v2.py::test_poetry PASSED                                     [ 43%]
tests/test_v2.py::test_empty PASSED                                      [ 50%]
tests/test_v2.py::test_repo PASSED                                       [ 56%]
tests/test_v2.py::test_bad_repo PASSED                                   [ 62%]
tests/test_v2.py::test_unknown_no_network PASSED                         [ 68%]
tests/test_v2.py::test_api_error PASSED                                  [ 75%]
tests/test_v2.py::test_unknown_severity PASSED                           [ 81%]
tests/test_v2.py::test_partial PASSED                                    [ 87%]
tests/test_v2.py::test_score PASSED                                      [ 93%]
tests/test_v2.py::test_duplicate PASSED                                  [100%]

============================== 16 passed in 0.17s ==============================
```
