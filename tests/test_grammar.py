import json
from pathlib import Path

import pytest

from lexer.scanner import LexerGenerator
from parser.grammar import Grammar, Production


MINI_C_RULES = Path(__file__).resolve().parent.parent / "rules" / "parser.json"
VALID_PRODUCTION = {"id": 1, "lhs": "S", "rhs": []}


@pytest.fixture
def grammar_path(tmp_path: Path) -> Path:
    return tmp_path / "grammar.json"


def _load_json(path: Path, data: object) -> Grammar:
    path.write_text(json.dumps(data), encoding="utf-8")
    return Grammar.from_json(str(path))


def test_loads_generic_grammar_in_file_order_with_epsilon(grammar_path):
    grammar = _load_json(grammar_path, {
        "start": "start",
        "productions": [
            {"id": 20, "lhs": "start", "rhs": ["item", "NEXT", "!"]},
            {"id": 3, "lhs": "NEXT", "rhs": ["ITEM"]},
            {"id": 8, "lhs": "NEXT", "rhs": []},
        ],
    })

    assert grammar.start == "start"
    assert grammar.productions == (
        Production(20, "start", ("item", "NEXT", "!")),
        Production(3, "NEXT", ("ITEM",)),
        Production(8, "NEXT", ()),
    )
    assert grammar.nonterminals == {"start", "NEXT"}
    assert grammar.terminals == {"item", "ITEM", "!"}


def test_loads_mini_c_grammar():
    grammar = Grammar.from_json(MINI_C_RULES)

    assert grammar.start == "S"
    assert grammar.productions[0] == Production(1, "S", ("Program",))
    assert Production(4, "StatementList", ()) in grammar.productions


def test_mini_c_terminals_match_lexer_token_kinds():
    grammar = Grammar.from_json(MINI_C_RULES)
    # Lexical samples cover all grammar terminals, not a parsed program.
    tokens = LexerGenerator.from_json().build().scan(
        "int if else while read write name 123 "
        "+ - * / < > <= >= == != = ; , ( ) { }"
    )

    assert grammar.terminals - {token.kind for token in tokens} == set()


def test_rejects_malformed_json(grammar_path):
    grammar_path.write_text('{"start":', encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        Grammar.from_json(grammar_path)


@pytest.mark.parametrize(
    "data, message",
    [
        ([], "Grammar must be a JSON object"),
        ({"productions": [VALID_PRODUCTION]}, "start must be a non-empty string"),
        ({"start": "", "productions": [VALID_PRODUCTION]}, "start must be a non-empty string"),
        ({"start": 1, "productions": [VALID_PRODUCTION]}, "start must be a non-empty string"),
        ({"start": "S"}, "productions must be a list"),
        ({"start": "S", "productions": VALID_PRODUCTION}, "productions must be a list"),
        ({"start": "S", "productions": [None]}, r"productions\[0\] must be a JSON object"),
    ],
)
def test_rejects_invalid_grammar_structure(grammar_path, data, message):
    with pytest.raises(ValueError, match=message):
        _load_json(grammar_path, data)


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("id", None, "must be an integer"),
        ("id", True, "must be an integer"),
        ("id", "1", "must be an integer"),
        ("id", 1.0, "must be an integer"),
        ("lhs", None, "must be a non-empty string"),
        ("lhs", "", "must be a non-empty string"),
        ("lhs", 1, "must be a non-empty string"),
        ("rhs", None, "must be a list"),
        ("rhs", "x", "must be a list"),
        ("rhs", [""], "must contain only non-empty strings"),
        ("rhs", [1], "must contain only non-empty strings"),
    ],
)
def test_rejects_invalid_production_fields(grammar_path, field, value, message):
    with pytest.raises(ValueError, match=rf"productions\[0\]\.{field} {message}"):
        _load_json(grammar_path, {
            "start": "S",
            "productions": [VALID_PRODUCTION | {field: value}],
        })


def test_rejects_duplicate_production_ids(grammar_path):
    with pytest.raises(ValueError, match="Duplicate production id: 7"):
        _load_json(grammar_path, {
            "start": "S",
            "productions": [
                {"id": 7, "lhs": "S", "rhs": []},
                {"id": 7, "lhs": "S", "rhs": ["x"]},
            ],
        })


def test_rejects_start_not_defined_by_a_production(grammar_path):
    with pytest.raises(ValueError, match="Undefined start symbol: 'S'"):
        _load_json(grammar_path, {
            "start": "S",
            "productions": [{"id": 1, "lhs": "Other", "rhs": ["S"]}],
        })
