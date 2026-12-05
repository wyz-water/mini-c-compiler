"""Build Mini-C AST nodes from the SLR driver's reductions."""

from collections.abc import Sequence
from functools import cache
from pathlib import Path

from parser.grammar import Grammar
from parser.mini_c_slr import build_mini_c_slr_table
from parser.slr import SLRTable
from parser.slr_driver import ParseError, _slr_steps
from shared.models import ASTNode, Token


_ASTValue = Token | ASTNode | list[ASTNode]


@cache
def _mini_c_grammar_and_table() -> tuple[Grammar, SLRTable]:
    rules = Path(__file__).resolve().parent.parent / "rules" / "parser.json"
    grammar = Grammar.from_json(rules)
    return grammar, build_mini_c_slr_table(grammar)


def _reduce_ast(production_id: int, values: list[_ASTValue]) -> _ASTValue:
    # Production IDs are from rules/parser.json.
    match production_id, values:
        case (1 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 21 | 28 | 31 | 34), [ASTNode() as node]:
            return node
        case 2, [list() as statements]:
            statements.reverse()
            return ASTNode("Program", children=statements)
        case 3, [ASTNode() as statement, list() as statements]:
            # StatementList is right-recursive, so collect in reverse until the container.
            statements.append(statement)
            return statements
        case 4, []:
            return []
        case 12, [_, Token(lexeme=name), _]:
            return ASTNode("VarDecl", name)
        case 13, [_, Token(lexeme=name), _, ASTNode() as initializer, _]:
            return ASTNode("VarDecl", name, [initializer])
        case 14, [Token(lexeme=name), _, ASTNode() as expression, _]:
            return ASTNode("Assign", name, [expression])
        case 15, [_, list() as statements, _]:
            statements.reverse()
            return ASTNode("Block", children=statements)
        case 16, [_, _, ASTNode() as condition, _, ASTNode() as then_branch]:
            return ASTNode("If", children=[condition, then_branch])
        case 17, [_, _, ASTNode() as condition, _, ASTNode() as then_branch, _, ASTNode() as else_branch]:
            return ASTNode("If", children=[condition, then_branch, else_branch])
        case 18, [_, _, ASTNode() as condition, _, ASTNode() as body]:
            return ASTNode("While", children=[condition, body])
        case 19, [_, _, Token(lexeme=name), _, _]:
            return ASTNode("Read", name)
        case 20, [_, _, ASTNode() as expression, _, _]:
            return ASTNode("Write", children=[expression])
        case (22 | 23 | 24 | 25 | 26 | 27 | 29 | 30 | 32 | 33), [ASTNode() as left, Token(lexeme=operator), ASTNode() as right]:
            return ASTNode("BinaryOp", operator, [left, right])
        case 35, [Token(lexeme=name)]:
            return ASTNode("Identifier", name)
        case 36, [Token() as number]:
            lexeme = number.lexeme
            if not (lexeme.isascii() and lexeme.isdecimal()):
                raise ParseError(number.line, number.column, "Invalid integer literal")
            try:
                value = int(lexeme.lstrip("0") or "0")
            except ValueError:
                raise ParseError(
                    number.line, number.column, "Integer literal exceeds Python's digit limit",
                ) from None
            return ASTNode("Number", value)
        case 37, [_, ASTNode() as expression, _]:
            return expression
        case _:
            raise RuntimeError(f"No matching Mini-C AST action for production {production_id}")


def parse(tokens: Sequence[Token]) -> ASTNode:
    """Parse a Mini-C token sequence with a final EOF into a Program AST."""
    grammar, table = _mini_c_grammar_and_table()
    values: list[_ASTValue] = []
    for step in _slr_steps(grammar, table, tokens):
        if isinstance(step, Token):
            values.append(step)
        else:
            count = len(step.rhs)
            operands = []
            if count:
                operands = values[-count:]
                del values[-count:]
            values.append(_reduce_ast(step.id, operands))

    if len(values) == 1 and isinstance(root := values[0], ASTNode) and root.kind == "Program":
        return root
    raise RuntimeError("Mini-C parser accepted without a Program AST")
