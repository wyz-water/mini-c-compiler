"""Internal driver for scanner tokens using a prebuilt SLR table."""

from collections.abc import Iterator, Sequence

from parser.first_follow import EOF
from parser.grammar import Grammar, Production
from parser.slr import Accept, Reduce, Shift, SLRTable
from shared.models import Token


_EOF_KIND = "EOF"


class ParseError(ValueError):
    def __init__(self, line: int, column: int, message: str):
        self.phase = "parser"
        self.line = line
        self.column = column
        self.message = message
        super().__init__(f"Parser error at {line}:{column}: {message}")


def _validate_token_stream(tokens: Sequence[Token]) -> None:
    line, column = 1, 1
    for index, token in enumerate(tokens):
        if not isinstance(token, Token):
            raise ParseError(line, column, f"Expected a Token at index {index}")
        if (
            type(token.line) is not int or token.line < 1
            or type(token.column) is not int or token.column < 1
        ):
            raise ParseError(line, column, f"Invalid Token coordinates at index {index}")
        line, column = token.line, token.column
        if not isinstance(token.kind, str) or not token.kind:
            raise ParseError(line, column, "Token kind must be a non-empty string")
        if not isinstance(token.lexeme, str):
            raise ParseError(line, column, "Token lexeme must be a string")
        if token.kind == _EOF_KIND:
            if index != len(tokens) - 1:
                raise ParseError(line, column, "EOF must appear exactly once and at the end")
            if token.lexeme != "":
                raise ParseError(line, column, "EOF token must have an empty lexeme")
            return
    raise ParseError(line, column, "Missing final EOF token")


def run_slr(grammar: Grammar, table: SLRTable, tokens: Sequence[Token]) -> tuple[int, ...]:
    """Return original production IDs in reduction order on acceptance."""
    return tuple(
        step.id for step in _slr_steps(grammar, table, tokens) if isinstance(step, Production)
    )


def _slr_steps(
    grammar: Grammar, table: SLRTable, tokens: Sequence[Token],
) -> Iterator[Token | Production]:
    """Yield the shifted token or reduced production after a valid transition."""
    if _EOF_KIND in grammar.terminals:
        raise ValueError("Grammar terminal 'EOF' is reserved by the scanner token interface")
    _validate_token_stream(tokens)
    if not table.states:
        raise RuntimeError("SLR table has no initial state")

    productions = {production.id: production for production in grammar.productions}
    states = [0]
    position = 0

    while True:
        token = tokens[position]
        lookahead = EOF if token.kind == _EOF_KIND else token.kind
        state = states[-1]
        action = table.action.get((state, lookahead))
        if action is None:
            expected = sorted(
                _EOF_KIND if kind is EOF else kind
                for action_state, kind in table.action
                if action_state == state
            )
            message = f"Unexpected token {token.kind}"
            if token.lexeme:
                message += f" ({token.lexeme!r})"
            if expected:
                message += f"; expected one of: {', '.join(expected)}"
            raise ParseError(token.line, token.column, message)

        if isinstance(action, Shift):
            if lookahead is EOF:
                raise RuntimeError("SLR table attempts to shift EOF")
            next_state = action.state
            position += 1
            step: Token | Production = token
        elif isinstance(action, Reduce):
            production = productions.get(action.production_id)
            if production is None:
                raise RuntimeError(f"SLR reduction refers to unknown production {action.production_id}")
            count = len(production.rhs)
            if count >= len(states):
                raise RuntimeError(f"SLR reduction {production.id} would remove the initial state")
            if count:
                del states[-count:]
            next_state = table.goto.get((states[-1], production.lhs))
            if next_state is None:
                raise RuntimeError(f"Missing SLR GOTO from state {states[-1]} on {production.lhs!r}")
            step = production
        elif isinstance(action, Accept):
            if lookahead is not EOF:
                raise RuntimeError("SLR table attempts to accept before EOF")
            return
        else:
            raise RuntimeError(f"Unknown SLR action: {action!r}")

        if not 0 <= next_state < len(table.states):
            raise RuntimeError(f"SLR transition from state {state} targets invalid state {next_state}")
        states.append(next_state)
        yield step
