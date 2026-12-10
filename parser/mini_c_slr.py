"""SLR table construction with Mini-C's dangling-ELSE rule."""

from parser.grammar import Grammar, Production
from parser.lr0 import LR0Item
from parser.slr import Action, Reduce, Shift, SLRConflict, SLRTable, build_slr_table


_IF_PREFIX = ("IF", "LPAREN", "Expr", "RPAREN", "Statement")
_SHORT_IF = LR0Item(Production(16, "IfStmt", _IF_PREFIX), len(_IF_PREFIX))
_LONG_IF = LR0Item(
    Production(17, "IfStmt", (*_IF_PREFIX, "ELSE", "Statement")), len(_IF_PREFIX),
)


def _resolve_dangling_else(conflict: SLRConflict) -> tuple[Action, str] | None:
    if not isinstance(conflict.lookahead, str) or conflict.lookahead != "ELSE":
        return None
    if len(conflict.candidates) != 2:
        return None

    reduce, shift = conflict.candidates
    if isinstance(reduce.action, Shift):
        shift, reduce = reduce, shift
    if (
        reduce.action == Reduce(_SHORT_IF.production.id)
        and reduce.items == (_SHORT_IF,)
        and isinstance(shift.action, Shift)
        and shift.items == (_LONG_IF,)
    ):
        return shift.action, "ELSE binds to the nearest unmatched IF"
    return None


def build_mini_c_slr_table(grammar: Grammar) -> SLRTable:
    """Build a Mini-C SLR table, resolving only the exact dangling-ELSE conflict."""
    return build_slr_table(grammar, resolve_conflict=_resolve_dangling_else)
