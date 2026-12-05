from pathlib import Path

import pytest

from lexer.scanner import LexerGenerator
from parser.first_follow import EOF
from parser.grammar import Grammar, Production
from parser.mini_c_slr import build_mini_c_slr_table
from parser.slr import Accept, Reduce, Shift, build_slr_table
from parser.slr_driver import ParseError, run_slr
from shared.models import Token


MINI_C_RULES = Path(__file__).resolve().parent.parent / "rules" / "parser.json"


def _grammar(start: str, *productions: Production) -> Grammar:
    nonterminals = frozenset(production.lhs for production in productions)
    terminals = frozenset(
        symbol for production in productions for symbol in production.rhs
    ) - nonterminals
    return Grammar(start, productions, nonterminals, terminals)


def test_run_slr_shifts_and_reduces_with_the_same_lookahead():
    grammar = _grammar(
        "S",
        Production(41, "S", ("Head", "Opt", "END")),
        Production(19, "Opt", ()),
        Production(-7, "Head", ("FIRST", "NEXT")),
        Production(105, "Opt", ("EXTRA",)),
    )
    table = build_slr_table(grammar)
    prefix = [Token("FIRST", "EOF", 1, 1), Token("NEXT", "next", 1, 5)]
    suffix = [Token("END", "!", 1, 10), Token("EOF", "", 1, 11)]

    assert run_slr(grammar, table, prefix + suffix) == (-7, 19, 41)
    assert run_slr(grammar, table, prefix + [Token("EXTRA", "+", 1, 9)] + suffix) == (
        -7, 105, 41,
    )


def test_run_slr_accepts_only_eof_for_a_nullable_start():
    grammar = _grammar("S", Production(41, "S", ()))

    assert run_slr(grammar, build_slr_table(grammar), [Token("EOF", "", 3, 2)]) == (41,)


@pytest.mark.parametrize(
    ("lookahead", "message"),
    [
        (Token("OTHER", "?", 4, 5), "Unexpected token OTHER ('?'); expected one of: END, NEXT"),
        (Token("EOF", "", 7, 2), "Unexpected token EOF; expected one of: END, NEXT"),
    ],
    ids=["unexpected-token", "unexpected-eof"],
)
def test_run_slr_reports_lookahead_coordinates_and_sorted_expected_kinds(lookahead, message):
    grammar = _grammar(
        "S", Production(41, "S", ("FIRST", "NEXT")), Production(52, "S", ("FIRST", "END")),
    )
    tokens = [Token("FIRST", "first", 1, 1), lookahead]
    if lookahead.kind != "EOF":
        tokens.append(Token("EOF", "", 5, 1))

    with pytest.raises(ParseError) as exc:
        run_slr(grammar, build_slr_table(grammar), tokens)

    assert (exc.value.phase, exc.value.line, exc.value.column) == (
        "parser", lookahead.line, lookahead.column,
    )
    assert exc.value.message == message


@pytest.mark.parametrize(
    ("tokens", "line", "column", "message"),
    [
        ([], 1, 1, "Missing final EOF token"),
        ([Token("WORD", "word", 2, 3)], 2, 3, "Missing final EOF token"),
        (
            [Token("WORD", "word", 2, 3), Token("EOF", "", 2, 7), Token("WORD", "tail", 2, 8)],
            2, 7, "EOF must appear exactly once and at the end",
        ),
        (
            [Token("WORD", "word", 2, 3), Token("EOF", "", 2, 7), Token("EOF", "", 4, 5)],
            2, 7, "EOF must appear exactly once and at the end",
        ),
        (
            [Token("WORD", "word", 2, 3), Token("EOF", "end", 2, 7)],
            2, 7, "EOF token must have an empty lexeme",
        ),
        ([Token([], "word", 2, 3), Token("EOF", "", 2, 7)], 2, 3, "Token kind must be a non-empty string"),
        ([Token("WORD", 42, 2, 3), Token("EOF", "", 2, 7)], 2, 3, "Token lexeme must be a string"),
        (
            [Token("WORD", "word", 2, 3), Token("EOF", "", 0, 7)],
            2, 3, "Invalid Token coordinates at index 1",
        ),
        ([Token("WORD", "word", 2, 3), object()], 2, 3, "Expected a Token at index 1"),
    ],
    ids=[
        "empty", "missing-eof", "trailing-token", "duplicate-eof", "eof-lexeme",
        "invalid-kind", "invalid-lexeme", "invalid-position", "not-a-token",
    ],
)
def test_run_slr_rejects_malformed_token_streams(tokens, line, column, message):
    grammar = _grammar("S", Production(41, "S", ("WORD",)))

    with pytest.raises(ParseError) as exc:
        run_slr(grammar, build_slr_table(grammar), tokens)

    assert (exc.value.phase, exc.value.line, exc.value.column, exc.value.message) == (
        "parser", line, column, message,
    )


def test_run_slr_rejects_grammar_with_scanner_reserved_terminal():
    grammar = _grammar("S", Production(41, "S", ("EOF",)))
    table = build_slr_table(grammar)
    assert isinstance(table.action[0, "EOF"], Shift)

    with pytest.raises(ValueError, match="terminal 'EOF' is reserved") as exc:
        run_slr(grammar, table, [Token("EOF", "", 1, 1)])

    assert type(exc.value) is ValueError


@pytest.mark.parametrize(
    ("case", "message"),
    [
        ("unknown-production", "unknown production 99"),
        ("missing-goto", "Missing SLR GOTO"),
        ("early-accept", "attempts to accept before EOF"),
        ("shift-eof", "attempts to shift EOF"),
    ],
)
def test_run_slr_reports_internal_table_errors_separately(case, message):
    grammar = _grammar("S", Production(41, "S", ("WORD",)))
    table = build_slr_table(grammar)
    after_word = table.action[0, "WORD"].state
    if case == "unknown-production":
        table.action[after_word, EOF] = Reduce(99)
    elif case == "missing-goto":
        del table.goto[0, "S"]
    elif case == "early-accept":
        table.action[0, "WORD"] = Accept()
    else:
        table.action[after_word, EOF] = Shift(after_word)

    with pytest.raises(RuntimeError, match=message):
        run_slr(grammar, table, [Token("WORD", "word", 1, 1), Token("EOF", "", 1, 5)])


@pytest.fixture(scope="module")
def mini_c():
    grammar = Grammar.from_json(MINI_C_RULES)
    return grammar, build_mini_c_slr_table(grammar), LexerGenerator.from_json().build()


def test_run_slr_accepts_scanned_mini_c_with_dangling_else(mini_c):
    grammar, table, scanner = mini_c
    tokens = scanner.scan("if (x) if (y) write(x); else write(y);")

    reductions = run_slr(grammar, table, tokens)

    assert tuple(production_id for production_id in reductions if production_id in (16, 17)) == (
        17, 16,
    )
    assert reductions[-1] == 1


def test_run_slr_reports_scanned_mini_c_syntax_error(mini_c):
    grammar, table, scanner = mini_c
    tokens = scanner.scan("int x;\nwrite(x)\n")

    with pytest.raises(ParseError) as exc:
        run_slr(grammar, table, tokens)

    assert (exc.value.phase, exc.value.line, exc.value.column) == ("parser", 3, 1)
    assert exc.value.message == "Unexpected token EOF; expected one of: SEMI"
