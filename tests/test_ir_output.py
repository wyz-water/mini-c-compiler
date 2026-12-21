import pytest

from shared.models import Quadruple as Q
from visualizer.ir import format_quad, format_tac


def test_basic():
    rows = [Q("=", 2, None, "a"), Q("+", "a", 3, "t1"),
            Q("=", "t1", None, "a"), Q("WRITE", "a")]
    assert format_quad(rows[0]) == "('=', 2, None, 'a')"
    assert list(map(format_tac, rows)) == ["a = 2", "t1 = a + 3", "a = t1", "write a"]


def test_control_flow():
    rows = [Q("<", "x", 5, "t1"), Q("JZ", "t1", None, "L1"),
            Q("WRITE", "x"), Q("JMP", result="L2"), Q("LABEL", "L1"),
            Q("READ", result="x"), Q("LABEL", "L2")]
    assert list(map(format_tac, rows)) == [
        "t1 = x < 5", "ifFalse t1 goto L1", "write x", "goto L2",
        "L1:", "read x", "L2:"]
    with pytest.raises(ValueError):
        format_tac(Q("UNKNOWN"))
