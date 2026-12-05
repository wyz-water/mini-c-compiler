import json
from pathlib import Path

from parser.first_follow import EOF, EPSILON, compute_first_follow
from parser.grammar import Grammar


MINI_C_RULES = Path(__file__).resolve().parent.parent / "rules" / "parser.json"


def _load_grammar(
    path: Path, start: str, *rules: tuple[str, tuple[str, ...]]
) -> Grammar:
    path.write_text(json.dumps({
        "start": start,
        "productions": [
            {"id": index, "lhs": lhs, "rhs": rhs}
            for index, (lhs, rhs) in enumerate(rules, start=1)
        ],
    }), encoding="utf-8")
    return Grammar.from_json(path)


def test_compute_first_follow_nullable_prefixes_and_suffixes(tmp_path):
    grammar = _load_grammar(
        tmp_path / "grammar.json", "S",
        ("S", ("T", "end")),
        ("T", ("A", "B", "C")),
        ("T", ("D", "A", "B")),
        ("A", ("a",)),
        ("A", ()),
        ("B", ("b",)),
        ("B", ()),
        ("C", ("c",)),
        ("D", ("d",)),
    )

    first, follow = compute_first_follow(grammar)

    assert first == {
        "S": {"a", "b", "c", "d"},
        "T": {"a", "b", "c", "d"},
        "A": {"a", EPSILON},
        "B": {"b", EPSILON},
        "C": {"c"},
        "D": {"d"},
        **{symbol: {symbol} for symbol in grammar.terminals},
    }
    assert follow == {
        "S": {EOF},
        "T": {"end"},
        "A": {"b", "c", "end"},
        "B": {"c", "end"},
        "C": {"end"},
        "D": {"a", "b", "end"},
    }


def test_compute_first_follow_left_recursion_and_cycles(tmp_path):
    grammar = _load_grammar(
        tmp_path / "grammar.json", "S",
        ("C", ("B",)),
        ("B", ("C",)),
        ("B", ("b",)),
        ("B", ()),
        ("A", ("B",)),
        ("A", ("A", "x")),
        ("S", ("A",)),
        ("Dead", ("Dead",)),
    )

    first, follow = compute_first_follow(grammar)

    assert first["S"] == first["A"] == {"b", "x", EPSILON}
    assert first["B"] == first["C"] == {"b", EPSILON}
    assert first["Dead"] == set()
    assert follow == {
        "S": {EOF},
        "A": {"x", EOF},
        "B": {"x", EOF},
        "C": {"x", EOF},
        "Dead": set(),
    }


def test_compute_first_follow_markers_are_not_grammar_strings(tmp_path):
    grammar = _load_grammar(
        tmp_path / "grammar.json", "S",
        ("S", ("A", "ε")),
        ("S", ("A", "EOF")),
        ("S", ("x", "A")),
        ("A", ()),
    )

    first, follow = compute_first_follow(grammar)

    assert first["S"] == {"ε", "EOF", "x"}
    assert first["A"] == {EPSILON}
    assert first["ε"] == {"ε"}
    assert first["EOF"] == {"EOF"}
    assert follow == {"S": {EOF}, "A": {"ε", "EOF", EOF}}
    assert EPSILON not in first["S"]
    assert EPSILON not in follow["A"]
    assert "EOF" not in follow["S"]


def test_compute_first_follow_mini_c():
    first, follow = compute_first_follow(Grammar.from_json(MINI_C_RULES))
    statement_starters = {"INT", "IDENT", "IF", "WHILE", "READ", "WRITE", "LBRACE"}

    assert first["S"] == first["Program"] == first["StatementList"] == (
        statement_starters | {EPSILON}
    )
    assert first["Statement"] == statement_starters
    assert first["Expr"] == {"IDENT", "NUMBER", "LPAREN"}
    assert follow["S"] == follow["Program"] == {EOF}
    assert follow["StatementList"] == {"RBRACE", EOF}
    assert follow["Statement"] == follow["IfStmt"] == (
        statement_starters | {"ELSE", "RBRACE", EOF}
    )
    assert follow["Expr"] == {"RPAREN", "SEMI"}
