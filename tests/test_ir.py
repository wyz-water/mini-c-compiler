import pytest

from compiler import IRGenerator, generate
from lexer.scanner import LexerGenerator
from parser import parse
from shared.models import ASTNode, Quadruple


@pytest.fixture(scope="module")
def scanner():
    return LexerGenerator.from_json().build()


def test_empty_program_and_block():
    assert generate(ASTNode("Program")) == []
    assert generate(ASTNode("Program", children=[ASTNode("Block")])) == []


def test_var_decl_with_and_without_initializer():
    ast = ASTNode(
        "Program",
        children=[
            ASTNode("VarDecl", "x"),
            ASTNode("VarDecl", "a", [ASTNode("Number", 2)]),
        ],
    )
    assert generate(ast) == [Quadruple("=", 2, None, "a")]


def test_assign_write_read():
    ast = ASTNode(
        "Program",
        children=[
            ASTNode("Assign", "x", [ASTNode("Number", 3)]),
            ASTNode("Write", children=[ASTNode("Identifier", "x")]),
            ASTNode("Read", "y"),
        ],
    )
    assert generate(ast) == [
        Quadruple("=", 3, None, "x"),
        Quadruple("WRITE", "x"),
        Quadruple("READ", None, None, "y"),
    ]


def test_binary_op_generates_temporaries():
    ast = ASTNode(
        "Program",
        children=[
            ASTNode(
                "Assign",
                "z",
                [
                    ASTNode(
                        "BinaryOp",
                        "+",
                        [
                            ASTNode("Identifier", "x"),
                            ASTNode(
                                "BinaryOp",
                                "*",
                                [ASTNode("Number", 3), ASTNode("Number", 4)],
                            ),
                        ],
                    )
                ],
            )
        ],
    )
    assert generate(ast) == [
        Quadruple("*", 3, 4, "t1"),
        Quadruple("+", "x", "t1", "t2"),
        Quadruple("=", "t2", None, "z"),
    ]


def test_comparison_operator():
    ast = ASTNode(
        "Program",
        children=[
            ASTNode(
                "Write",
                children=[
                    ASTNode(
                        "BinaryOp",
                        ">=",
                        [ASTNode("Identifier", "x"), ASTNode("Number", 7)],
                    )
                ],
            )
        ],
    )
    assert generate(ast) == [
        Quadruple(">=", "x", 7, "t1"),
        Quadruple("WRITE", "t1"),
    ]


def test_if_without_else():
    ast = ASTNode(
        "Program",
        children=[
            ASTNode(
                "If",
                children=[
                    ASTNode(
                        "BinaryOp",
                        "<",
                        [ASTNode("Identifier", "x"), ASTNode("Number", 1)],
                    ),
                    ASTNode("Write", children=[ASTNode("Identifier", "x")]),
                ],
            )
        ],
    )
    assert generate(ast) == [
        Quadruple("<", "x", 1, "t1"),
        Quadruple("JZ", "t1", None, "L1"),
        Quadruple("WRITE", "x"),
        Quadruple("LABEL", "L1"),
    ]


def test_if_else():
    ast = ASTNode(
        "Program",
        children=[
            ASTNode(
                "If",
                children=[
                    ASTNode("Identifier", "x"),
                    ASTNode("Assign", "y", [ASTNode("Number", 1)]),
                    ASTNode("Assign", "y", [ASTNode("Number", 2)]),
                ],
            )
        ],
    )
    assert generate(ast) == [
        Quadruple("JZ", "x", None, "L1"),
        Quadruple("=", 1, None, "y"),
        Quadruple("JMP", None, None, "L2"),
        Quadruple("LABEL", "L1"),
        Quadruple("=", 2, None, "y"),
        Quadruple("LABEL", "L2"),
    ]


