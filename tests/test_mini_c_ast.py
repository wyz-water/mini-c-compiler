import os
from pathlib import Path
import subprocess
import sys

import pytest

from lexer.scanner import LexerGenerator
from parser import parse
from parser.slr_driver import ParseError
from shared.models import ASTNode, Token


@pytest.fixture(scope="module")
def scanner():
    return LexerGenerator.from_json().build()


def test_parse_builds_statement_nodes_in_source_order(scanner):
    ast = parse(scanner.scan("""
        int x;
        int y = 7;
        while (x >= y) {
            read(x);
            x = y;
            write(x);
        }
    """))

    assert (ast.kind, ast.value) == ("Program", None)
    decl, initialized, loop = ast.children
    assert decl == ASTNode("VarDecl", "x")
    assert initialized == ASTNode("VarDecl", "y", [ASTNode("Number", 7)])
    assert (loop.kind, loop.value) == ("While", None)
    condition, body = loop.children
    assert condition == ASTNode("BinaryOp", ">=", [
        ASTNode("Identifier", "x"), ASTNode("Identifier", "y"),
    ])
    assert (body.kind, body.value) == ("Block", None)
    assert body.children == [
        ASTNode("Read", "x"),
        ASTNode("Assign", "x", [ASTNode("Identifier", "y")]),
        ASTNode("Write", children=[ASTNode("Identifier", "x")]),
    ]


def test_parse_preserves_precedence_parentheses_and_left_associativity(scanner):
    ast = parse(scanner.scan("write(a - b - c * (d + 2) / e < f);"))
    write, = ast.children
    comparison, = write.children
    additive, bound = comparison.children
    subtraction, multiplicative = additive.children
    product, divisor = multiplicative.children
    factor, parenthesized = product.children

    assert (comparison.kind, comparison.value) == ("BinaryOp", "<")
    assert bound == ASTNode("Identifier", "f")
    assert (additive.kind, additive.value) == ("BinaryOp", "-")
    assert subtraction == ASTNode("BinaryOp", "-", [
        ASTNode("Identifier", "a"), ASTNode("Identifier", "b"),
    ])
    assert (multiplicative.kind, multiplicative.value) == ("BinaryOp", "/")
    assert (product.kind, product.value) == ("BinaryOp", "*")
    assert divisor == ASTNode("Identifier", "e")
    assert factor == ASTNode("Identifier", "c")
    assert parenthesized == ASTNode("BinaryOp", "+", [
        ASTNode("Identifier", "d"), ASTNode("Number", 2),
    ])


@pytest.mark.parametrize("operator", [">", "==", "!=", "<="])
def test_parse_preserves_other_comparison_lexemes(scanner, operator):
    ast = parse(scanner.scan(f"write(x {operator} 1);"))
    write, = ast.children

    assert write.children == [ASTNode("BinaryOp", operator, [
        ASTNode("Identifier", "x"), ASTNode("Number", 1),
    ])]


def test_parse_keeps_empty_program_and_block(scanner):
    assert parse(tuple(scanner.scan(""))) == ASTNode("Program")
    assert parse(scanner.scan("{}")) == ASTNode("Program", children=[ASTNode("Block")])


def test_parse_binds_else_to_nearest_unmatched_if(scanner):
    ast = parse(scanner.scan("if (x) if (y) write(x); else read(y);"))
    outer, = ast.children
    outer_condition, inner = outer.children
    inner_condition, then_branch, else_branch = inner.children

    assert (outer.kind, outer.value) == ("If", None)
    assert (inner.kind, inner.value) == ("If", None)
    assert outer_condition == ASTNode("Identifier", "x")
    assert inner_condition == ASTNode("Identifier", "y")
    assert then_branch == ASTNode("Write", children=[ASTNode("Identifier", "x")])
    assert else_branch == ASTNode("Read", "y")


