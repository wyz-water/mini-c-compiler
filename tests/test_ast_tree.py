from shared.models import ASTNode
from visualizer.ast_tree import render_tree


def test_order_repeated_nodes_and_escaping():
    zero = ASTNode("Number", 0)
    html, graph = render_tree(ASTNode("BinaryOp", "<", [zero, zero]))
    assert "BinaryOp\n&lt;" in html
    assert html.count("Number\n0") == 2
    assert graph.source.index("n0 -> n1") < graph.source.index("n0 -> n2")
    assert html.count("<li>") == html.count("</li>") == 3


def test_empty_program():
    html, graph = render_tree(ASTNode("Program"))
    assert "Program" in html
    assert "->" not in graph.source
