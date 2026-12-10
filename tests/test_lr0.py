from parser.grammar import Grammar, Production
from parser.lr0 import LR0Item, build_lr0_automaton


def _grammar(start: str, *productions: Production) -> Grammar:
    nonterminals = frozenset(production.lhs for production in productions)
    terminals = frozenset(
        symbol for production in productions for symbol in production.rhs
    ) - nonterminals
    return Grammar(start, productions, nonterminals, terminals)


def test_lr0_closure_and_goto_handle_left_recursion_and_empty_rhs():
    start = Production(1, "S", ("A",))
    left_recursive = Production(2, "A", ("A", "x"))
    a_to_b = Production(3, "A", ("B",))
    b_to_a = Production(4, "B", ("A",))
    empty = Production(5, "B", ())
    terminal = Production(6, "B", ("y",))
    unreachable = Production(7, "Dead", ("dead",))
    grammar = _grammar(
        "S", start, left_recursive, a_to_b, b_to_a, empty, terminal, unreachable
    )

    automaton = build_lr0_automaton(grammar)

    assert LR0Item(empty, 0).next_symbol is None
    assert automaton.states == (
        frozenset({
            LR0Item(automaton.start_production, 0),
            LR0Item(start, 0),
            LR0Item(left_recursive, 0),
            LR0Item(a_to_b, 0),
            LR0Item(b_to_a, 0),
            LR0Item(empty, 0),
            LR0Item(terminal, 0),
        }),
        frozenset({LR0Item(start, 1), LR0Item(left_recursive, 1), LR0Item(b_to_a, 1)}),
        frozenset({LR0Item(a_to_b, 1)}),
        frozenset({LR0Item(automaton.start_production, 1)}),
        frozenset({LR0Item(terminal, 1)}),
        frozenset({LR0Item(left_recursive, 2)}),
    )
    assert automaton.transitions == {
        (0, "A"): 1,
        (0, "B"): 2,
        (0, "S"): 3,
        (0, "y"): 4,
        (1, "x"): 5,
    }


def test_lr0_reuses_equal_states_and_keeps_distinct_item_sets():
    start = Production(1, "S", ("C", "C"))
    recursive = Production(2, "C", ("x", "C"))
    terminal = Production(3, "C", ("y",))

    automaton = build_lr0_automaton(_grammar("S", start, recursive, terminal))

    c_items = {LR0Item(recursive, 0), LR0Item(terminal, 0)}
    assert len(automaton.states) == 7
    assert automaton.states[1] == c_items | {LR0Item(start, 1)}
    assert automaton.states[3] == c_items | {LR0Item(recursive, 1)}
    assert automaton.states[5] == {LR0Item(start, 2)}
    assert automaton.states[6] == {LR0Item(recursive, 2)}
    assert automaton.transitions == {
        (0, "C"): 1,
        (0, "S"): 2,
        (0, "x"): 3,
        (0, "y"): 4,
        (1, "C"): 5,
        (1, "x"): 3,
        (1, "y"): 4,
        (3, "C"): 6,
        (3, "x"): 3,
        (3, "y"): 4,
    }


def test_lr0_augmentation_preserves_productions_and_avoids_collisions():
    start = Production(17, "S", ("S'", "S''", "EOF", "ε"))
    empty = Production(-4, "S'", ())
    x = Production(0, "S'", ("x",))
    y = Production(1, "S'", ("y",))
    grammar = _grammar("S", start, empty, x, y)

    automaton = build_lr0_automaton(grammar)
    augmented = automaton.grammar
    augmented_start = automaton.start_production

    assert grammar == _grammar("S", start, empty, x, y)
    assert augmented is not grammar
    assert augmented.start == augmented_start.lhs
    assert augmented_start.rhs == (grammar.start,)
    assert augmented_start.lhs not in grammar.nonterminals | grammar.terminals
    assert augmented_start.id not in {production.id for production in grammar.productions}
    assert augmented.nonterminals == grammar.nonterminals | {augmented_start.lhs}
    assert augmented.terminals == grammar.terminals
    assert len(augmented.productions) == len(grammar.productions) + 1
    assert all(
        actual is original
        for actual, original in zip(augmented.productions[1:], grammar.productions)
    )
    assert next(
        item.production for item in automaton.states[0] if item.production.id == start.id
    ) is start

    # Literal terminal names remain usable; neither marker creates an implicit edge.
    after_nonterminal = automaton.transitions[0, "S'"]
    after_quotes = automaton.transitions[after_nonterminal, "S''"]
    after_eof = automaton.transitions[after_quotes, "EOF"]
    after_epsilon = automaton.transitions[after_eof, "ε"]
    assert automaton.states[after_epsilon] == {LR0Item(start, 4)}