def test_while():
    ast = ASTNode(
        "Program",
        children=[
            ASTNode(
                "While",
                children=[
                    ASTNode(
                        "BinaryOp",
                        "<",
                        [ASTNode("Identifier", "x"), ASTNode("Number", 5)],
                    ),
                    ASTNode(
                        "Block",
                        children=[
                            ASTNode(
                                "Assign",
                                "x",
                                [
                                    ASTNode(
                                        "BinaryOp",
                                        "+",
                                        [ASTNode("Identifier", "x"), ASTNode("Number", 1)],
                                    )
                                ],
                            )
                        ],
                    ),
                ],
            )
        ],
    )
    assert generate(ast) == [
        Quadruple("LABEL", "L1"),
        Quadruple("<", "x", 5, "t1"),
        Quadruple("JZ", "t1", None, "L2"),
        Quadruple("+", "x", 1, "t2"),
        Quadruple("=", "t2", None, "x"),
        Quadruple("JMP", None, None, "L1"),
        Quadruple("LABEL", "L2"),
    ]


def test_nested_control_flow_uses_unique_labels(scanner):
    source = """
    if (a) { while (b) { read(a); } } else { if (c) write(a); }
    """
    ast = parse(scanner.scan(source))
    quadruples = generate(ast)
    labels = [q.arg1 for q in quadruples if q.op == "LABEL"]
    assert len(labels) == len(set(labels))
    assert set(labels) == {"L1", "L2", "L3", "L4", "L5"}
    assert set(q.result for q in quadruples if q.op in ("JZ", "JMP")) <= set(labels)


def test_generate_is_independent_across_calls():
    ast = ASTNode(
        "Program",
        children=[
            ASTNode("Write", children=[ASTNode("Number", 1)]),
            ASTNode("Write", children=[ASTNode("Number", 2)]),
        ],
    )
    first = generate(ast)
    second = generate(ast)
    assert first == second
    assert first[0] == Quadruple("WRITE", 1)
    assert second[1] == Quadruple("WRITE", 2)


def test_unknown_node_raises():
    with pytest.raises(ValueError, match="Unknown statement node"):
        generate(ASTNode("Nope"))
    with pytest.raises(ValueError, match="Unknown expression node"):
        generate(ASTNode("Write", children=[ASTNode("Nope")]))


def test_reusing_generator_resets_state():
    ast = ASTNode(
        "Program",
        children=[ASTNode("Write", children=[ASTNode("Number", 1)])],
    )
    generator = IRGenerator()
    first = generator.generate(ast)
    second = generator.generate(ast)
    assert first == second == [Quadruple("WRITE", 1)]


def test_returned_list_is_copy_not_internal_state():
    ast = ASTNode(
        "Program",
        children=[ASTNode("Write", children=[ASTNode("Number", 1)])],
    )
    generator = IRGenerator()
    result = generator.generate(ast)
    result.append(Quadruple("X"))
    assert generator.generate(ast) == [Quadruple("WRITE", 1)]


def test_temps_and_labels_avoid_user_identifiers():
    ast = ASTNode(
        "Program",
        children=[
            ASTNode("VarDecl", "t1", [ASTNode("Number", 5)]),
            ASTNode("VarDecl", "L1", [ASTNode("Number", 6)]),
            ASTNode(
                "Write",
                children=[
                    ASTNode(
                        "BinaryOp",
                        "+",
                        [ASTNode("Identifier", "t1"), ASTNode("Identifier", "L1")],
                    )
                ],
            ),
        ],
    )
    result = generate(ast)
    assert result[-2] == Quadruple("+", "t1", "L1", "t2")
    assert result[-1] == Quadruple("WRITE", "t2")
    assert all(q.result != "L1" or q.op != "JZ" for q in result)


def test_control_flow_labels_skip_user_identifiers():
    ast = ASTNode(
        "Program",
        children=[
            ASTNode(
                "While",
                children=[
                    ASTNode("Identifier", "x"),
                    ASTNode("If", children=[ASTNode("Identifier", "y"), ASTNode("Block")]),
                ],
            ),
            ASTNode("VarDecl", "L1"),
        ],
    )
    labels = [q.arg1 for q in generate(ast) if q.op == "LABEL"]
    assert "L1" not in labels
    assert len(labels) == len(set(labels))


def test_full_pipeline_from_example(scanner):
    from pathlib import Path

    source = Path("examples/basic.mc").read_text(encoding="utf-8")
    ast = parse(scanner.scan(source))
    assert generate(ast) == [
        Quadruple("=", 2, None, "a"),
        Quadruple("+", "a", 3, "t1"),
        Quadruple("=", "t1", None, "a"),
        Quadruple("WRITE", "a"),
    ]