def test_parse_braces_allow_else_to_bind_to_outer_if(scanner):
    ast = parse(scanner.scan("if (x) { if (y) write(x); } else read(y);"))
    outer, = ast.children
    outer_condition, block, else_branch = outer.children
    inner, = block.children
    inner_condition, then_branch = inner.children

    assert (outer.kind, outer.value) == ("If", None)
    assert outer_condition == ASTNode("Identifier", "x")
    assert (block.kind, block.value) == ("Block", None)
    assert (inner.kind, inner.value) == ("If", None)
    assert inner_condition == ASTNode("Identifier", "y")
    assert then_branch == ASTNode("Write", children=[ASTNode("Identifier", "x")])
    assert else_branch == ASTNode("Read", "y")


@pytest.mark.parametrize(
    ("source", "line", "column", "message"),
    [
        ("int x;\nwrite(x)\n", 3, 1, "Unexpected token EOF; expected one of: SEMI"),
        ("int x;\nwrite x;", 2, 7, "Unexpected token IDENT ('x'); expected one of: LPAREN"),
        ("int x;\nread x;", 2, 6, "Unexpected token IDENT ('x'); expected one of: LPAREN"),
    ],
    ids=["missing-semicolon", "write-without-parentheses", "read-without-parentheses"],
)
def test_parse_reports_syntax_errors_at_lookahead(scanner, source, line, column, message):
    with pytest.raises(ParseError) as exc:
        parse(scanner.scan(source))

    assert (exc.value.phase, exc.value.line, exc.value.column, exc.value.message) == (
        "parser", line, column, message,
    )


def test_parse_preserves_final_eof_validation(scanner):
    with pytest.raises(ParseError, match="Missing final EOF token") as exc:
        parse(scanner.scan("read(x);")[:-1])

    assert (exc.value.line, exc.value.column) == (1, 8)


@pytest.mark.parametrize(
    "lexeme", ["", "not-a-number", "00+1", "1_2", "１２"],
    ids=["empty", "text", "embedded-sign", "underscore", "non-ascii"],
)
def test_parse_reports_malformed_number_at_its_token(scanner, lexeme):
    tokens = scanner.scan("\nwrite(1);")
    tokens[2] = Token("NUMBER", lexeme, 2, 7)

    with pytest.raises(ParseError, match="Invalid integer literal") as exc:
        parse(tokens)

    assert (exc.value.phase, exc.value.line, exc.value.column) == ("parser", 2, 7)


def test_parse_ignores_leading_zeroes_when_converting_numbers(scanner):
    digit_limit = sys.get_int_max_str_digits()
    zeroes = "0" * (digit_limit + 1)
    ast = parse(scanner.scan(f"write(123); write({zeroes}123); write({zeroes});"))
    plain, padded, all_zeroes = ast.children

    assert plain.children == padded.children == [ASTNode("Number", 123)]
    assert all_zeroes.children == [ASTNode("Number", 0)]
    assert sys.get_int_max_str_digits() == digit_limit


def test_parse_reports_number_with_too_many_significant_digits(scanner):
    digit_limit = sys.get_int_max_str_digits()
    if digit_limit == 0:
        pytest.skip("Python's integer conversion limit is disabled")

    with pytest.raises(ParseError, match="Integer literal exceeds Python's digit limit") as exc:
        parse(scanner.scan(f"int n = 000{'1' * (digit_limit + 1)};"))

    assert (exc.value.phase, exc.value.line, exc.value.column) == ("parser", 1, 9)
    assert sys.get_int_max_str_digits() == digit_limit


def test_parse_loads_rules_on_first_call_outside_source_directory(tmp_path):
    project_root = Path(__file__).resolve().parent.parent
    subprocess.run(
        [
            sys.executable, "-c",
            "from pathlib import Path\n"
            "from unittest.mock import patch\n"
            "with patch.object(Path, 'read_text', side_effect=AssertionError('read at import')):\n"
            "    from parser import parse\n"
            "from lexer.scanner import LexerGenerator\n"
            "scanner = LexerGenerator.from_json().build()\n"
            "ast = parse(scanner.scan('read(x);'))\n"
            "assert ast.kind == 'Program' and ast.children[0].value == 'x'\n"
            "with patch.object(Path, 'read_text', side_effect=AssertionError('reloaded rules')):\n"
            "    assert parse(scanner.scan('read(x);')) == ast\n",
        ],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(project_root)},
        check=True,
    )
