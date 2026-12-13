from core.dependency_parser import parse_requirements_txt,parse_pyproject_toml
from core.github_analyzer import parse_repo_url
from core.osv_scanner import check_package_vulnerabilities
from core.risk_analyzer import calculate_risk_metrics
from core.research import collect_packages
import pytest
import requests

def test_pin(): assert parse_requirements_txt('requests==2.31.0')[0]['is_pinned']
def test_range(): assert parse_requirements_txt('django>=4.2,<5')[0]['version']=='Unknown'
def test_wildcard(): assert not parse_requirements_txt('django==4.*')[0]['is_pinned']
def test_poetry(): assert parse_pyproject_toml('[tool.poetry.dependencies]\ndjango="^4.2"')[0]['constraint']=='<5.0,>=4.2'
def test_empty(): assert parse_requirements_txt('# comment\n')==[]
def test_repo(): assert parse_repo_url('https://github.com/psf/requests.git')==('psf','requests')
def test_bad_repo():
    with pytest.raises(ValueError): parse_repo_url('https://example.com/psf/requests')
def test_unknown_no_network(monkeypatch):
    monkeypatch.setattr(requests,'post',lambda *a,**k:pytest.fail('network called'));assert check_package_vulnerabilities('x','Unknown')['status']=='Sürüm bilinmiyor'
def test_api_error(monkeypatch):
    def fail(*a,**k): raise requests.Timeout()
    monkeypatch.setattr(requests,'post',fail);assert check_package_vulnerabilities('x','1')['status']=='API Hatası'
def test_unknown_severity(monkeypatch):
    class R:
        def raise_for_status(self): pass
        def json(self):return {'vulns':[{'id':'TEST-1'}]}
    monkeypatch.setattr(requests,'post',lambda *a,**k:R());assert check_package_vulnerabilities('x','1')['vulns'][0]['severity']=='UNKNOWN'
def test_partial():
    m=calculate_risk_metrics([{'version':'1','status':'API Hatası','vulns':[]}]);assert m['checked_count']==0 and m['assessment']=='Analiz tamamlanamadı'
def test_score():
    m=calculate_risk_metrics([{'version':'1','status':'Doğrulandı','vulns':[{'severity':'CRITICAL'}]*5}]);assert m['risk_score']==100

def test_duplicate(): assert len(collect_packages({'requirements.txt':'x==1\nx==1','sub/requirements.txt':'x==1'}))==1
