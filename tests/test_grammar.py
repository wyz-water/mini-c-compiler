import json
import tempfile
import unittest
from pathlib import Path

from lexer.scanner import LexerGenerator
from parser.grammar import Grammar, Production


MINI_C_RULES = Path(__file__).resolve().parent.parent / "rules" / "parser.json"


class TestGrammarFromJson(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "grammar.json"

    def load_json(self, data):
        self.path.write_text(json.dumps(data), encoding="utf-8")
        return Grammar.from_json(str(self.path))

    def test_loads_generic_grammar_in_file_order_with_epsilon(self):
        grammar = self.load_json({
            "start": "start",
            "productions": [
                {"id": 20, "lhs": "start", "rhs": ["item", "NEXT", "!"]},
                {"id": 3, "lhs": "NEXT", "rhs": ["ITEM"]},
                {"id": 8, "lhs": "NEXT", "rhs": []},
            ],
        })

        self.assertEqual(grammar.start, "start")
        self.assertEqual(grammar.productions, (
            Production(20, "start", ("item", "NEXT", "!")),
            Production(3, "NEXT", ("ITEM",)),
            Production(8, "NEXT", ()),
        ))
        self.assertEqual(grammar.nonterminals, {"start", "NEXT"})
        self.assertEqual(grammar.terminals, {"item", "ITEM", "!"})

    def test_loads_mini_c_grammar(self):
        grammar = Grammar.from_json(MINI_C_RULES)

        self.assertEqual(grammar.start, "S")
        self.assertEqual(grammar.productions[0], Production(1, "S", ("Program",)))
        self.assertIn(Production(4, "StatementList", ()), grammar.productions)

    def test_mini_c_terminals_match_lexer_token_kinds(self):
        grammar = Grammar.from_json(MINI_C_RULES)
        # Lexical samples cover all grammar terminals, not a parsed program.
        tokens = LexerGenerator.from_json().build().scan(
            "int if else while read write name 123 "
            "+ - * / < > <= >= == != = ; , ( ) { }"
        )

        self.assertEqual(grammar.terminals - {token.kind for token in tokens}, set())

    def test_rejects_malformed_json(self):
        self.path.write_text('{"start":', encoding="utf-8")

        with self.assertRaises(json.JSONDecodeError):
            Grammar.from_json(self.path)

    def test_rejects_invalid_grammar_structure(self):
        rule = {"id": 1, "lhs": "S", "rhs": []}
        cases = [
            ([], "Grammar must be a JSON object"),
            ({"productions": [rule]}, "start must be a non-empty string"),
            ({"start": "", "productions": [rule]}, "start must be a non-empty string"),
            ({"start": 1, "productions": [rule]}, "start must be a non-empty string"),
            ({"start": "S"}, "productions must be a list"),
            ({"start": "S", "productions": rule}, "productions must be a list"),
            ({"start": "S", "productions": [None]}, r"productions\[0\] must be a JSON object"),
        ]
        for data, message in cases:
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, message):
                self.load_json(data)

    def test_rejects_invalid_production_fields(self):
        rule = {"id": 1, "lhs": "S", "rhs": []}
        cases = [
            ("id", (None, True, "1", 1.0), "must be an integer"),
            ("lhs", (None, "", 1), "must be a non-empty string"),
            ("rhs", (None, "x"), "must be a list"),
            ("rhs", ([""], [1]), "must contain only non-empty strings"),
        ]
        for field, values, message in cases:
            for value in values:
                with self.subTest(field=field, value=value):
                    with self.assertRaisesRegex(ValueError, rf"productions\[0\]\.{field} {message}"):
                        self.load_json({"start": "S", "productions": [rule | {field: value}]})

    def test_rejects_duplicate_production_ids(self):
        with self.assertRaisesRegex(ValueError, "Duplicate production id: 7"):
            self.load_json({
                "start": "S",
                "productions": [
                    {"id": 7, "lhs": "S", "rhs": []},
                    {"id": 7, "lhs": "S", "rhs": ["x"]},
                ],
            })

    def test_rejects_start_not_defined_by_a_production(self):
        with self.assertRaisesRegex(ValueError, "Undefined start symbol: 'S'"):
            self.load_json({
                "start": "S",
                "productions": [{"id": 1, "lhs": "Other", "rhs": ["S"]}],
            })
