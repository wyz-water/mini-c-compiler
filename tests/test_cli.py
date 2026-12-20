import pytest

import compiler
from main import main
from shared.models import Quadruple


@pytest.mark.parametrize("code, location", [
    ("int a = @;", "1:9 [lexer]"),
    ("int a = 1\n", "2:1 [parser]"),
])
def test_diagnostics(tmp_path, code, location, capsys):
    path = tmp_path / "bad.mc"
    path.write_text(code, encoding="utf-8")
    assert main([str(path), "-o", str(tmp_path)]) == 1
    report = next(tmp_path.glob("bad-*/errors.txt")).read_text(encoding="utf-8")
    assert report == capsys.readouterr().err
    assert location in report and "^" in report
    assert not list(tmp_path.glob("*/ast.html"))


def test_frontend(tmp_path, monkeypatch):
    monkeypatch.delattr(compiler, "generate", raising=False)
    monkeypatch.setattr("main.shutil.which", lambda name: None)
    assert main(["-o", str(tmp_path)]) == 0
    folder, = tmp_path.iterdir()
    assert "EOF" in (folder / "tokens.txt").read_text(encoding="utf-8")
    assert "VarDecl" in (folder / "ast.html").read_text(encoding="utf-8")
    assert (folder / "ast.dot").exists()
    assert not (folder / "tac.txt").exists()


def test_ir_contract(tmp_path, monkeypatch):
    def generate(ast):
        assert [child.kind for child in ast.children] == ["VarDecl", "Assign", "Write"]
        return [Quadruple("WRITE", "a")]

    monkeypatch.setattr(compiler, "generate", generate, raising=False)
    assert main(["-o", str(tmp_path)]) == 0
    folder, = tmp_path.iterdir()
    assert (folder / "tac.txt").read_text() == "write a\n"
    assert (folder / "quadruples.txt").read_text() == "('WRITE', 'a', None, None)\n"


def test_missing_file(tmp_path):
    assert main([str(tmp_path / "missing.mc")]) == 1
