"""Additional final validation of OSV, PyPI and risk classification."""
from datetime import datetime, timezone

import pytest
import requests
from core.osv_scanner import check_package_vulnerabilities
from core.research import pypi_metadata
from core.risk_analyzer import calculate_risk_metrics


class Response:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


@pytest.fixture
def frozen_now():
    return datetime(2026, 12, 18, tzinfo=timezone.utc)


def test_osv_empty_response(monkeypatch):
    monkeypatch.setattr(requests, "post", lambda *a, **k: Response({}))
    result = check_package_vulnerabilities("example", "1.0")
    assert result == {"status": "Doğrulandı", "vulns": [], "error": None}
    metrics = calculate_risk_metrics([{"version": "1.0", **result}])
    assert metrics["assessment"] == "Bilinen açık bulunmadı"
    assert metrics["risk_score"] == 0


def test_osv_pagination_and_withdrawn(monkeypatch):
    first = {"id": "TEST-1", "database_specific": {"severity": "HIGH"}, "aliases": ["CVE-TEST"]}
    pages = iter([Response({"vulns": [first, {"id": "OLD", "withdrawn": "2025-01-01"}],
                            "next_page_token": "next"}),
                  Response({"vulns": [first, {"id": "TEST-2", "database_specific": {"severity": "LOW"}}]})])
    calls = []
    def post(url, **kwargs):
        calls.append(dict(kwargs["json"]))
        return next(pages)
    monkeypatch.setattr(requests, "post", post)
    result = check_package_vulnerabilities("example", "1.0")
    assert result["status"] == "Doğrulandı"
    assert [(v["id"], v["severity"]) for v in result["vulns"]] == [("TEST-1", "HIGH"), ("TEST-2", "LOW")]
    assert calls[1]["page_token"] == "next"


def test_pypi_metadata_mock(monkeypatch, frozen_now):
    monkeypatch.setattr(requests, "get", lambda *a, **k: Response({
        "info": {"version": "2.0"}, "releases": {"1.0": [{"upload_time_iso_8601": "2026-12-08T00:00:00Z"}]}}))
    assert pypi_metadata("example", "1.0", frozen_now) == {
        "latest": "2.0", "age_days": 10, "outdated": True, "pypi_status": "OK"}


def test_pypi_timeout(monkeypatch, frozen_now):
    def fail(*a, **k):
        raise requests.Timeout()
    monkeypatch.setattr(requests, "get", fail)
    assert pypi_metadata("example", "1.0", frozen_now)["pypi_status"] == "Hata / eksik"


@pytest.mark.parametrize("severity,count,score,assessment", [
    ("LOW", 1, 3, "Düşük Risk"),
    ("CRITICAL", 1, 25, "Orta Risk"),
    ("HIGH", 4, 60, "Yüksek Risk"),
])
def test_risk_classification(severity, count, score, assessment):
    metrics = calculate_risk_metrics([{"version": "1.0", "status": "Doğrulandı",
                                       "vulns": [{"severity": severity}] * count}])
    assert (metrics["risk_score"], metrics["assessment"]) == (score, assessment)
