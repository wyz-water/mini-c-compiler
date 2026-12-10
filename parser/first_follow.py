"""Fixed-point FIRST and FOLLOW sets for a context-free grammar."""

from enum import Enum

from parser.grammar import Grammar


class _Marker(Enum):
    EPSILON = "ε"
    EOF = "EOF"


# These markers are not grammar strings or lexer token kinds.
EPSILON = _Marker.EPSILON
EOF = _Marker.EOF

_SetSymbol = str | _Marker
_SymbolSets = dict[str, set[_SetSymbol]]


def _first_of_sequence(
    symbols: tuple[str, ...], first: _SymbolSets
) -> set[_SetSymbol]:
    result: set[_SetSymbol] = set()
    for symbol in symbols:
        symbol_first = first[symbol]
        result.update(symbol_first - {EPSILON})
        if EPSILON not in symbol_first:
            return result
    result.add(EPSILON)
    return result


def compute_first_follow(grammar: Grammar) -> tuple[_SymbolSets, _SymbolSets]:
    """Return (FIRST for all symbols, FOLLOW for nonterminals).

    EPSILON marks a nullable FIRST entry; EOF marks end of input in FOLLOW.
    Both markers are distinct from all grammar strings, including "ε" and
    the lexer token kind "EOF".
    """
    first: _SymbolSets = {symbol: set() for symbol in grammar.nonterminals}
    for terminal in grammar.terminals:
        first[terminal] = {terminal}

    changed = True
    while changed:
        changed = False
        for production in grammar.productions:
            additions = _first_of_sequence(production.rhs, first)
            target = first[production.lhs]
            if not additions.issubset(target):
                target.update(additions)
                changed = True

    follow: _SymbolSets = {symbol: set() for symbol in grammar.nonterminals}
    follow[grammar.start].add(EOF)
    changed = True
    while changed:
        changed = False
        for production in grammar.productions:
            for index, symbol in enumerate(production.rhs):
                if symbol not in follow:
                    continue
                additions = _first_of_sequence(production.rhs[index + 1:], first)
                if EPSILON in additions:
                    additions.remove(EPSILON)
                    additions.update(follow[production.lhs])
                target = follow[symbol]
                if not additions.issubset(target):
                    target.update(additions)
                    changed = True

    return first, follow
