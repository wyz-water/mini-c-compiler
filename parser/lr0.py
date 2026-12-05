"""Canonical LR(0) item sets and transitions for a context-free grammar."""

from collections.abc import Iterable
from dataclasses import dataclass

from parser.grammar import Grammar, Production


@dataclass(frozen=True)
class LR0Item:
    production: Production
    dot: int

    @property
    def next_symbol(self) -> str | None:
        """Return the symbol after the dot, or None for a completed item."""
        if self.dot == len(self.production.rhs):
            return None
        return self.production.rhs[self.dot]


_ItemSet = frozenset[LR0Item]
_ProductionsByLhs = dict[str, list[Production]]


@dataclass
class LR0Automaton:
    """Augmented grammar and reachable states; the initial state has ID 0."""

    grammar: Grammar
    states: tuple[_ItemSet, ...]
    transitions: dict[tuple[int, str], int]

    @property
    def start_production(self) -> Production:
        return self.grammar.productions[0]


def _augment(grammar: Grammar) -> Grammar:
    symbols = grammar.nonterminals | grammar.terminals
    start = grammar.start + "'"
    while start in symbols:
        start += "'"

    production_id = max(production.id for production in grammar.productions) + 1
    start_production = Production(production_id, start, (grammar.start,))
    return Grammar(
        start=start,
        productions=(start_production, *grammar.productions),
        nonterminals=grammar.nonterminals | {start},
        terminals=grammar.terminals,
    )


def _closure(items: Iterable[LR0Item], productions_by_lhs: _ProductionsByLhs) -> _ItemSet:
    closed = set(items)
    pending = list(closed)
    while pending:
        symbol = pending.pop().next_symbol
        if symbol is None or symbol not in productions_by_lhs:
            continue
        for production in productions_by_lhs[symbol]:
            item = LR0Item(production, 0)
            if item not in closed:
                closed.add(item)
                pending.append(item)
    return frozenset(closed)


def _goto(items: _ItemSet, symbol: str, productions_by_lhs: _ProductionsByLhs) -> _ItemSet:
    advanced = (
        LR0Item(item.production, item.dot + 1)
        for item in items
        if item.next_symbol == symbol
    )
    return _closure(advanced, productions_by_lhs)


def build_lr0_automaton(grammar: Grammar) -> LR0Automaton:
    """Number states in breadth-first order, visiting edges in symbol order."""
    augmented = _augment(grammar)
    productions_by_lhs: _ProductionsByLhs = {}
    for production in augmented.productions:
        productions_by_lhs.setdefault(production.lhs, []).append(production)

    initial = _closure((LR0Item(augmented.productions[0], 0),), productions_by_lhs)
    states = [initial]
    state_ids = {initial: 0}
    transitions: dict[tuple[int, str], int] = {}

    state_id = 0
    while state_id < len(states):
        items = states[state_id]
        symbols = {symbol for item in items if (symbol := item.next_symbol) is not None}
        for symbol in sorted(symbols):
            target = _goto(items, symbol, productions_by_lhs)
            if target not in state_ids:
                state_ids[target] = len(states)
                states.append(target)
            transitions[state_id, symbol] = state_ids[target]
        state_id += 1

    return LR0Automaton(augmented, tuple(states), transitions)
