from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import requests
from streamlit.testing.v1 import AppTest

from core import github_analyzer, research
from core.risk_analyzer import calculate_risk_metrics

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_legacy_parser_rows(monkeypatch):
    monkeypatch.setattr(research, "parse_requirements_txt", lambda _: [
        {"name": "requests", "version": "2.31.0", "is_pinned": True},
        {"name": "django", "version": "4.2", "is_pinned": False},
    ])
    rows = research.collect_packages({"requirements.txt": "legacy"})
    assert rows[0]["constraint"] == "==2.31.0"
    assert rows[0]["marker"] == ""
    assert rows[1]["version"] == "Unknown"


def test_public_github_without_authorization(monkeypatch):
    class Response:
        def __init__(self, data=None, text=""):
            self.data, self.text = data, text
        def json(self):
            return self.data
        def raise_for_status(self):
            pass
    replies = iter([
        Response({"default_branch": "main"}),
        Response({"tree": [{"path": "requirements.txt", "type": "blob"}]}),
        Response(text="requests==2.31.0"),
    ])
    def fake_get(url, **kwargs):
        assert "Authorization" not in kwargs["headers"]
        return next(replies)
    monkeypatch.setattr(requests, "get", fake_get)
    assert github_analyzer.fetch_dependency_files("owner", "repo") == {
        "requirements.txt": "requests==2.31.0"}


def test_file_to_risk_integration(monkeypatch):
    monkeypatch.setattr(research, "pypi_metadata", lambda *args: {
        "latest": "2.32.0", "age_days": 20, "outdated": True, "pypi_status": "OK"})
    monkeypatch.setattr(research, "check_package_vulnerabilities", lambda name, version: {
        "status": "Doğrulandı", "vulns": [{"id": "TEST-1", "severity": "HIGH"}], "error": None}
        if version != "Unknown" else {"status": "Sürüm bilinmiyor", "vulns": [], "error": None})
    rows = research.scan_packages(research.collect_packages({
        "requirements.txt": "requests==2.31.0\nflask>=3"}))
    assert len(rows) == 2
    metrics = calculate_risk_metrics(rows)
    assert metrics["risk_score"] == 15
    assert metrics["checked_count"] == 1
    assert metrics["assessment"] == "Kısmi analiz"


def test_dashboard_navigation():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert not any("token" in item.label.lower() for item in at.text_input)
    assert any(m.label == "Advisory kaydı" and m.value == "100" for m in at.metric)
    next(b for b in at.button if b.label == "Aç: GitHub deposu").click().run()
    assert at.title[0].value == "GitHub Depo Analizi"
    assert not at.exception


def test_invalid_repo_error():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.sidebar.radio[0].set_value("GitHub Depo Analizi").run()
    next(t for t in at.text_input if t.label == "GitHub depo adresi").set_value("https://example.com/user/repo")
    next(b for b in at.button if b.label == "Depoyu analiz et").click().run()
    assert any("Geçerli bir GitHub" in e.value for e in at.error)
    assert not at.exception


def test_snapshot_advisory():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.sidebar.radio[0].set_value("Advisory Analizi").run()
    next(b for b in at.button if b.label == "Kayıtlı veri kümesini aç").click().run()
    assert not at.exception
    assert any(m.label == "Kayıt" and m.value == "50" for m in at.metric)
    assert any("canlı değil" in c.value for c in at.caption)


def test_methodology_and_file_page():
    at = AppTest.from_file(APP, default_timeout=30).run()
    for name in ("Metodoloji", "Dosya Analizi", "Araştırma ve Raporlama"):
        at.sidebar.radio[0].set_value(name).run()
        assert at.title[0].value == name
        assert not at.exception


def test_uploaded_requirements_end_to_end(monkeypatch):
    monkeypatch.setattr(research, "pypi_metadata", lambda *args: {
        "latest": "2.32.0", "age_days": 20, "outdated": True, "pypi_status": "OK"})
    monkeypatch.setattr(research, "check_package_vulnerabilities", lambda *args: {
        "status": "Doğrulandı", "vulns": [{"id": "TEST-1", "severity": "HIGH"}], "error": None})
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.sidebar.radio[0].set_value("Dosya Analizi").run()
    at.file_uploader[0].upload("requirements.txt", b"requests==2.31.0", "text/plain")
    next(b for b in at.button if b.label == "Dosyaları analiz et").click().run()
    assert not at.exception
    assert any(m.label == "Paket-sürüm" and m.value == "1" for m in at.metric)
    assert any(m.label.startswith("DepGuard risk") and m.value == "15/100" for m in at.metric)
