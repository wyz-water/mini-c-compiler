from pathlib import Path

from main import compile_source


def test_editor_runs_are_isolated(tmp_path):
    path = Path("editor.mc")
    good = compile_source("write(0);", path, tmp_path)
    bad = compile_source("write(@);", path, tmp_path)
    assert good.rows[0].arg1 == 0 and good.ast.kind == "Program"
    assert good.folder != bad.folder
    assert (good.folder / "source.mc").read_text() == "write(0);"
    assert bad.error.column == 7 and not bad.rows and bad.ast is None
    assert not (bad.folder / "tac.txt").exists()
