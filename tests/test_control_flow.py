from pathlib import Path

import pytest

import compiler
from lexer.scanner import LexerGenerator
from parser import parse
from shared.models import Quadruple as Q


@pytest.fixture
def program():
    source = Path("examples/control.mc").read_text(encoding="utf-8")
    return parse(LexerGenerator.from_json().build().scan(source))


def test_control_structure(program):
    branch, loop = program.children
    assert (branch.kind, loop.kind) == ("If", "While")
    assert branch.children[1].children[0].kind == "Write"
    assert branch.children[2].children[0].kind == "Read"
    assert loop.children[1].children[0].kind == "Assign"


@pytest.mark.skipif(not hasattr(compiler, "generate"), reason="Awaiting C's compiler.generate")
def test_actual_control_ir(program):
    assert compiler.generate(program) == [
        Q("<", "x", 5, "t1"), Q("JZ", "t1", None, "L1"),
        Q("WRITE", "x"), Q("JMP", result="L2"), Q("LABEL", "L1"),
        Q("READ", result="x"), Q("LABEL", "L2"), Q("LABEL", "L3"),
        Q("<", "x", 10, "t2"), Q("JZ", "t2", None, "L4"),
        Q("+", "x", 1, "t3"), Q("=", "t3", None, "x"),
        Q("JMP", result="L3"), Q("LABEL", "L4"),
    ]
