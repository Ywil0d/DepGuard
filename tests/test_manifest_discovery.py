import pytest
import requests

from core import github_analyzer
from core.dependency_parser import dependency_file_kind, parse_setup_py, parse_pipfile
from core.research import collect_packages


@pytest.mark.parametrize("path", ["requirements-dev.txt", "requirements/local.txt", "requirements/base.in",
    "nested/dev-requirements.txt", "setup.py", "setup.cfg", "Pipfile", "pyproject.toml"])
def test_manifest_types(path):
    assert dependency_file_kind(path) is not None


@pytest.mark.parametrize("path", ["README.md", "package.json", "pom.xml", "requirements/constraints.txt", "constraints.txt"])
def test_other_files_not_dependencies(path):
    assert dependency_file_kind(path) is None


def test_discover_nested_manifests(monkeypatch):
    class Response:
        def __init__(self,data=None,text=""):
            self.data,self.text=data,text
        def json(self): return self.data
        def raise_for_status(self): pass
    replies=iter([Response({"default_branch":"main"}),
        Response({"tree":[{"type":"blob","path":"requirements/dev.txt"},{"type":"blob","path":"setup.cfg"},{"type":"blob","path":"package.json"}]}),
        Response(text="[options]\ninstall_requires=\n  flask==3.0.0"),Response(text="requests==2.31.0")])
    monkeypatch.setattr(requests,"get",lambda *args,**kwargs:next(replies))
    files=github_analyzer.fetch_dependency_files("x","y")
    assert set(files)=={"setup.cfg","requirements/dev.txt"}
    assert {x["name"] for x in collect_packages(files)}=={"flask","requests"}


def test_setup_py_static_no_execution():
    rows=parse_setup_py("from pathlib import Path\nPath('must-not-be-created').touch()\nrequires=['flask==3.0.0']\nsetup(install_requires=requires)")
    assert rows[0]["name"]=="flask" and rows[0]["version"]=="3.0.0"
    from pathlib import Path
    assert not Path("must-not-be-created").exists()


def test_dynamic_setup_is_not_guessed():
    assert parse_setup_py("setup(install_requires=read_reqs())")==[]


def test_pipfile():
    rows=parse_pipfile('[packages]\nrequests="==2.31.0"\nflask="*"\n[dev-packages]\npytest=">=8"')
    assert {row["name"]:row["version"] for row in rows}=={"requests":"2.31.0","flask":"Unknown","pytest":"Unknown"}


def test_non_python_has_no_manifest(monkeypatch):
    class Response:
        def __init__(self,data): self.data=data
        def json(self): return self.data
        def raise_for_status(self): pass
    replies=iter([Response({"default_branch":"main"}),Response({"tree":[{"type":"blob","path":"package.json"}]})])
    monkeypatch.setattr(requests,"get",lambda *args,**kwargs:next(replies))
    assert github_analyzer.fetch_dependency_files("x","y")=={}
