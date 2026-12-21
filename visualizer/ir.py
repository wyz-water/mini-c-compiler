"""Render C's Quadruple records without changing operand order."""

from shared.models import Quadruple


def format_quad(q: Quadruple) -> str:
    return repr((q.op, q.arg1, q.arg2, q.result))


def format_tac(q: Quadruple) -> str:
    op, a, b, dest = q.op, q.arg1, q.arg2, q.result
    if op in {"+", "-", "*", "/", "<", "<=", ">", ">=", "==", "!="}:
        return f"{dest} = {a} {op} {b}"
    if op == "=":
        return f"{dest} = {a}"
    if op == "READ":
        return f"read {dest}"
    if op == "WRITE":
        return f"write {a}"
    if op == "LABEL":
        return f"{a}:"
    if op == "JMP":
        return f"goto {dest}"
    if op == "JZ":
        return f"ifFalse {a} goto {dest}"
    raise ValueError(f"Unknown IR operation: {op!r}")
