import pytest

tk = pytest.importorskip("tkinter")
from gui import BASE, Editor


def test_editor_workflow(tmp_path):
    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(f"No Tk display: {error}")
    root.withdraw()
    try:
        editor = Editor(root, tmp_path)
        root.update()
        assert len(editor.tokens.get_children()) == 55
        assert len(editor.quads.get_children()) == len(editor.tac.get_children()) == 18
        assert editor.tree.find_all()
        editor.load(BASE / "examples/errors/missing_semi.mc")
        root.update()
        assert "2:1 [parser]" in editor.status["text"]
        assert editor.code.index("insert") == "2.0"
        assert not editor.tree.find_all() and not editor.tac.get_children()
        editor.code.insert("1.end", ";")
        root.update()
        assert not editor.tokens.get_children()
        editor.run()
        assert len(editor.tac.get_children()) == 2
        editor.code.insert("1.0", "@")
        root.update()
        editor.run()
        assert "1:1 [lexer]" in editor.status["text"]
        assert not editor.quads.get_children()
        assert (editor.folder / "errors.txt").is_file()
    finally:
        root.destroy()
