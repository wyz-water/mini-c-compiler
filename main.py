"""Run the mini-C compiler and keep each run's artifacts together."""

import argparse
from dataclasses import dataclass, field
from shared.models import Token, ASTNode, Quadruple
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import mkdtemp

import compiler
from lexer.scanner import LexerGenerator, LexicalError
from parser import parse
from parser.slr_driver import ParseError
from visualizer.ast_tree import render_tree
from visualizer.ir import format_quad, format_tac


def diagnostic(path, source, error):
    line = source.split("\n")[error.line - 1]
    indent = len(line[:error.column - 1].expandtabs(4))
    return (f"{path}:{error.line}:{error.column} [{error.phase}] {error.message}\n"
            f"{line.expandtabs(4)}\n{' ' * indent}^\n")


@dataclass
class Compilation:
    folder: Path
    tokens: list[Token] = field(default_factory=list)
    ast: ASTNode | None = None
    rows: list[Quadruple] = field(default_factory=list)
    error: LexicalError | ParseError | None = None
    warning: str = ""


def compile_source(source: str, path: Path, output: Path) -> Compilation:
    output.mkdir(parents=True, exist_ok=True)
    folder = Path(mkdtemp(prefix=f"{path.stem}-", dir=output))
    result = Compilation(folder)

    def save(name, data):
        (folder / name).write_text(data, encoding="utf-8")

    save("source.mc", source)
    try:
        result.tokens = tokens = LexerGenerator.from_json().build().scan(source)
        save("tokens.txt", "".join(
            f"{t.line}:{t.column}\t{t.kind}\t{t.lexeme!r}\n" for t in tokens))
        result.ast = ast = parse(tokens)
    except (LexicalError, ParseError) as error:
        message = diagnostic(path, source, error)
        save("errors.txt", message)
        result.error = error
        return result

    html, graph = render_tree(ast)
    save("ast.html", html)
    save("ast.dot", graph.source)
    if shutil.which("dot"):
        try:
            (folder / "ast.png").write_bytes(graph.pipe(format="png"))
        except (OSError, subprocess.CalledProcessError) as error:
            result.warning = f"PNG 导出失败，仍可查看 HTML 图。{error}"

    result.rows = rows = compiler.generate(ast)
    save("quadruples.txt", "".join(format_quad(q) + "\n" for q in rows))
    save("tac.txt", "".join(format_tac(q) + "\n" for q in rows))
    return result


def compile_file(path: Path, output: Path) -> int:
    source = path.read_text(encoding="utf-8-sig")
    result = compile_source(source, path, output)
    print(f"输出目录 {result.folder}")
    if result.error:
        print(diagnostic(path, source, result.error), file=sys.stderr, end="")
        return 1
    if result.warning:
        print(result.warning, file=sys.stderr)
    print(f"{len(result.tokens)} 个 Token（含 EOF），{len(result.rows)} 条四元式。打开 ast.html 查看语法树。")
    return 0


def main(argv=None) -> int:
    cli = argparse.ArgumentParser(description="分析 mini-C 源程序并导出结果")
    cli.add_argument("source", type=Path, nargs="?", default=Path("examples/basic.mc"))
    cli.add_argument("-o", "--output", type=Path, default=Path("output"))
    args = cli.parse_args(argv)
    try:
        return compile_file(args.source, args.output)
    except (OSError, ValueError) as error:
        print(f"处理失败 {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
