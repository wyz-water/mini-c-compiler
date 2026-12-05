from pathlib import Path

import pytest

from parser.first_follow import EOF, EPSILON
from parser.grammar import Grammar, Production
from parser.lr0 import LR0Item, build_lr0_automaton
from parser.slr import (
    Accept, ActionCandidate, Reduce, Shift, SLRConflict, SLRConflictError, build_slr_table,
)


MINI_C_RULES = Path(__file__).resolve().parent.parent / "rules" / "parser.json"


def _grammar(start: str, *productions: Production) -> Grammar:
    nonterminals = frozenset(production.lhs for production in productions)
    terminals = frozenset(
        symbol for production in productions for symbol in production.rhs
    ) - nonterminals
    return Grammar(start, productions, nonterminals, terminals)


def test_slr_table_shifts_gotos_and_reduces_only_on_follow():
    start = Production(17, "S", ("A",))
    literal_eof = Production(13, "S", ("A", "EOF"))
    literal_epsilon = Production(5, "S", ("A", "ε"))
    atom = Production(23, "A", ("atom",))
    atom_next = Production(61, "A", ("atom", "next"))
    empty = Production(-4, "A", ())
    grammar = _grammar("S", start, literal_eof, literal_epsilon, atom, atom_next, empty)
    table = build_slr_table(grammar)

    # Two items support the same shift on "atom", not a conflict.
    assert {item for item in table.states[0] if item.next_symbol == "atom"} == {
        LR0Item(atom, 0), LR0Item(atom_next, 0),
    }
    shift = table.action[0, "atom"]
    assert isinstance(shift, Shift)
    after_atom = shift.state
    assert table.states[after_atom] == {LR0Item(atom, 1), LR0Item(atom_next, 1)}
    assert (0, "atom") not in table.goto
    assert all(lookahead is not EPSILON for _, lookahead in table.action)
    for production, state in ((empty, 0), (atom, after_atom)):
        reductions = {cell for cell, action in table.action.items() if action == Reduce(production.id)}
        assert reductions == {(state, EOF), (state, "EOF"), (state, "ε")}
    assert isinstance(table.action[after_atom, "next"], Shift)

    after_a = table.goto[0, "A"]
    assert (0, "A") not in table.action
    assert table.action[after_a, EOF] == Reduce(start.id)
    assert isinstance(table.action[after_a, "EOF"], Shift)
    assert isinstance(table.action[after_a, "ε"], Shift)
    assert {cell for cell, action in table.action.items() if action == Accept()} == {
        (table.goto[0, "S"], EOF),
    }


def test_slr_table_reports_all_conflicts_and_candidate_items():
    empty_first = Production(25, "A", ())
    empty_second = Production(12, "A", ())
    short = Production(51, "A", ("x",))
    long = Production(52, "A", ("x", "tail"))
    grammar = _grammar(
        "S", Production(1, "S", ("A", "x")), Production(2, "S", ("y", "A", "x")),
        empty_first, empty_second, short, long,
    )
    transitions = build_lr0_automaton(grammar).transitions

    with pytest.raises(SLRConflictError) as exc:
        build_slr_table(grammar)

    after_y = transitions[0, "y"]
    assert exc.value.conflicts == tuple(
        SLRConflict(state, "x", (
            ActionCandidate(Reduce(12), (LR0Item(empty_second, 0),)),
            ActionCandidate(Reduce(25), (LR0Item(empty_first, 0),)),
            ActionCandidate(Shift(transitions[state, "x"]), (LR0Item(short, 0), LR0Item(long, 0))),
        ))
        for state in (0, after_y)
    )
    message = str(exc.value)
    assert "SLR(1) conflicts (2)" in message
    assert "state 0, lookahead 'x'" in message
    assert f"state {after_y}, lookahead 'x'" in message
    assert "Reduce(production_id=12)" in message
    assert f"Shift(state={transitions[0, 'x']})" in message


def test_slr_table_reports_mini_c_dangling_else_conflict():
    grammar = Grammar.from_json(MINI_C_RULES)

    with pytest.raises(SLRConflictError) as exc:
        build_slr_table(grammar)

    assert exc.value.conflicts == (
        SLRConflict(70, "ELSE", (
            ActionCandidate(Reduce(16), (LR0Item(Production(
                16, "IfStmt", ("IF", "LPAREN", "Expr", "RPAREN", "Statement"),
            ), 5),)),
            ActionCandidate(Shift(75), (LR0Item(Production(
                17, "IfStmt", ("IF", "LPAREN", "Expr", "RPAREN", "Statement", "ELSE", "Statement"),
            ), 5),)),
        )),
    )
