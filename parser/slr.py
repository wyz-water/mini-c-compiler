"""SLR(1) tables and conflict diagnostics for a context-free grammar."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from parser.first_follow import EOF, _Marker, compute_first_follow
from parser.grammar import Grammar
from parser.lr0 import LR0Item, build_lr0_automaton


@dataclass(frozen=True)
class Shift:
    state: int


@dataclass(frozen=True)
class Reduce:
    production_id: int


@dataclass(frozen=True)
class Accept:
    pass


Action = Shift | Reduce | Accept
Lookahead = str | Literal[_Marker.EOF]
_ActionCell = tuple[int, Lookahead]


@dataclass(frozen=True)
class ActionCandidate:
    action: Action
    items: tuple[LR0Item, ...]


@dataclass(frozen=True)
class SLRConflict:
    state: int
    lookahead: Lookahead
    candidates: tuple[ActionCandidate, ...]


ConflictResolver = Callable[[SLRConflict], tuple[Action, str] | None]


@dataclass(frozen=True)
class SLRConflictResolution:
    conflict: SLRConflict
    action: Action
    reason: str


@dataclass
class SLRTable:
    action: dict[_ActionCell, Action]
    goto: dict[tuple[int, str], int]
    states: tuple[frozenset[LR0Item], ...]
    resolved_conflicts: tuple[SLRConflictResolution, ...] = ()


class SLRConflictError(ValueError):
    def __init__(self, conflicts: tuple[SLRConflict, ...]):
        self.conflicts = conflicts
        lines = [f"SLR(1) conflicts ({len(conflicts)}):"]
        for conflict in conflicts:
            lookahead = "<EOF>" if conflict.lookahead is EOF else repr(conflict.lookahead)
            candidates = "; ".join(
                f"{candidate.action!r} from {candidate.items!r}"
                for candidate in conflict.candidates
            )
            lines.append(f"state {conflict.state}, lookahead {lookahead}: {candidates}")
        super().__init__("\n".join(lines))


def build_slr_table(
    grammar: Grammar, *, resolve_conflict: ConflictResolver | None = None,
) -> SLRTable:
    """Build ACTION and GOTO, or raise with every unresolved ACTION conflict.

    A resolver receives the complete conflict and returns a candidate action and
    reason, or None to leave the conflict unresolved.
    """
    automaton = build_lr0_automaton(grammar)
    _, follow = compute_first_follow(grammar)
    goto = {
        (state, symbol): target
        for (state, symbol), target in automaton.transitions.items()
        if symbol in grammar.nonterminals
    }
    candidates: dict[_ActionCell, dict[Action, list[LR0Item]]] = {}

    def add(state: int, lookahead: Lookahead, action: Action, item: LR0Item) -> None:
        actions = candidates.setdefault((state, lookahead), {})
        actions.setdefault(action, []).append(item)

    for state, items in enumerate(automaton.states):
        for item in sorted(items, key=lambda item: (item.production.id, item.dot)):
            symbol = item.next_symbol
            if symbol is not None:
                if symbol in grammar.terminals:
                    add(state, symbol, Shift(automaton.transitions[state, symbol]), item)
            elif item.production == automaton.start_production:
                add(state, EOF, Accept(), item)
            else:
                for lookahead in follow[item.production.lhs]:
                    if isinstance(lookahead, str) or lookahead is EOF:
                        add(state, lookahead, Reduce(item.production.id), item)

    conflicts = []
    resolved_conflicts = []
    action = {}
    cells = sorted(candidates, key=lambda cell: (cell[0], cell[1] is not EOF, str(cell[1])))
    for state, lookahead in cells:
        actions = candidates[state, lookahead]
        if len(actions) == 1:
            action[state, lookahead] = next(iter(actions))
            continue

        conflict = SLRConflict(state, lookahead, tuple(
            ActionCandidate(candidate, tuple(items)) for candidate, items in actions.items()
        ))
        resolution = resolve_conflict(conflict) if resolve_conflict is not None else None
        if resolution is None:
            conflicts.append(conflict)
            continue

        selected, reason = resolution
        chosen = next(
            (candidate.action for candidate in conflict.candidates if candidate.action == selected),
            None,
        )
        if chosen is None:
            raise ValueError(
                f"Conflict resolver selected {selected!r}, not an ACTION candidate "
                f"for state {state}, lookahead {lookahead!r}"
            )
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Conflict resolution requires a non-empty reason")
        action[state, lookahead] = chosen
        resolved_conflicts.append(SLRConflictResolution(conflict, chosen, reason))

    if conflicts:
        raise SLRConflictError(tuple(conflicts))
    return SLRTable(action, goto, automaton.states, tuple(resolved_conflicts))
