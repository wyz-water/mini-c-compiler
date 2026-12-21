"""Generate three-address code (quadruples) from a Mini-C AST."""

from shared.models import ASTNode, Quadruple


class IRGenerator:
    def __init__(self) -> None:
        self._quadruples: list[Quadruple] = []
        self._temp_count = 0
        self._label_count = 0
        self._reserved: set[str] = set()

    def generate(self, ast: ASTNode) -> list[Quadruple]:
        self._quadruples = []
        self._temp_count = 0
        self._label_count = 0
        self._reserved = self._collect_names(ast)
        self._statement(ast)
        return list(self._quadruples)

    @staticmethod
    def _collect_names(node: ASTNode) -> set[str]:
        names: set[str] = set()
        stack = [node]
        while stack:
            current = stack.pop()
            if (
                current.kind in ("VarDecl", "Assign", "Read", "Identifier")
                and isinstance(current.value, str)
            ):
                names.add(current.value)
            stack.extend(current.children)
        return names

    def _new_temp(self) -> str:
        while True:
            self._temp_count += 1
            name = f"t{self._temp_count}"
            if name not in self._reserved:
                self._reserved.add(name)
                return name

    def _new_label(self) -> str:
        while True:
            self._label_count += 1
            name = f"L{self._label_count}"
            if name not in self._reserved:
                self._reserved.add(name)
                return name

    def _emit(
        self,
        op: str,
        arg1: str | int | None = None,
        arg2: str | int | None = None,
        result: str | None = None,
    ) -> None:
        self._quadruples.append(Quadruple(op, arg1, arg2, result))

    def _statement(self, node: ASTNode) -> None:
        if node.kind in ("Program", "Block"):
            for child in node.children:
                self._statement(child)
        elif node.kind == "VarDecl":
            if node.children:
                value = self._expression(node.children[0])
                self._emit("=", value, None, node.value)
        elif node.kind == "Assign":
            value = self._expression(node.children[0])
            self._emit("=", value, None, node.value)
        elif node.kind == "Write":
            value = self._expression(node.children[0])
            self._emit("WRITE", value)
        elif node.kind == "Read":
            self._emit("READ", None, None, node.value)
        elif node.kind == "If":
            self._if_statement(node)
        elif node.kind == "While":
            self._while_statement(node)
        else:
            raise ValueError(f"Unknown statement node: {node.kind}")

    def _expression(self, node: ASTNode) -> str | int:
        if node.kind == "Number":
            assert isinstance(node.value, int)
            return node.value
        if node.kind == "Identifier":
            assert isinstance(node.value, str)
            return node.value
        if node.kind == "BinaryOp":
            assert isinstance(node.value, str)
            left = self._expression(node.children[0])
            right = self._expression(node.children[1])
            temp = self._new_temp()
            self._emit(node.value, left, right, temp)
            return temp
        raise ValueError(f"Unknown expression node: {node.kind}")

    def _if_statement(self, node: ASTNode) -> None:
        condition = self._expression(node.children[0])
        has_else = len(node.children) > 2
        else_label = self._new_label()
        end_label = self._new_label() if has_else else None
        self._emit("JZ", condition, None, else_label)
        self._statement(node.children[1])
        if has_else:
            self._emit("JMP", None, None, end_label)
            self._emit("LABEL", else_label)
            self._statement(node.children[2])
            self._emit("LABEL", end_label)
        else:
            self._emit("LABEL", else_label)

    def _while_statement(self, node: ASTNode) -> None:
        start_label = self._new_label()
        end_label = self._new_label()
        self._emit("LABEL", start_label)
        condition = self._expression(node.children[0])
        self._emit("JZ", condition, None, end_label)
        self._statement(node.children[1])
        self._emit("JMP", None, None, start_label)
        self._emit("LABEL", end_label)


def generate(ast: ASTNode) -> list[Quadruple]:
    return IRGenerator().generate(ast)
